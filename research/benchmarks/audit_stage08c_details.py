"""Stage 08C boundary-specific analysis, normalization audit, and telemetry audit."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08c_results import _decode_normals_rgb8, _resolve_source_path
from research.benchmarks.depth_utils import safe_minmax_normalize


def run_audit() -> Dict[str, Any]:
    unpacked = REPO_ROOT / "research" / "results" / "stage08c" / "original_run" / "unpacked"
    matrix = json.loads((REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_experiment_matrix.json").read_text())
    manifest = json.loads((unpacked / "results_manifest.json").read_text())
    sources_by_id = {s["source_id"]: s for s in matrix["verified_sources"]}
    planned_by_id = {e["experiment_id"]: e for e in matrix["experiments"]}

    boundary_rows: List[Dict[str, Any]] = []
    norm_rows: List[Dict[str, Any]] = []

    for rec in manifest["runs"]:
        eid = rec["experiment_id"]
        exp = planned_by_id[eid]
        src = sources_by_id[exp["source_id"]]
        tw, th = int(src["tile_width"]), int(src["tile_height"])

        with Image.open(_resolve_source_path(src)) as im:
            rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        alpha = rgba[:, :, 3]
        h, w = alpha.shape
        opaque = alpha > 0

        # Tile boundary mask vs interior mask
        xs = np.arange(w)[None, :]
        ys = np.arange(h)[:, None]
        is_boundary = ((xs % tw == 0) | (xs % tw == tw - 1) | (ys % th == 0) | (ys % th == th - 1))
        boundary_op = opaque & is_boundary
        interior_op = opaque & (~is_boundary)

        n_aw = _decode_normals_rgb8(unpacked / rec["outputs"]["normal_atlas_wide"]["rel_path"])
        n_ta = _decode_normals_rgb8(unpacked / rec["outputs"]["normal_tile_aware"]["rel_path"])
        dots = np.clip(np.sum(n_aw * n_ta, axis=-1), -1.0, 1.0)
        ang = np.degrees(np.arccos(dots))

        boundary_rows.append(
            {
                "experiment_id": eid,
                "source_id": exp["source_id"],
                "inference_strategy": exp["inference_strategy"],
                "ang_diff_all_pixels_mean_deg": round(float(np.mean(ang)), 4),
                "ang_diff_opaque_mean_deg": round(float(np.mean(ang[opaque])), 4),
                "ang_diff_boundary_opaque_mean_deg": round(float(np.mean(ang[boundary_op])), 4),
                "ang_diff_interior_opaque_mean_deg": round(float(np.mean(ang[interior_op])), 4),
                "ang_diff_boundary_max_deg": round(float(np.max(ang[boundary_op])), 4),
            }
        )

        # Normalization & 16-bit quantization audit
        with Image.open(unpacked / rec["outputs"]["depth_16bit"]["rel_path"]) as im16:
            d16 = np.array(im16, dtype=np.uint16).astype(np.float32) / 65535.0

        transparent_d16_max = float(np.max(d16[~opaque])) if np.any(~opaque) else 0.0
        raw_p = unpacked / rec["outputs"]["raw_depth"]["rel_path"]
        if exp["inference_strategy"] == "whole_atlas":
            raw_arr = np.load(raw_p)
            finite_ok = bool(np.all(np.isfinite(raw_arr)))
            raw_norm = safe_minmax_normalize(raw_arr)
            quant_err_max = float(np.max(np.abs(raw_norm[opaque] - d16[opaque])))
            raw_ranges = [{"region": "whole_atlas", "min": round(float(raw_arr.min()), 4), "max": round(float(raw_arr.max()), 4)}]
        else:
            raw_norm = np.zeros((h, w), dtype=np.float32)
            raw_ranges = []
            finite_ok = True
            with np.load(raw_p) as npz:
                for k in npz.files:
                    arr = npz[k]
                    finite_ok = finite_ok and bool(np.all(np.isfinite(arr)))
                    _, ty_s, tx_s = k.split("_")
                    ty, tx = int(ty_s), int(tx_s)
                    raw_norm[ty * th : (ty + 1) * th, tx * tw : (tx + 1) * tw] = safe_minmax_normalize(arr)
                    raw_ranges.append({"region": k, "min": round(float(arr.min()), 4), "max": round(float(arr.max()), 4)})
            quant_err_max = float(np.max(np.abs(raw_norm[opaque] - d16[opaque])))

        norm_rows.append(
            {
                "experiment_id": eid,
                "inference_strategy": exp["inference_strategy"],
                "finite_raw_predictions": finite_ok,
                "transparent_d16_max": transparent_d16_max,
                "quantization_err_max": round(quant_err_max, 8),
                "raw_range_count": len(raw_ranges),
                "raw_ranges_sample": raw_ranges[:4],
            }
        )

    # Summary aggregates
    aw_ta_summary = {
        "whole_atlas": {
            "opaque_mean_deg": round(float(np.mean([r["ang_diff_opaque_mean_deg"] for r in boundary_rows if r["inference_strategy"] == "whole_atlas"])), 4),
            "boundary_mean_deg": round(float(np.mean([r["ang_diff_boundary_opaque_mean_deg"] for r in boundary_rows if r["inference_strategy"] == "whole_atlas"])), 4),
            "interior_mean_deg": round(float(np.mean([r["ang_diff_interior_opaque_mean_deg"] for r in boundary_rows if r["inference_strategy"] == "whole_atlas"])), 4),
        },
        "individual_tile": {
            "opaque_mean_deg": round(float(np.mean([r["ang_diff_opaque_mean_deg"] for r in boundary_rows if r["inference_strategy"] == "individual_tile"])), 4),
            "boundary_mean_deg": round(float(np.mean([r["ang_diff_boundary_opaque_mean_deg"] for r in boundary_rows if r["inference_strategy"] == "individual_tile"])), 4),
            "interior_mean_deg": round(float(np.mean([r["ang_diff_interior_opaque_mean_deg"] for r in boundary_rows if r["inference_strategy"] == "individual_tile"])), 4),
        },
    }

    report = {
        "boundary_summary": aw_ta_summary,
        "boundary_per_run": boundary_rows,
        "normalization_audit": norm_rows,
        "telemetry_audit": {
            "stage08c_model_load_s": manifest["model_load_time_s"],
            "stage08c_warmup_s": manifest["warmup_time_s"],
            "stage08c_total_inf_s": round(sum(r["inference_time_s"] for r in manifest["runs"]), 4),
            "stage08c_whole_atlas_mean_s": round(float(np.mean([r["inference_time_s"] for r in manifest["runs"] if r["inference_strategy"] == "whole_atlas"])), 6),
            "stage08c_indiv_tile_mean_per_source_s": round(float(np.mean([r["inference_time_s"] for r in manifest["runs"] if r["inference_strategy"] == "individual_tile"])), 6),
            "stage08c_peak_allocated_vram_mb": max(r["peak_vram_mb"] for r in manifest["runs"]),
            "timing_scope_note": (
                "Stage 08C measures GPU forward pass only (model(**inputs).predicted_depth) with torch.cuda.synchronize() "
                "after an excluded 3.3783s warm-up pass, excluding CPU/PIL preprocessing and F.interpolate/normal postprocessing. "
                "Historical Stage 06A (2.762s) included first-run CUDA/cuDNN kernel initialization and preprocessing without an excluded warm-up, "
                "so the two timings are not directly comparable as a model speedup."
            ),
        },
    }

    out_p = REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_boundary_and_norm_audit.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    r = run_audit()
    print("Boundary summary:", json.dumps(r["boundary_summary"], indent=2))
    print("Max 16-bit quant error:", max(x["quantization_err_max"] for x in r["normalization_audit"]))
    print("Telemetry audit:", json.dumps(r["telemetry_audit"], indent=2))
