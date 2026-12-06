"""Build the Stage 08B 16-run controlled pilot bundle and matrix manifest.

2x2 factorial exploratory pilot across 4 original research tilesets:
- Background compositing: [128, 128, 128] (original) vs [24, 28, 36] (dark slate)
- Prompt formulation: original style prompt vs explicit orthographic game-atlas prompt
"""

from __future__ import annotations

import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.prepare_stage08b_bundle import ASSETS, NEGATIVE_PROMPT
from research.benchmarks.prepare_stage08b_v2_followup import FOLLOWUP_PROMPTS
from research.benchmarks.runner import sha256_bytes

PILOT_CONFIGS = [
    {
        "config_id": "A",
        "label": "original_bg_original_prompt",
        "background_fill_rgb": [128, 128, 128],
        "prompt_variant": "original",
    },
    {
        "config_id": "B",
        "label": "dark_slate_bg_original_prompt",
        "background_fill_rgb": [24, 28, 36],
        "prompt_variant": "original",
    },
    {
        "config_id": "C",
        "label": "original_bg_orthographic_prompt",
        "background_fill_rgb": [128, 128, 128],
        "prompt_variant": "orthographic",
    },
    {
        "config_id": "D",
        "label": "dark_slate_bg_orthographic_prompt",
        "background_fill_rgb": [24, 28, 36],
        "prompt_variant": "orthographic",
    },
]

FIXED_PARAMS = {
    "model_id": "runwayml/stable-diffusion-v1-5",
    "model_revision": "fp16",
    "denoising_strength": 0.4,
    "seed": 42,
    "guidance_scale": 7.5,
    "num_inference_steps": 30,
    "working_resolution": [512, 512],
    "upsampling_method": "nearest",
    "downsampling_method": "nearest",
    "alpha_mask_restoration": True,
    "safety_checker_enabled": True,
}


def build_pilot_bundle(out_zip: Path, matrix_out: Path) -> Dict[str, Any]:
    asset_records: List[Dict[str, Any]] = []
    experiments: List[Dict[str, Any]] = []

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    matrix_out.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for asset in ASSETS:
            src_path = REPO_ROOT / asset["source_path"]
            raw_bytes = src_path.read_bytes()
            sha = sha256_bytes(raw_bytes)
            with Image.open(src_path) as im:
                im.load()
                w, h = im.size
                mode = im.mode

            bundle_rel = f"tilesets/{src_path.name}"
            zf.write(src_path, arcname=bundle_rel)
            asset_records.append(
                {
                    "asset_id": asset["asset_id"],
                    "filename": src_path.name,
                    "bundle_path": bundle_rel,
                    "width": w,
                    "height": h,
                    "tile_width": asset["tile_width"],
                    "tile_height": asset["tile_height"],
                    "mode": mode,
                    "sha256": sha,
                    "size_bytes": len(raw_bytes),
                    "original_prompt": asset["style_prompt"],
                    "orthographic_prompt": FOLLOWUP_PROMPTS[asset["asset_id"]],
                }
            )

            for cfg in PILOT_CONFIGS:
                eid = f"exp_s08b_pilot_{asset['asset_id']}_{cfg['config_id']}"
                prompt = (
                    asset["style_prompt"]
                    if cfg["prompt_variant"] == "original"
                    else FOLLOWUP_PROMPTS[asset["asset_id"]]
                )
                experiments.append(
                    {
                        "experiment_id": eid,
                        "config_id": cfg["config_id"],
                        "config_label": cfg["label"],
                        "asset_id": asset["asset_id"],
                        "input_filename": src_path.name,
                        "bundle_input_path": bundle_rel,
                        "input_sha256": sha,
                        "input_width": w,
                        "input_height": h,
                        "tile_width": asset["tile_width"],
                        "tile_height": asset["tile_height"],
                        "background_fill_rgb": cfg["background_fill_rgb"],
                        "prompt_variant": cfg["prompt_variant"],
                        "style_prompt": prompt,
                        "negative_prompt": NEGATIVE_PROMPT,
                        **FIXED_PARAMS,
                    }
                )

        manifest = {
            "manifest_version": "1.0.0-pilot",
            "stage": "08B-pilot",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "purpose": "Exploratory 16-run 2x2 pilot testing background compositing and prompt formulation.",
            "total_experiments": len(experiments),
            "configs": PILOT_CONFIGS,
            "fixed_parameters": FIXED_PARAMS,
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
    summary = build_pilot_bundle(
        REPO_ROOT / "research" / "bundles" / "stage08b_pilot_experiments.zip",
        REPO_ROOT / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_matrix.json",
    )
    print(json.dumps(summary, indent=2))
