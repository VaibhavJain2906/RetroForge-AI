"""Build Stage 08C Depth Anything V2 experiment matrix and input bundle.

Uses the 4 original research tilesets and the 2 valid Stage 08B diffusion-enhanced
counterparts at strength=0.4, seed=42 (excluding the 2 safety-filtered conditions).
"""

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

from research.benchmarks.prepare_stage08b_bundle import ASSETS
from research.benchmarks.runner import sha256_bytes

FIXED_DEPTH_PARAMS = {
    "model_id": "depth-anything/Depth-Anything-V2-Small-hf",
    "target_inference_size": 518,
    "normal_strength": 1.5,
    "smoothing_radius": 0.5,
    "depth_encoding": "uint16_16bit",
    "depth_convention": "higher_is_nearer",
    "transparent_bg_fill_rgb": [128, 128, 128],
    "depth_upsample_resample": "bicubic",
    "skip_fully_transparent_tiles": True,
}

DIFFUSION_CANDIDATES = {
    "env_crypt_6x5": "exp_s08b_04",
    "env_stone_crypt_16x16": "exp_s08b_13",
    "env_forest_village_24x24": "exp_s08b_22",
    "env_retro_ruins_16x16": "exp_s08b_31",
}


def _inspect_tileset(path: Path, tile_w: int, tile_h: int) -> Dict[str, Any]:
    with Image.open(path) as im:
        rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        h, w, _ = rgba.shape
        mode = im.mode
    rows, cols = h // tile_h, w // tile_w
    non_empty_coords: List[List[int]] = []
    empty_coords: List[List[int]] = []
    for ty in range(rows):
        for tx in range(cols):
            tile = rgba[ty * tile_h : (ty + 1) * tile_h, tx * tile_w : (tx + 1) * tile_w]
            if np.any(tile[:, :, 3] > 0):
                non_empty_coords.append([ty, tx])
            else:
                empty_coords.append([ty, tx])
    return {
        "width": w,
        "height": h,
        "mode": mode,
        "grid_rows": rows,
        "grid_cols": cols,
        "total_tiles": rows * cols,
        "non_empty_tile_count": len(non_empty_coords),
        "empty_tile_count": len(empty_coords),
        "non_empty_tile_coords": non_empty_coords,
    }


