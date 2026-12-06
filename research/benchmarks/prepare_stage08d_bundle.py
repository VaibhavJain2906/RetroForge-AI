"""Build the Stage 08D 9-run TripoSR prop reconstruction matrix and input bundle."""

from __future__ import annotations

import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.runner import sha256_bytes

PREPROCESS_MODES = [
    {
        "mode_id": "A_native",
        "label": "Native resolution + aspect-preserving square padding",
        "upscale_factor": 1,
        "resampling": "none",
        "foreground_ratio": 0.85,
        "background_fill_rgb": [128, 128, 128],
    },
    {
        "mode_id": "B_nearest_4x",
        "label": "4x Nearest-Neighbor upscaling + aspect-preserving square padding",
        "upscale_factor": 4,
        "resampling": "nearest",
        "foreground_ratio": 0.85,
        "background_fill_rgb": [128, 128, 128],
    },
    {
        "mode_id": "C_bicubic_4x",
        "label": "4x Bicubic upscaling + aspect-preserving square padding",
        "upscale_factor": 4,
        "resampling": "bicubic",
        "foreground_ratio": 0.85,
        "background_fill_rgb": [128, 128, 128],
    },
]

FIXED_TRIPOSR_PARAMS = {
    "model_id": "stabilityai/TripoSR",
    "mc_resolution": 192,
    "chunk_size": 8192,
    "material_type": "vertex_colors",
    "mc_backend": "PyMCubes",
    "seed": 42,
    "foreground_ratio": 0.85,
    "background_rgb": [128, 128, 128],
}


def build_stage08d_bundle(out_zip: Path, matrix_out: Path) -> Dict[str, Any]:
    dm = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    props = dm.get("props", [])
    if len(props) != 3:
        raise ValueError(f"Expected 3 sample props in DATASET_MANIFEST.json, found {len(props)}")

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    matrix_out.parent.mkdir(parents=True, exist_ok=True)

    asset_records: List[Dict[str, Any]] = []
    experiments: List[Dict[str, Any]] = []

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        idx = 1
        for prop in props:
            src_path = REPO_ROOT / prop["path"]
            raw_bytes = src_path.read_bytes()
            sha = sha256_bytes(raw_bytes)
            if sha != prop["sha256"]:
                raise ValueError(f"SHA-256 mismatch for {prop['path']}: {sha} != {prop['sha256']}")

            with Image.open(src_path) as im:
                rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
                w, h = im.size
                mode = im.mode

            op = rgba[:, :, 3] > 0
            occ = round(100.0 * float(np.mean(op)), 2)
            pad_op = np.pad(op, 1, mode="constant", constant_values=False)
            perim = int(
                np.sum(op & (~pad_op[:-2, 1:-1] | ~pad_op[2:, 1:-1] | ~pad_op[1:-1, :-2] | ~pad_op[1:-1, 2:]))
            )

            bundle_rel = f"props/{src_path.name}"
            zf.write(src_path, arcname=bundle_rel)
            asset_records.append(
                {
                    "asset_id": prop["asset_id"],
                    "name": prop["name"],
                    "category": prop["category"],
                    "filename": src_path.name,
                    "bundle_input_path": bundle_rel,
                    "input_sha256": sha,
                    "width": w,
                    "height": h,
                    "mode": mode,
                    "foreground_occupancy_pct": occ,
                    "foreground_pixels": int(np.sum(op)),
                    "silhouette_perimeter_px": perim,
                    "complexity": prop["complexity"],
                    "intended_use": prop["intended_use"],
                    "license": "MIT",
                }
            )

            for pm in PREPROCESS_MODES:
                experiments.append(
                    {
                        "experiment_id": f"exp_s08d_{idx:02d}",
                        "asset_id": prop["asset_id"],
                        "category": prop["category"],
                        "preprocess_mode": pm["mode_id"],
                        "preprocess_label": pm["label"],
                        "bundle_input_path": bundle_rel,
                        "input_sha256": sha,
                        "input_width": w,
                        "input_height": h,
                        **FIXED_TRIPOSR_PARAMS,
                    }
                )
                idx += 1

        manifest = {
            "manifest_version": "1.0.0",
            "stage": "08D",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "research_question": "RQ4",
            "total_assets": len(asset_records),
            "total_experiments": len(experiments),
            "preprocess_modes": PREPROCESS_MODES,
            "fixed_parameters": FIXED_TRIPOSR_PARAMS,
            "assets": asset_records,
            "experiments": experiments,
        }
        zf.writestr("experiment_manifest.json", json.dumps(manifest, indent=2))

    matrix_out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "zip_path": str(out_zip),
        "zip_size_bytes": out_zip.stat().st_size,
        "zip_sha256": sha256_bytes(out_zip.read_bytes()),
        "matrix_path": str(matrix_out),
        "total_experiments": len(experiments),
    }


if __name__ == "__main__":
    res = build_stage08d_bundle(
        REPO_ROOT / "research" / "bundles" / "stage08d_prop_experiments.zip",
        REPO_ROOT / "research" / "results" / "stage08d" / "stage08d_experiment_matrix.json",
    )
    print(json.dumps(res, indent=2))
