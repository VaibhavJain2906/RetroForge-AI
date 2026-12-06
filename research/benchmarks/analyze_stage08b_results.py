"""Offline Stage 08B result validation, quantitative analysis, contact sheets, and 3D render hook.

Executes NO GPU inference and generates NO synthetic/placeholder results.
Processes genuine `stage08b_diffusion_results.zip` outputs produced on Google Colab.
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


class BundleValidationError(ValueError):
    """Raised when a Stage 08B result bundle fails security or integrity checks."""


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

    # Zero out fully transparent pixels for structural/edge comparisons so background filler never skews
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


def validate_results_manifest(
    results_root: Path,
    matrix_json: Path,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    """Validate `results_manifest.json` against the planned Stage 08B experiment matrix."""
    manifest_path = results_root / "results_manifest.json"
    if not manifest_path.exists():
        raise BundleValidationError("Missing results_manifest.json in result archive")

    results_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}

    runs = results_manifest.get("runs", [])
    seen_ids = set()
    duplicate_ids: List[str] = []
    valid_runs: List[Dict[str, Any]] = []
    failed_runs: List[str] = []

    for rec in runs:
        eid = rec.get("experiment_id")
        if eid in seen_ids:
            duplicate_ids.append(eid)
            continue
        seen_ids.add(eid)

        if eid not in planned_by_id:
            raise BundleValidationError(f"Unexpected experiment_id in results: {eid}")

        if rec.get("status") != "completed":
            failed_runs.append(eid)
            continue

        planned = planned_by_id[eid]
        if rec.get("input_sha256") and rec["input_sha256"] != planned["input_sha256"]:
            raise BundleValidationError(f"Input SHA-256 mismatch on {eid}")

        out_rel = rec.get("output_rel_path", "")
        out_file = (results_root / out_rel).resolve()
        if not out_file.exists():
            raise BundleValidationError(f"Missing output file for {eid}: {out_rel}")

        actual_out_sha = sha256_bytes(out_file.read_bytes())
        if rec.get("output_sha256") and actual_out_sha != rec["output_sha256"]:
            raise BundleValidationError(f"Output SHA-256 mismatch for {eid}")

        valid_runs.append(rec)

    missing_ids = sorted(set(planned_by_id.keys()) - seen_ids)
    audit = {
        "total_planned": len(planned_by_id),
        "completed_verified": len(valid_runs),
        "failed_count": len(failed_runs),
        "failed_ids": failed_runs,
        "missing_count": len(missing_ids),
        "missing_ids": missing_ids,
        "duplicate_count": len(duplicate_ids),
        "duplicate_ids": duplicate_ids,
    }
    return results_manifest, valid_runs, audit


def _resolve_asset_path(filename: str) -> Path:
    """Resolve a Stage 08B tileset path across `sample_assets/` and `sample_assets/environments/`."""
    direct = REPO_ROOT / "sample_assets" / filename
    if direct.exists():
        return direct
    nested = REPO_ROOT / "sample_assets" / "environments" / filename
    if nested.exists():
        return nested
    raise FileNotFoundError(f"Could not locate tileset '{filename}' under sample_assets/")


def generate_contact_sheets(
    matrix_data: Dict[str, Any],
    results_root: Path,
    valid_runs_by_id: Dict[str, Dict[str, Any]],
    out_dir: Path,
    target_cell_px: int = 256,
) -> List[str]:
    """Generate crisp nearest-neighbor contact sheets: Original | 0.2 | 0.4 | 0.6 per asset & seed."""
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
            panels: List[Tuple[str, Image.Image]] = [("Original", orig_rgba)]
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
                rec = valid_runs_by_id.get(eid)
                if rec:
                    with Image.open(results_root / rec["output_rel_path"]) as rim:
                        panels.append((f"s={s:.1f} (seed {seed})", rim.convert("RGBA")))

            if len(panels) <= 1:
                continue

            pad = 16
            header_h = 28
            canvas_w = len(panels) * (target_cell_px + pad) + pad
            canvas_h = target_cell_px + header_h + 2 * pad
            sheet = Image.new("RGBA", (canvas_w, canvas_h), (18, 24, 38, 255))
            draw = ImageDraw.Draw(sheet)

            for i, (label, panel_img) in enumerate(panels):
                x0 = pad + i * (target_cell_px + pad)
                y0 = pad + header_h
                draw.text((x0, pad + 4), label, fill=(226, 232, 240, 255))
                # Checkerboard behind transparent pixels so alpha boundaries remain visible
                scaled = panel_img.resize((target_cell_px, target_cell_px), Image.Resampling.NEAREST)
                bg = Image.new("RGBA", (target_cell_px, target_cell_px), (40, 48, 66, 255))
                bg.alpha_composite(scaled)
                sheet.paste(bg, (x0, y0))

            out_file = out_dir / f"contact_{asset_id}_seed{seed}.png"
            sheet.save(out_file, format="PNG")
            generated_paths.append(str(out_file))

    return generated_paths


def build_3d_terrain_render_manifest(
    valid_runs: List[Dict[str, Any]],
    out_dir: Path,
) -> Path:
    """Prepare a controlled 3D terrain comparison manifest for Playwright Three.js rendering.

    Invokes no synthetic rendering when no real GPU outputs exist; records exact texture paths
    for downstream controlled 3D terrain evaluation once real Colab outputs are imported.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "stage": "08B",
        "purpose": "3d_terrain_controlled_render_hook",
        "texture_count": len(valid_runs),
        "entries": [
            {
                "experiment_id": r["experiment_id"],
                "asset_id": r["asset_id"],
                "denoising_strength": r["denoising_strength"],
                "seed": r["seed"],
                "texture_rel_path": r["output_rel_path"],
            }
            for r in valid_runs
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
    """Run complete Stage 08B offline validation, metrics, grouping, and contact-sheet generation."""
    extract_dir = out_dir / "_extracted_results"
    results_root = safe_extract_results_zip(results_zip, extract_dir)
    results_manifest, valid_runs, audit = validate_results_manifest(results_root, matrix_json)

    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}
    assets_by_id = {a["asset_id"]: a for a in matrix_data["assets"]}

    raw_rows: List[Dict[str, Any]] = []
    valid_by_id: Dict[str, Dict[str, Any]] = {}

    for rec in valid_runs:
        eid = rec["experiment_id"]
        valid_by_id[eid] = rec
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
        row = {
            "experiment_id": eid,
            "asset_id": planned["asset_id"],
            "denoising_strength": float(planned["denoising_strength"]),
            "seed": int(planned["seed"]),
            "input_width": int(planned["input_width"]),
            "input_height": int(planned["input_height"]),
            "inference_time_s": float(rec.get("inference_time_s", 0.0)),
            "preprocess_time_s": float(rec.get("preprocess_time_s", 0.0)),
            "postprocess_time_s": float(rec.get("postprocess_time_s", 0.0)),
            "peak_vram_mb": float(rec.get("peak_vram_mb", 0.0)),
            "output_size_bytes": int(rec.get("output_size_bytes", out_path.stat().st_size)),
            **metrics,
        }
        raw_rows.append(row)

    # Group by (asset_id, denoising_strength) across seeds
    grouped: Dict[str, Any] = {}
    metric_keys = [
        "ssim",
        "ciede2000_opaque",
        "edge_preservation",
        "alpha_iou",
        "tile_boundary_l1_ratio",
        "inference_time_s",
        "peak_vram_mb",
        "output_size_bytes",
    ]
    for asset_id in assets_by_id:
        grouped[asset_id] = {}
        for strength in [0.2, 0.4, 0.6]:
            subset = [
                r
                for r in raw_rows
                if r["asset_id"] == asset_id and abs(r["denoising_strength"] - strength) < 1e-6
            ]
            if not subset:
                continue
            key = f"strength_{strength:.1f}"
            grouped[asset_id][key] = {
                "seed_count": len(subset),
                "all_alpha_exact_match": all(r["alpha_exact_match"] for r in subset),
                **{mk: summarize_series([float(r[mk]) for r in subset]) for mk in metric_keys},
            }

    overall_by_strength: Dict[str, Any] = {}
    for strength in [0.2, 0.4, 0.6]:
        subset = [r for r in raw_rows if abs(r["denoising_strength"] - strength) < 1e-6]
        if subset:
            overall_by_strength[f"strength_{strength:.1f}"] = {
                "run_count": len(subset),
                **{mk: summarize_series([float(r[mk]) for r in subset]) for mk in metric_keys},
            }

    contact_sheets = generate_contact_sheets(
        matrix_data=matrix_data,
        results_root=results_root,
        valid_runs_by_id=valid_by_id,
        out_dir=out_dir / "contact_sheets",
    )
    hook_path = build_3d_terrain_render_manifest(valid_runs, out_dir / "renders_3d")

    summary = {
        "stage": "08B",
        "environment": collect_environment_metadata(REPO_ROOT),
        "hardware": results_manifest.get("hardware", {}),
        "model_id": results_manifest.get("model_id"),
        "model_load_time_s": results_manifest.get("model_load_time_s"),
        "warmup_time_s": results_manifest.get("warmup_time_s"),
        "audit": audit,
        "grouped_by_asset_and_strength": grouped,
        "overall_by_strength": overall_by_strength,
        "contact_sheets": contact_sheets,
        "terrain_3d_render_hook": str(hook_path),
    }

    written = write_csv_and_json(out_dir, "stage08b_diffusion_metrics", raw_rows, summary)
    return {"written": written, "audit": audit, "summary": summary}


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
        help="Output directory for CSV, JSON summary, and contact sheets.",
    )
    args = parser.parse_args()
    result = analyze_stage08b_bundle(args.results_zip, args.matrix_json, args.out_dir)
    print(json.dumps(result["audit"], indent=2))
    print("Written:", json.dumps(result["written"], indent=2))


if __name__ == "__main__":
    main()
