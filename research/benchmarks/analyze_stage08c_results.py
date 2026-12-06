"""Offline Stage 08C depth & normal validation, metrics, contact sheets, and 3D render hook.

Executes NO GPU inference and generates NO synthetic results.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08b_results import (
    BundleValidationError,
    _resolve_asset_path,
    safe_extract_results_zip,
)
from research.benchmarks.depth_utils import (
    compute_sobel_luminance_normals,
    evaluate_depth_and_normals,
    safe_minmax_normalize,
)
from research.benchmarks.runner import (
    collect_environment_metadata,
    sha256_bytes,
    summarize_series,
    write_csv_and_json,
)


def _resolve_source_path(src: Dict[str, Any]) -> Path:
    if src["source_type"] == "original":
        return _resolve_asset_path(src["filename"])
    return (
        REPO_ROOT
        / "research"
        / "results"
        / "stage08b"
        / "original_run"
        / "unpacked"
        / "outputs"
        / f"{src['source_experiment_id']}.png"
    )


def _decode_normals_rgb8(img_path: Path) -> np.ndarray:
    with Image.open(img_path) as im:
        rgb = np.array(im.convert("RGB"), dtype=np.float32)
    vecs = (rgb / 255.0) * 2.0 - 1.0
    norms = np.maximum(np.linalg.norm(vecs, axis=-1, keepdims=True), 1e-8)
    return (vecs / norms).astype(np.float32)


def _validate_numeric_outputs(results_root: Path, rec: Dict[str, Any]) -> np.ndarray:
    """Validate finite raw float32 depth arrays and lossless 16-bit depth PNG encoding."""
    raw_path = results_root / rec["outputs"]["raw_depth"]["rel_path"]
    if raw_path.suffix == ".npy":
        arr = np.load(raw_path)
        if not np.all(np.isfinite(arr)):
            raise BundleValidationError(f"Non-finite values in {raw_path.name}")
    elif raw_path.suffix == ".npz":
        with np.load(raw_path) as npz:
            if not npz.files:
                raise BundleValidationError(f"Empty NPZ archive: {raw_path.name}")
            for k in npz.files:
                if not np.all(np.isfinite(npz[k])):
                    raise BundleValidationError(f"Non-finite values in {raw_path.name}:{k}")

    d16_path = results_root / rec["outputs"]["depth_16bit"]["rel_path"]
    with Image.open(d16_path) as im:
        if im.mode not in ("I;16", "I"):
            raise BundleValidationError(f"Expected 16-bit depth PNG for {d16_path.name}, got {im.mode}")
        d16 = np.array(im, dtype=np.uint16)
    return (d16.astype(np.float32) / 65535.0).astype(np.float32)


def validate_depth_results(
    results_root: Path,
    matrix_json: Path,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    manifest_p = results_root / "results_manifest.json"
    if not manifest_p.exists():
        raise BundleValidationError("Missing results_manifest.json")

    res_manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}

    seen = set()
    duplicates: List[str] = []
    valid_runs: List[Dict[str, Any]] = []
    failed_runs: List[str] = []

    for rec in res_manifest.get("runs", []):
        eid = rec.get("experiment_id")
        if eid in seen:
            duplicates.append(eid)
            continue
        seen.add(eid)
        if eid not in planned_by_id:
            raise BundleValidationError(f"Unexpected experiment_id: {eid}")
        if rec.get("status") != "completed":
            failed_runs.append(eid)
            continue
        planned = planned_by_id[eid]
        if rec.get("input_sha256") != planned["input_sha256"]:
            raise BundleValidationError(f"Input SHA-256 mismatch on {eid}")
        for key in ["raw_depth", "depth_16bit", "depth_preview", "normal_atlas_wide", "normal_tile_aware"]:
            meta = rec["outputs"].get(key)
            if not meta:
                raise BundleValidationError(f"Missing output '{key}' in manifest for {eid}")
            p = (results_root / meta["rel_path"]).resolve()
            if not p.exists():
                raise BundleValidationError(f"Missing output file for {eid}: {meta['rel_path']}")
            if sha256_bytes(p.read_bytes()) != meta["sha256"]:
                raise BundleValidationError(f"Output SHA-256 mismatch for {eid}:{key}")
        valid_runs.append(rec)

    missing = sorted(set(planned_by_id.keys()) - seen)
    audit = {
        "total_planned": len(planned_by_id),
        "completed_verified": len(valid_runs),
        "failed_count": len(failed_runs),
        "failed_ids": failed_runs,
        "missing_count": len(missing),
        "missing_ids": missing,
        "duplicate_count": len(duplicates),
        "duplicate_ids": duplicates,
    }
    return res_manifest, valid_runs, audit


def generate_depth_contact_sheets(
    matrix_data: Dict[str, Any],
    results_root: Path,
    valid_by_source_strategy: Dict[Tuple[str, str], Dict[str, Any]],
    out_dir: Path,
    cell_px: int = 224,
) -> List[str]:
    """Generate nearest-neighbor contact sheets per source: Source | Sobel | Whole Depth/Normal | Tile Depth/Normal."""
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: List[str] = []

    for src in matrix_data["verified_sources"]:
        sid = src["source_id"]
        src_p = _resolve_source_path(src)
        with Image.open(src_p) as im:
            rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        _, _, sobel_img = compute_sobel_luminance_normals(
            rgba, tile_aware=True, tile_w=src["tile_width"], tile_h=src["tile_height"]
        )

        panels: List[Tuple[str, Optional[Image.Image]]] = [
            ("Source RGBA", Image.fromarray(rgba, mode="RGBA")),
            ("Sobel (Tile-Aware)", sobel_img.convert("RGBA")),
        ]
        for strat, label in [("whole_atlas", "Whole-Atlas"), ("individual_tile", "Indiv-Tile")]:
            rec = valid_by_source_strategy.get((sid, strat))
            if rec:
                prev = Image.open(results_root / rec["outputs"]["depth_preview"]["rel_path"]).convert("RGBA")
                norm_ta = Image.open(results_root / rec["outputs"]["normal_tile_aware"]["rel_path"]).convert("RGBA")
                panels.append((f"{label} Depth", prev))
                panels.append((f"{label} Normal (TA)", norm_ta))
            else:
                panels.append((f"{label} Depth [MISSING]", None))
                panels.append((f"{label} Normal [MISSING]", None))

        pad = 12
        hdr = 26
        sheet = Image.new("RGBA", (len(panels) * (cell_px + pad) + pad, cell_px + hdr + 2 * pad), (18, 24, 38, 255))
        draw = ImageDraw.Draw(sheet)
        for i, (lbl, pimg) in enumerate(panels):
            x0 = pad + i * (cell_px + pad)
            y0 = pad + hdr
            draw.text((x0, pad + 4), lbl, fill=(226, 232, 240, 255))
            if pimg is not None:
                scaled = pimg.resize((cell_px, cell_px), Image.Resampling.NEAREST)
                bg = Image.new("RGBA", (cell_px, cell_px), (40, 48, 66, 255))
                bg.alpha_composite(scaled)
                sheet.paste(bg, (x0, y0))
            else:
                miss = Image.new("RGBA", (cell_px, cell_px), (15, 18, 28, 255))
                ImageDraw.Draw(miss).text((20, cell_px // 2 - 8), "MISSING", fill=(248, 113, 113, 255))
                sheet.paste(miss, (x0, y0))

        out_p = out_dir / f"depth_contact_{sid}.png"
        sheet.save(out_p, format="PNG")
        generated.append(str(out_p))
    return generated


def prepare_stage08c_3d_render_hook(
    matrix_data: Dict[str, Any],
    valid_runs: List[Dict[str, Any]],
    out_dir: Path,
) -> Path:
    """Prepare controlled 3D terrain render comparison config across normal-map methods."""
    out_dir.mkdir(parents=True, exist_ok=True)
    hook = {
        "stage": "08C",
        "purpose": "controlled_3d_normal_comparison",
        "methods": [
            "no_normal_map",
            "sobel_pseudo_relief",
            "whole_atlas_learned_depth",
            "individual_tile_learned_depth",
        ],
        "controlled_render_settings": {
            "resolution": [640, 640],
            "fov_deg": 45,
            "tone_mapping": "ACESFilmicToneMapping",
            "exposure": 1.15,
            "lights": [
                {"name": "key_left", "position": [-5, 7, 5], "intensity": 1.8},
                {"name": "key_right", "position": [5, 7, -5], "intensity": 1.8},
                {"name": "grazing_low", "position": [8, 2, 4], "intensity": 1.6},
            ],
        },
        "verified_run_count": len(valid_runs),
        "unavailable_sources": matrix_data.get("unavailable_sources", []),
    }
    p = out_dir / "stage08c_3d_render_hook.json"
    p.write_text(json.dumps(hook, indent=2), encoding="utf-8")
    return p


def analyze_stage08c_bundle(
    results_zip: Path,
    matrix_json: Path,
    out_dir: Path,
) -> Dict[str, Any]:
    extract_dir = out_dir / "_extracted_results"
    results_root = safe_extract_results_zip(results_zip, extract_dir)
    res_manifest, valid_runs, audit = validate_depth_results(results_root, matrix_json)

    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    sources_by_id = {s["source_id"]: s for s in matrix_data["verified_sources"]}
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}

    raw_rows: List[Dict[str, Any]] = []
    sobel_cache: Dict[Tuple[str, bool], np.ndarray] = {}

    # 1. Baseline B: Sobel pseudo-relief (atlas_wide and tile_aware) for all 6 verified sources
    for sid, src in sources_by_id.items():
        with Image.open(_resolve_source_path(src)) as im:
            rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        alpha = rgba[:, :, 3]
        for tile_aware in (False, True):
            lum, sobel_vecs, _ = compute_sobel_luminance_normals(
                rgba,
                tile_aware=tile_aware,
                tile_w=src["tile_width"],
                tile_h=src["tile_height"],
                strength=1.5,
                smoothing_radius=0.5,
            )
            sobel_cache[(sid, tile_aware)] = sobel_vecs
            metrics = evaluate_depth_and_normals(
                depth_norm=safe_minmax_normalize(lum),
                normals_f32=sobel_vecs,
                alpha_mask=alpha,
                tile_w=src["tile_width"],
                tile_h=src["tile_height"],
                sobel_normals_f32=None,
                source_rgb=rgba[:, :, :3],
            )
            raw_rows.append(
                {
                    "experiment_id": f"baseline_sobel_{sid}_{'ta' if tile_aware else 'aw'}",
                    "source_id": sid,
                    "asset_id": src["asset_id"],
                    "source_type": src["source_type"],
                    "method": "sobel_pseudo_relief",
                    "inference_strategy": "none",
                    "normal_derivation_strategy": "tile_aware" if tile_aware else "atlas_wide",
                    "actual_forward_passes": 0,
                    "inference_time_s": 0.0,
                    "peak_vram_mb": 0.0,
                    **metrics,
                }
            )

    # 2. Learned depth runs (whole_atlas & individual_tile x atlas_wide & tile_aware normals)
    valid_by_source_strategy: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for rec in valid_runs:
        eid = rec["experiment_id"]
        planned = planned_by_id[eid]
        sid = planned["source_id"]
        src = sources_by_id[sid]
        valid_by_source_strategy[(sid, planned["inference_strategy"])] = rec

        depth_norm = _validate_numeric_outputs(results_root, rec)
        with Image.open(_resolve_source_path(src)) as im:
            rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        alpha = rgba[:, :, 3]

        for norm_strat, key, is_ta in [
            ("atlas_wide", "normal_atlas_wide", False),
            ("tile_aware", "normal_tile_aware", True),
        ]:
            n_vecs = _decode_normals_rgb8(results_root / rec["outputs"][key]["rel_path"])
            metrics = evaluate_depth_and_normals(
                depth_norm=depth_norm,
                normals_f32=n_vecs,
                alpha_mask=alpha,
                tile_w=src["tile_width"],
                tile_h=src["tile_height"],
                sobel_normals_f32=sobel_cache[(sid, is_ta)],
                source_rgb=rgba[:, :, :3],
            )
            raw_rows.append(
                {
                    "experiment_id": eid,
                    "source_id": sid,
                    "asset_id": src["asset_id"],
                    "source_type": src["source_type"],
                    "method": "depth_anything_v2",
                    "inference_strategy": planned["inference_strategy"],
                    "normal_derivation_strategy": norm_strat,
                    "actual_forward_passes": rec["actual_forward_passes"],
                    "inference_time_s": rec["inference_time_s"],
                    "peak_vram_mb": rec["peak_vram_mb"],
                    **metrics,
                }
            )

    # Grouped summaries
    metric_keys = [
        "within_tile_depth_std_mean",
        "tile_boundary_depth_l1",
        "tile_boundary_normal_deg",
        "normal_length_max_err",
        "mean_surface_gradient_mag",
        "angular_diff_vs_sobel_mean_deg",
        "edge_alignment_corr",
        "inference_time_s",
    ]
    grouped: Dict[str, Any] = {}
    for method, inf_strat, norm_strat in [
        ("sobel_pseudo_relief", "none", "atlas_wide"),
        ("sobel_pseudo_relief", "none", "tile_aware"),
        ("depth_anything_v2", "whole_atlas", "atlas_wide"),
        ("depth_anything_v2", "whole_atlas", "tile_aware"),
        ("depth_anything_v2", "individual_tile", "atlas_wide"),
        ("depth_anything_v2", "individual_tile", "tile_aware"),
    ]:
        subset = [
            r
            for r in raw_rows
            if r["method"] == method
            and r["inference_strategy"] == inf_strat
            and r["normal_derivation_strategy"] == norm_strat
        ]
        key = f"{method}__{inf_strat}__{norm_strat}"
        grouped[key] = {
            "count": len(subset),
            **{
                mk: (
                    summarize_series([float(r[mk]) for r in subset if r[mk] is not None])
                    if any(r[mk] is not None for r in subset)
                    else None
                )
                for mk in metric_keys
            },
        }

    contact_sheets = generate_depth_contact_sheets(
        matrix_data=matrix_data,
        results_root=results_root,
        valid_by_source_strategy=valid_by_source_strategy,
        out_dir=out_dir / "contact_sheets",
    )
    render_hook = prepare_stage08c_3d_render_hook(matrix_data, valid_runs, out_dir / "renders_3d")

    summary = {
        "stage": "08C",
        "environment": collect_environment_metadata(REPO_ROOT),
        "hardware": res_manifest.get("hardware", {}),
        "dependencies": res_manifest.get("dependencies", {}),
        "model_id": res_manifest.get("model_id"),
        "model_commit_hash": res_manifest.get("model_commit_hash"),
        "model_load_time_s": res_manifest.get("model_load_time_s"),
        "warmup_time_s": res_manifest.get("warmup_time_s"),
        "audit": audit,
        "unavailable_sources": matrix_data.get("unavailable_sources", []),
        "grouped_summary": grouped,
        "contact_sheets": contact_sheets,
        "render_3d_hook": str(render_hook),
    }

    written = write_csv_and_json(out_dir, "stage08c_depth_metrics", raw_rows, summary)
    return {"written": written, "audit": audit, "summary": summary}


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Stage 08C depth benchmark results.")
    parser.add_argument("--results-zip", type=Path, required=True)
    parser.add_argument(
        "--matrix-json",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_experiment_matrix.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08c",
    )
    args = parser.parse_args()
    res = analyze_stage08c_bundle(args.results_zip, args.matrix_json, args.out_dir)
    print(json.dumps(res["audit"], indent=2))
    print("Written:", json.dumps(res["written"], indent=2))


if __name__ == "__main__":
    main()