def build_stage08c_bundle(out_zip: Path, matrix_out: Path) -> Dict[str, Any]:
    audited_path = REPO_ROOT / "research" / "results" / "stage08b" / "audited_results_manifest.json"
    audited_runs = {
        r["experiment_id"]: r
        for r in json.loads(audited_path.read_text(encoding="utf-8"))["runs"]
    }

    verified_sources: List[Dict[str, Any]] = []
    unavailable_sources: List[Dict[str, Any]] = []
    experiments: List[Dict[str, Any]] = []

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    matrix_out.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for asset in ASSETS:
            aid = asset["asset_id"]
            tw, th = asset["tile_width"], asset["tile_height"]

            # 1. Original source tileset
            orig_path = REPO_ROOT / asset["source_path"]
            orig_bytes = orig_path.read_bytes()
            orig_sha = sha256_bytes(orig_bytes)
            orig_meta = _inspect_tileset(orig_path, tw, th)
            orig_bundle_rel = f"inputs/original/{orig_path.name}"
            zf.write(orig_path, arcname=orig_bundle_rel)

            verified_sources.append(
                {
                    "source_id": f"{aid}__original",
                    "asset_id": aid,
                    "source_type": "original",
                    "source_experiment_id": None,
                    "filename": orig_path.name,
                    "bundle_input_path": orig_bundle_rel,
                    "input_sha256": orig_sha,
                    "tile_width": tw,
                    "tile_height": th,
                    "license": "MIT",
                    "provenance": "original_research_tileset",
                    **orig_meta,
                }
            )

            # 2. Genuine Stage 08B diffusion counterpart (strength=0.4, seed=42)
            diff_eid = DIFFUSION_CANDIDATES[aid]
            diff_rec = audited_runs[diff_eid]
            if diff_rec["classification"] != "completed_unflagged":
                unavailable_sources.append(
                    {
                        "source_id": f"{aid}__diffusion_s0.4_seed42",
                        "asset_id": aid,
                        "source_type": "diffusion_enhanced",
                        "source_experiment_id": diff_eid,
                        "status": "unavailable",
                        "reason": f"Stage 08B output classified as '{diff_rec['classification']}' (excluded; no silent substitution).",
                    }
                )
                continue

            diff_path = REPO_ROOT / "research" / "results" / "stage08b" / "original_run" / "unpacked" / diff_rec["output_rel_path"]
            diff_bytes = diff_path.read_bytes()
            diff_sha = sha256_bytes(diff_bytes)
            if diff_sha != diff_rec["output_sha256"]:
                raise ValueError(f"Stage 08B output hash mismatch for {diff_eid}")
            diff_meta = _inspect_tileset(diff_path, tw, th)
            diff_bundle_rel = f"inputs/diffusion/{diff_eid}_{orig_path.name}"
            zf.write(diff_path, arcname=diff_bundle_rel)

            verified_sources.append(
                {
                    "source_id": f"{aid}__diffusion_s0.4_seed42",
                    "asset_id": aid,
                    "source_type": "diffusion_enhanced",
                    "source_experiment_id": diff_eid,
                    "filename": diff_path.name,
                    "bundle_input_path": diff_bundle_rel,
                    "input_sha256": diff_sha,
                    "tile_width": tw,
                    "tile_height": th,
                    "license": "MIT (derived via runwayml/stable-diffusion-v1-5)",
                    "provenance": f"stage08b_genuine_colab_{diff_eid}_strength0.4_seed42",
                    **diff_meta,
                }
            )

        # Build 12 learned-depth configurations (6 verified sources x 2 inference strategies)
        idx = 1
        total_forward_passes = 0
        for src in verified_sources:
            for strategy in ["whole_atlas", "individual_tile"]:
                passes = 1 if strategy == "whole_atlas" else src["non_empty_tile_count"]
                total_forward_passes += passes
                experiments.append(
                    {
                        "experiment_id": f"exp_s08c_{idx:02d}",
                        "source_id": src["source_id"],
                        "asset_id": src["asset_id"],
                        "source_type": src["source_type"],
                        "source_experiment_id": src["source_experiment_id"],
                        "inference_strategy": strategy,
                        "expected_forward_passes": passes,
                        "normalization_method": (
                            "whole_atlas_minmax_affine_invariant"
                            if strategy == "whole_atlas"
                            else "per_tile_independent_minmax_affine_invariant"
                        ),
                        "bundle_input_path": src["bundle_input_path"],
                        "input_sha256": src["input_sha256"],
                        "input_width": src["width"],
                        "input_height": src["height"],
                        "tile_width": src["tile_width"],
                        "tile_height": src["tile_height"],
                        "non_empty_tile_count": src["non_empty_tile_count"],
                        "empty_tile_count": src["empty_tile_count"],
                        "non_empty_tile_coords": src["non_empty_tile_coords"],
                        "provenance": src["provenance"],
                        **FIXED_DEPTH_PARAMS,
                    }
                )
                idx += 1

        manifest = {
            "manifest_version": "1.0.0",
            "stage": "08C",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "research_question": "RQ3",
            "total_verified_sources": len(verified_sources),
            "total_unavailable_sources": len(unavailable_sources),
            "total_learned_depth_configurations": len(experiments),
            "total_expected_forward_passes": total_forward_passes,
            "fixed_parameters": FIXED_DEPTH_PARAMS,
            "verified_sources": verified_sources,
            "unavailable_sources": unavailable_sources,
            "experiments": experiments,
        }
        zf.writestr("experiment_manifest.json", json.dumps(manifest, indent=2))

    matrix_out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "zip_path": str(out_zip),
        "zip_size_bytes": out_zip.stat().st_size,
        "zip_sha256": sha256_bytes(out_zip.read_bytes()),
        "matrix_path": str(matrix_out),
        "total_verified_sources": len(verified_sources),
        "total_unavailable_sources": len(unavailable_sources),
        "total_learned_depth_configurations": len(experiments),
        "total_expected_forward_passes": total_forward_passes,
    }


if __name__ == "__main__":
    res = build_stage08c_bundle(
        REPO_ROOT / "research" / "bundles" / "stage08c_depth_experiments.zip",
        REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_experiment_matrix.json",
    )
    print(json.dumps(res, indent=2))
