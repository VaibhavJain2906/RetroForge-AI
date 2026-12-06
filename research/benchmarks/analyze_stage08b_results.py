"""Offline Stage 08B result auditing, visual/computational analysis, and contact sheets.

Executes NO GPU inference, generates NO synthetic/placeholder results, and never modifies
the immutable original result archive.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from research.benchmarks.metrics import (
    ciede2000_delta_e,
    edge_preservation_sobel,
    silhouette_iou,
    ssim_2d,
)
from research.benchmarks.runner import (
    collect_environment_metadata,
    sha256_bytes,
    summarize_series,
    write_csv_and_json,
)

MAX_RESULT_ENTRIES = 256
MAX_RESULT_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
HISTORICAL_FILTER_NOTE = (
    "Historical safety-filter classification is supported by Google Colab console "
    "safety-checker warnings and verified all-zero RGB pixel arrays (rgb_max == 0)."
)


class BundleValidationError(ValueError):
    """Raised when a Stage 08B result bundle fails security or integrity checks."""


def _resolve_asset_path(filename: str) -> Path:
    """Resolve a Stage 08B tileset path across `sample_assets/` and `sample_assets/environments/`."""
    direct = REPO_ROOT / "sample_assets" / filename
    if direct.exists():
        return direct
    nested = REPO_ROOT / "sample_assets" / "environments" / filename
    if nested.exists():
        return nested
    raise FileNotFoundError(f"Could not locate tileset '{filename}' under sample_assets/")


def safe_extract_results_zip(zip_path: Path, dest_dir: Path) -> Path:
    """Safely extract `stage08b_diffusion_results.zip` with path-traversal and size guards."""
    dest_base = dest_dir.resolve()
    if dest_base.exists():
        shutil.rmtree(dest_base)
    dest_base.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        infolist = zf.infolist()
        if len(infolist) > MAX_RESULT_ENTRIES:
            raise BundleValidationError(f"Entry count {len(infolist)} exceeds {MAX_RESULT_ENTRIES}")

        seen = set()
        total_bytes = 0
        for member in infolist:
            if member.filename in seen:
                raise BundleValidationError(f"Duplicate entry in archive: {member.filename}")
            seen.add(member.filename)

            total_bytes += member.file_size
            if total_bytes > MAX_RESULT_UNCOMPRESSED_BYTES:
                raise BundleValidationError(
                    f"Uncompressed size {total_bytes} exceeds {MAX_RESULT_UNCOMPRESSED_BYTES}"
                )

            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise BundleValidationError(f"Symlink prohibited in archive: {member.filename}")

            clean_name = os.path.normpath(member.filename)
            if (
                clean_name.startswith("..")
                or os.path.isabs(clean_name)
                or "/../" in member.filename
                or "\\..\\" in member.filename
            ):
                raise BundleValidationError(f"Path traversal detected: {member.filename}")

            resolved = (dest_base / member.filename).resolve()
            if not str(resolved).startswith(str(dest_base)):
                raise BundleValidationError(f"Destination escape detected: {member.filename}")

        zf.extractall(dest_base)
    return dest_base


def compute_tile_boundary_continuity(
    rgb: np.ndarray,
    alpha: np.ndarray,
    tile_w: int,
    tile_h: int,
) -> float:
    """Measure mean L1 color discontinuity across internal tile grid boundaries (opaque pixels)."""
    h, w, _ = rgb.shape
    rgb_f = rgb.astype(np.float64)
    diffs: List[np.ndarray] = []

    for x in range(tile_w, w, tile_w):
        mask = (alpha[:, x - 1] > 0) & (alpha[:, x] > 0)
        if np.any(mask):
            diffs.append(np.abs(rgb_f[mask, x - 1, :] - rgb_f[mask, x, :]).mean(axis=1))

    for y in range(tile_h, h, tile_h):
        mask = (alpha[y - 1, :] > 0) & (alpha[y, :] > 0)
        if np.any(mask):
            diffs.append(np.abs(rgb_f[y - 1, mask, :] - rgb_f[y, mask, :]).mean(axis=1))

    if not diffs:
        return 0.0
    return float(np.concatenate(diffs).mean())


def evaluate_tileset_pair(
    orig_path: Path,
    out_path: Path,
    tile_w: int = 16,
    tile_h: int = 16,
) -> Dict[str, Any]:
    """Compute SSIM, opaque-pixel CIEDE2000, Sobel edge preservation, alpha fidelity, and tile seams."""
    with Image.open(orig_path) as im_a:
        orig_rgba = np.array(im_a.convert("RGBA"), dtype=np.uint8)
    with Image.open(out_path) as im_b:
        out_rgba = np.array(im_b.convert("RGBA"), dtype=np.uint8)

    if orig_rgba.shape != out_rgba.shape:
        raise BundleValidationError(
            f"Dimension mismatch between {orig_path.name} {orig_rgba.shape} and {out_path.name} {out_rgba.shape}"
        )

    orig_rgb = orig_rgba[:, :, :3]
    out_rgb = out_rgba[:, :, :3]
    alpha_orig = orig_rgba[:, :, 3]
    alpha_out = out_rgba[:, :, 3]

    opaque_mask = alpha_orig > 0
    alpha_iou = silhouette_iou(alpha_orig > 0, alpha_out > 0)
    alpha_exact_match = bool(np.array_equal(alpha_orig, alpha_out))

    orig_masked = np.where(opaque_mask[:, :, None], orig_rgb, 0)
    out_masked = np.where(opaque_mask[:, :, None], out_rgb, 0)

    ssim_val = ssim_2d(orig_masked, out_masked)
    edge_val = edge_preservation_sobel(orig_masked, out_masked)

    if np.any(opaque_mask):
        ciede_val = ciede2000_delta_e(orig_rgb[opaque_mask], out_rgb[opaque_mask])
    else:
        ciede_val = ciede2000_delta_e(orig_rgb, out_rgb)

    seam_orig = compute_tile_boundary_continuity(orig_rgb, alpha_orig, tile_w, tile_h)
    seam_out = compute_tile_boundary_continuity(out_rgb, alpha_out, tile_w, tile_h)
    seam_ratio = (seam_out / seam_orig) if seam_orig > 1e-8 else 1.0

    return {
        "ssim": round(float(ssim_val), 6),
        "ciede2000_opaque": round(float(ciede_val), 6),
        "edge_preservation": round(float(edge_val), 6),
        "alpha_iou": round(float(alpha_iou), 6),
        "alpha_exact_match": alpha_exact_match,
        "tile_boundary_l1_orig": round(float(seam_orig), 4),
        "tile_boundary_l1_out": round(float(seam_out), 4),
        "tile_boundary_l1_ratio": round(float(seam_ratio), 4),
    }


def _compute_actual_steps(rec: Dict[str, Any], planned: Dict[str, Any]) -> int:
    if rec.get("actual_denoising_steps") is not None:
        return int(rec["actual_denoising_steps"])
    steps = int(rec.get("num_inference_steps", planned.get("num_inference_steps", 30)))
    strength = float(rec.get("denoising_strength", planned.get("denoising_strength", 0.4)))
    return int(steps * strength)


def audit_and_classify_runs(
    results_root: Path,
    matrix_json: Path,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    """Audit every run into `completed_unflagged`, `safety_filtered`, `runtime_failed`, or `invalid_output`."""
    manifest_path = results_root / "results_manifest.json"
    if not manifest_path.exists():
        raise BundleValidationError("Missing results_manifest.json in result archive")

    results_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}

    runs = results_manifest.get("runs", [])
    seen_ids = set()
    duplicate_ids: List[str] = []
    audited_runs: List[Dict[str, Any]] = []

    counts = {
        "completed_unflagged": 0,
        "safety_filtered": 0,
        "runtime_failed": 0,
        "invalid_output": 0,
    }

    for rec in runs:
        eid = rec.get("experiment_id")
        if eid in seen_ids:
            duplicate_ids.append(eid)
            continue
        seen_ids.add(eid)

        if eid not in planned_by_id:
            raise BundleValidationError(f"Unexpected experiment_id in results: {eid}")

        planned = planned_by_id[eid]
        actual_steps = _compute_actual_steps(rec, planned)
        base_entry = {
            **rec,
            "configured_steps": int(rec.get("num_inference_steps", planned.get("num_inference_steps", 30))),
            "actual_denoising_steps": actual_steps,
        }

        if rec.get("status") == "failed":
            counts["runtime_failed"] += 1
            audited_runs.append(
                {
                    **base_entry,
                    "classification": "runtime_failed",
                    "output_usable": False,
                    "rgb_max": None,
                }
            )
            continue

        if rec.get("input_sha256") and rec["input_sha256"] != planned["input_sha256"]:
            raise BundleValidationError(f"Input SHA-256 mismatch on {eid}")

        out_rel = rec.get("output_rel_path", "")
        out_file = (results_root / out_rel).resolve() if out_rel else None
        if out_file is None or not out_file.exists():
            counts["invalid_output"] += 1
            audited_runs.append(
                {
                    **base_entry,
                    "classification": "invalid_output",
                    "output_usable": False,
                    "rgb_max": None,
                    "audit_reason": f"Missing output file: {out_rel}",
                }
            )
            continue

        actual_out_sha = sha256_bytes(out_file.read_bytes())
        if rec.get("output_sha256") and actual_out_sha != rec["output_sha256"]:
            raise BundleValidationError(f"Output SHA-256 mismatch for {eid}")

        try:
            with Image.open(out_file) as im:
                rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        except Exception as exc:
            counts["invalid_output"] += 1
            audited_runs.append(
                {
                    **base_entry,
                    "classification": "invalid_output",
                    "output_usable": False,
                    "rgb_max": None,
                    "audit_reason": f"Image decode failed: {exc}",
                }
            )
            continue

        expected_shape = (int(planned["input_height"]), int(planned["input_width"]), 4)
        if rgba.shape != expected_shape:
            counts["invalid_output"] += 1
            audited_runs.append(
                {
                    **base_entry,
                    "classification": "invalid_output",
                    "output_usable": False,
                    "rgb_max": int(rgba[:, :, :3].max()),
                    "audit_reason": f"Dimension mismatch: {rgba.shape} != {expected_shape}",
                }
            )
            continue

        rgb_max = int(rgba[:, :, :3].max())
        manifest_flagged = bool(rec.get("safety_filter_triggered", False))
        if manifest_flagged or rgb_max == 0:
            counts["safety_filtered"] += 1
            audited_runs.append(
                {
                    **base_entry,
                    "classification": "safety_filtered",
                    "output_usable": False,
                    "rgb_max": rgb_max,
                    "safety_filter_triggered": True,
                    "safety_filter_detected_by": (
                        "manifest_flag" if manifest_flagged else "all_zero_rgb_audit"
                    ),
                }
            )
        else:
            counts["completed_unflagged"] += 1
            audited_runs.append(
                {
                    **base_entry,
                    "classification": "completed_unflagged",
                    "output_usable": True,
                    "rgb_max": rgb_max,
                    "safety_filter_triggered": False,
                }
            )

    missing_ids = sorted(set(planned_by_id.keys()) - seen_ids)
    audit = {
        "total_planned": len(planned_by_id),
        "total_recorded": len(audited_runs),
        "completed_unflagged_count": counts["completed_unflagged"],
        "safety_filtered_count": counts["safety_filtered"],
        "runtime_failed_count": counts["runtime_failed"],
        "invalid_output_count": counts["invalid_output"],
        "missing_count": len(missing_ids),
        "missing_ids": missing_ids,
        "duplicate_count": len(duplicate_ids),
        "duplicate_ids": duplicate_ids,
        "safety_filter_evidence": HISTORICAL_FILTER_NOTE,
    }
    return results_manifest, audited_runs, audit


def generate_contact_sheets(
    matrix_data: Dict[str, Any],
    results_root: Path,
    audited_by_id: Dict[str, Dict[str, Any]],
    out_dir: Path,
    target_cell_px: int = 256,
) -> List[str]:
    """Generate crisp nearest-neighbor contact sheets for all 4 tilesets, clearly labeling filtered runs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    generated_paths: List[str] = []

    assets_by_id = {a["asset_id"]: a for a in matrix_data["assets"]}
    strengths = [0.2, 0.4, 0.6]
    seeds = sorted({int(e["seed"]) for e in matrix_data["experiments"]})

    for asset_id, asset_info in assets_by_id.items():
        orig_path = _resolve_asset_path(asset_info["filename"])
        with Image.open(orig_path) as im:
            orig_rgba = im.convert("RGBA")

        for seed in seeds:
            panels: List[Tuple[str, Optional[Image.Image], str]] = [("Original", orig_rgba, "original")]
            for s in strengths:
                matching = [
                    e
                    for e in matrix_data["experiments"]
                    if e["asset_id"] == asset_id
                    and abs(float(e["denoising_strength"]) - s) < 1e-6
                    and int(e["seed"]) == seed
                ]
                if not matching:
                    continue
                eid = matching[0]["experiment_id"]
                rec = audited_by_id.get(eid)
                if not rec:
                    panels.append((f"s={s:.1f} [MISSING]", None, "missing"))
                elif rec["classification"] == "completed_unflagged":
                    with Image.open(results_root / rec["output_rel_path"]) as rim:
                        panels.append((f"s={s:.1f} (seed {seed})", rim.convert("RGBA"), "ok"))
                elif rec["classification"] == "safety_filtered":
                    panels.append((f"s={s:.1f} [FILTERED]", None, "filtered"))
                else:
                    panels.append((f"s={s:.1f} [{rec['classification'].upper()}]", None, "failed"))

            if len(panels) <= 1:
                continue

            pad = 16
            header_h = 28
            canvas_w = len(panels) * (target_cell_px + pad) + pad
            canvas_h = target_cell_px + header_h + 2 * pad
            sheet = Image.new("RGBA", (canvas_w, canvas_h), (18, 24, 38, 255))
            draw = ImageDraw.Draw(sheet)

            for i, (label, panel_img, state) in enumerate(panels):
                x0 = pad + i * (target_cell_px + pad)
                y0 = pad + header_h
                label_color = (248, 113, 113, 255) if state != "ok" and state != "original" else (226, 232, 240, 255)
                draw.text((x0, pad + 4), label, fill=label_color)

                if panel_img is not None:
                    scaled = panel_img.resize((target_cell_px, target_cell_px), Image.Resampling.NEAREST)
                    bg = Image.new("RGBA", (target_cell_px, target_cell_px), (40, 48, 66, 255))
                    bg.alpha_composite(scaled)
                    sheet.paste(bg, (x0, y0))
                else:
                    # Explicit filtered/failed notice panel (never a synthetic placeholder image)
                    panel = Image.new("RGBA", (target_cell_px, target_cell_px), (15, 18, 28, 255))
                    pdraw = ImageDraw.Draw(panel)
                    pdraw.rectangle([0, 0, target_cell_px - 1, target_cell_px - 1], outline=(239, 68, 68, 255), width=2)
                    msg = "SAFETY FILTERED\n(Black Output)" if state == "filtered" else state.upper()
                    pdraw.text((20, target_cell_px // 2 - 14), msg, fill=(248, 113, 113, 255))
                    sheet.paste(panel, (x0, y0))

            out_file = out_dir / f"contact_{asset_id}_seed{seed}.png"
            sheet.save(out_file, format="PNG")
            generated_paths.append(str(out_file))

    return generated_paths


def build_3d_terrain_render_manifest(
    unflagged_runs: List[Dict[str, Any]],
    out_dir: Path,
) -> Path:
    """Prepare a controlled 3D terrain comparison manifest strictly for unflagged outputs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "stage": "08B",
        "purpose": "3d_terrain_controlled_render_hook",
        "texture_count": len(unflagged_runs),
        "entries": [
            {
                "experiment_id": r["experiment_id"],
                "asset_id": r["asset_id"],
                "denoising_strength": r["denoising_strength"],
                "seed": r["seed"],
                "texture_rel_path": r["output_rel_path"],
            }
            for r in unflagged_runs
        ],
    }
    hook_path = out_dir / "terrain_3d_render_hook.json"
    hook_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return hook_path


def analyze_stage08b_bundle(
    results_zip: Path,
    matrix_json: Path,
    out_dir: Path,
) -> Dict[str, Any]:
    """Run audited Stage 08B validation, unflagged-only visual metrics, and all-run computational analysis."""
    extract_dir = out_dir / "_extracted_results"
    results_root = safe_extract_results_zip(results_zip, extract_dir)
    results_manifest, audited_runs, audit = audit_and_classify_runs(results_root, matrix_json)

    # Write separate audited manifest without touching original results_manifest.json
    audited_manifest = {
        "manifest_version": "1.0.0",
        "stage": "08B",
        "audit_summary": audit,
        "model_id": results_manifest.get("model_id"),
        "model_revision": results_manifest.get("model_revision"),
        "model_load_time_s": results_manifest.get("model_load_time_s"),
        "warmup_time_s": results_manifest.get("warmup_time_s"),
        "hardware": results_manifest.get("hardware", {}),
        "runs": audited_runs,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    audited_manifest_path = out_dir / "audited_results_manifest.json"
    audited_manifest_path.write_text(json.dumps(audited_manifest, indent=2), encoding="utf-8")

    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}
    assets_by_id = {a["asset_id"]: a for a in matrix_data["assets"]}
    audited_by_id = {r["experiment_id"]: r for r in audited_runs}

    # 1. Visual metrics ONLY for completed_unflagged runs
    visual_rows: List[Dict[str, Any]] = []
    unflagged_runs = [r for r in audited_runs if r["classification"] == "completed_unflagged"]
    for rec in unflagged_runs:
        eid = rec["experiment_id"]
        planned = planned_by_id[eid]
        asset_info = assets_by_id[planned["asset_id"]]
        orig_path = _resolve_asset_path(asset_info["filename"])
        out_path = results_root / rec["output_rel_path"]

        metrics = evaluate_tileset_pair(
            orig_path=orig_path,
            out_path=out_path,
            tile_w=int(planned["tile_width"]),
            tile_h=int(planned["tile_height"]),
        )
        visual_rows.append(
            {
                "experiment_id": eid,
                "asset_id": planned["asset_id"],
                "denoising_strength": float(planned["denoising_strength"]),
                "seed": int(planned["seed"]),
                "input_width": int(planned["input_width"]),
                "input_height": int(planned["input_height"]),
                "alpha_restoration_enforced": True,
                "output_size_bytes": int(rec.get("output_size_bytes", out_path.stat().st_size)),
                **metrics,
            }
        )

    # 2. Computational metrics across ALL inference attempts (unflagged + safety_filtered)
    comp_rows: List[Dict[str, Any]] = []
    for rec in audited_runs:
        if rec["classification"] not in ("completed_unflagged", "safety_filtered"):
            continue
        eid = rec["experiment_id"]
        planned = planned_by_id[eid]
        comp_rows.append(
            {
                "experiment_id": eid,
                "asset_id": planned["asset_id"],
                "classification": rec["classification"],
                "denoising_strength": float(planned["denoising_strength"]),
                "configured_steps": int(rec["configured_steps"]),
                "actual_denoising_steps": int(rec["actual_denoising_steps"]),
                "seed": int(planned["seed"]),
                "preprocess_time_s": float(rec.get("preprocess_time_s", 0.0)),
                "inference_time_s": float(rec.get("inference_time_s", 0.0)),
                "postprocess_time_s": float(rec.get("postprocess_time_s", 0.0)),
                "peak_vram_mb": float(rec.get("peak_vram_mb", 0.0)),
                "output_size_bytes": int(rec.get("output_size_bytes", 0)),
            }
        )

    # Grouped visual statistics with explicit sample counts & null for missing cells
    visual_metric_keys = [
        "ssim",
        "ciede2000_opaque",
        "edge_preservation",
        "alpha_iou",
        "tile_boundary_l1_ratio",
        "output_size_bytes",
    ]
    grouped_visual: Dict[str, Any] = {}
    for asset_id in assets_by_id:
        grouped_visual[asset_id] = {}
        for strength in [0.2, 0.4, 0.6]:
            cell_all = [
                r
                for r in audited_runs
                if r.get("asset_id") == asset_id
                and abs(float(r.get("denoising_strength", -1.0)) - strength) < 1e-6
            ]
            cell_vis = [
                r
                for r in visual_rows
                if r["asset_id"] == asset_id and abs(r["denoising_strength"] - strength) < 1e-6
            ]
            key = f"strength_{strength:.1f}"
            n_unflagged = len(cell_vis)
            cell_entry: Dict[str, Any] = {
                "n_total": len(cell_all),
                "n_unflagged": n_unflagged,
                "n_safety_filtered": sum(1 for r in cell_all if r["classification"] == "safety_filtered"),
                "n_runtime_failed": sum(1 for r in cell_all if r["classification"] == "runtime_failed"),
                "n_invalid_output": sum(1 for r in cell_all if r["classification"] == "invalid_output"),
                "all_alpha_exact_match": (
                    all(r["alpha_exact_match"] for r in cell_vis) if n_unflagged > 0 else None
                ),
            }
            for mk in visual_metric_keys:
                cell_entry[mk] = (
                    summarize_series([float(r[mk]) for r in cell_vis]) if n_unflagged > 0 else None
                )
            grouped_visual[asset_id][key] = cell_entry

    # Asset-level & strength-level summaries (unflagged only)
    asset_totals: Dict[str, Any] = {}
    for asset_id in assets_by_id:
        a_all = [r for r in audited_runs if r.get("asset_id") == asset_id]
        a_vis = [r for r in visual_rows if r["asset_id"] == asset_id]
        asset_totals[asset_id] = {
            "n_total": len(a_all),
            "n_unflagged": len(a_vis),
            "n_safety_filtered": sum(1 for r in a_all if r["classification"] == "safety_filtered"),
            **{
                mk: (summarize_series([float(r[mk]) for r in a_vis]) if a_vis else None)
                for mk in visual_metric_keys
            },
        }

    overall_visual_by_strength: Dict[str, Any] = {}
    for strength in [0.2, 0.4, 0.6]:
        s_all = [r for r in audited_runs if abs(float(r.get("denoising_strength", -1.0)) - strength) < 1e-6]
        s_vis = [r for r in visual_rows if abs(r["denoising_strength"] - strength) < 1e-6]
        overall_visual_by_strength[f"strength_{strength:.1f}"] = {
            "n_total": len(s_all),
            "n_unflagged": len(s_vis),
            "n_safety_filtered": sum(1 for r in s_all if r["classification"] == "safety_filtered"),
            **{
                mk: (summarize_series([float(r[mk]) for r in s_vis]) if s_vis else None)
                for mk in visual_metric_keys
            },
        }

    # Computational summaries (all 36 attempts, split by classification & strength)
    def _comp_summary(rows: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not rows:
            return None
        return {
            "count": len(rows),
            "inference_time_s": summarize_series([r["inference_time_s"] for r in rows]),
            "total_inference_time_s": round(float(sum(r["inference_time_s"] for r in rows)), 4),
            "preprocess_time_s": summarize_series([r["preprocess_time_s"] for r in rows]),
            "postprocess_time_s": summarize_series([r["postprocess_time_s"] for r in rows]),
            "peak_vram_mb": summarize_series([r["peak_vram_mb"] for r in rows]),
        }

    comp_by_strength: Dict[str, Any] = {}
    for strength in [0.2, 0.4, 0.6]:
        s_rows = [r for r in comp_rows if abs(r["denoising_strength"] - strength) < 1e-6]
        if s_rows:
            comp_by_strength[f"strength_{strength:.1f}"] = {
                "configured_steps": s_rows[0]["configured_steps"],
                "actual_denoising_steps": s_rows[0]["actual_denoising_steps"],
                **_comp_summary(s_rows),
            }

    computational_summary = {
        "model_load_time_s": results_manifest.get("model_load_time_s"),
        "warmup_time_s": results_manifest.get("warmup_time_s"),
        "all_inference_attempts": _comp_summary(comp_rows),
        "completed_unflagged": _comp_summary(
            [r for r in comp_rows if r["classification"] == "completed_unflagged"]
        ),
        "safety_filtered": _comp_summary(
            [r for r in comp_rows if r["classification"] == "safety_filtered"]
        ),
        "by_denoising_strength": comp_by_strength,
    }

    contact_sheets = generate_contact_sheets(
        matrix_data=matrix_data,
        results_root=results_root,
        audited_by_id=audited_by_id,
        out_dir=out_dir / "contact_sheets",
    )
    hook_path = build_3d_terrain_render_manifest(unflagged_runs, out_dir / "renders_3d")

    balanced_dataset = audit["safety_filtered_count"] == 0 and audit["runtime_failed_count"] == 0 and audit["invalid_output_count"] == 0 and audit["missing_count"] == 0
    summary = {
        "stage": "08B",
        "environment": collect_environment_metadata(REPO_ROOT),
        "hardware": results_manifest.get("hardware", {}),
        "model_id": results_manifest.get("model_id"),
        "balanced_dataset": balanced_dataset,
        "dataset_balance_note": (
            "Complete balanced 36-run dataset."
            if balanced_dataset
            else (
                f"Unbalanced partial visual dataset: {audit['completed_unflagged_count']}/{audit['total_planned']} "
                f"unflagged outputs and {audit['safety_filtered_count']} safety-filtered black replacement outputs. "
                "Visual metrics exclude filtered runs; missing cells are recorded as null."
            )
        ),
        "audit": audit,
        "computational_analysis": computational_summary,
        "grouped_by_asset_and_strength": grouped_visual,
        "asset_totals": asset_totals,
        "overall_visual_by_strength": overall_visual_by_strength,
        "contact_sheets": contact_sheets,
        "terrain_3d_render_hook": str(hook_path),
        "audited_manifest_path": str(audited_manifest_path),
    }

    written_visual = write_csv_and_json(out_dir, "stage08b_diffusion_metrics", visual_rows, summary)
    written_comp = write_csv_and_json(out_dir, "stage08b_computational", comp_rows, computational_summary)
    return {
        "written": {**written_visual, "computational_csv": written_comp["raw_csv"], "computational_json": written_comp["summary_json"]},
        "audit": audit,
        "summary": summary,
        "audited_manifest": audited_manifest,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Stage 08B diffusion benchmark results.")
    parser.add_argument(
        "--results-zip",
        type=Path,
        required=True,
        help="Path to stage08b_diffusion_results.zip downloaded from Google Colab.",
    )
    parser.add_argument(
        "--matrix-json",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_experiment_matrix.json",
        help="Path to stage08b_experiment_matrix.json.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08b",
        help="Output directory for audited manifest, CSV/JSON summaries, and contact sheets.",
    )
    args = parser.parse_args()
    result = analyze_stage08b_bundle(args.results_zip, args.matrix_json, args.out_dir)
    print(json.dumps(result["audit"], indent=2))
    print("Written:", json.dumps(result["written"], indent=2))


if __name__ == "__main__":
    main()
