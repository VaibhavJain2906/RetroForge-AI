import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

ASSETS = [
    {
        "asset_id": "env_crypt_6x5",
        "filename": "crypt_tileset_32x32.png",
        "source_path": "sample_assets/crypt_tileset_32x32.png",
        "style_prompt": "16-bit retro stone catacomb, mossy brickwork, warm torch lighting",
        "tile_width": 16,
        "tile_height": 16,
    },
    {
        "asset_id": "env_stone_crypt_16x16",
        "filename": "stone_crypt_tileset_64x64.png",
        "source_path": "sample_assets/environments/stone_crypt_tileset_64x64.png",
        "style_prompt": "16-bit dark dungeon stone masonry, cracked floor tiles, subtle green moss, crisp pixel art",
        "tile_width": 16,
        "tile_height": 16,
    },
    {
        "asset_id": "env_forest_village_24x24",
        "filename": "forest_village_tileset_64x64.png",
        "source_path": "sample_assets/environments/forest_village_tileset_64x64.png",
        "style_prompt": "16-bit retro rpg forest village, lush grass, cobblestone path, timber cottage walls, clear water",
        "tile_width": 16,
        "tile_height": 16,
    },
    {
        "asset_id": "env_retro_ruins_16x16",
        "filename": "retro_ruins_tileset_64x64.png",
        "source_path": "sample_assets/environments/retro_ruins_tileset_64x64.png",
        "style_prompt": "16-bit ancient sandstone temple ruins, weathered carved stone platforms, warm sunlight",
        "tile_width": 16,
        "tile_height": 16,
    },
]

STRENGTHS = [0.2, 0.4, 0.6]
SEEDS = [42, 123, 456]
NEGATIVE_PROMPT = "blurry, photorealistic, chromatic aberration, low quality, noise, watermark"


def build_stage08b_bundle(out_zip: Path, matrix_out: Path) -> dict:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    matrix_out.parent.mkdir(parents=True, exist_ok=True)

    asset_records = []
    experiments = []
    run_idx = 0

    for a in ASSETS:
        fp = REPO_ROOT / a["source_path"]
        raw = fp.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        im = Image.open(fp).convert("RGBA")
        asset_records.append({
            "asset_id": a["asset_id"],
            "filename": a["filename"],
            "bundle_path": f"tilesets/{a['filename']}",
            "width": im.width,
            "height": im.height,
            "tile_width": a["tile_width"],
            "tile_height": a["tile_height"],
            "mode": "RGBA",
            "sha256": sha,
            "size_bytes": len(raw),
            "license": "MIT",
            "style_prompt": a["style_prompt"],
        })

        for strength in STRENGTHS:
            for seed in SEEDS:
                run_idx += 1
                exp_id = f"exp_s08b_{run_idx:02d}"
                experiments.append({
                    "experiment_id": exp_id,
                    "asset_id": a["asset_id"],
                    "input_filename": a["filename"],
                    "bundle_input_path": f"tilesets/{a['filename']}",
                    "input_sha256": sha,
                    "input_width": im.width,
                    "input_height": im.height,
                    "tile_width": a["tile_width"],
                    "tile_height": a["tile_height"],
                    "model_id": "runwayml/stable-diffusion-v1-5",
                    "model_revision": "fp16",
                    "style_prompt": a["style_prompt"],
                    "negative_prompt": NEGATIVE_PROMPT,
                    "denoising_strength": strength,
                    "seed": seed,
                    "guidance_scale": 7.5,
                    "num_inference_steps": 30,
                    "working_resolution": [512, 512],
                    "upsampling_method": "nearest",
                    "downsampling_method": "nearest",
                    "alpha_mask_restoration": True,
                })

    manifest = {
        "manifest_version": "1.0.0",
        "stage": "08B",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "license": "MIT",
        "total_experiments": len(experiments),
        "assets": asset_records,
        "experiments": experiments,
    }

    manifest_json = json.dumps(manifest, indent=2)
    matrix_out.write_text(manifest_json, encoding="utf-8")

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("experiment_manifest.json", manifest_json)
        for a, rec in zip(ASSETS, asset_records):
            zf.write(REPO_ROOT / a["source_path"], arcname=rec["bundle_path"])

    return manifest


if __name__ == "__main__":
    zip_p = REPO_ROOT / "research" / "bundles" / "stage08b_diffusion_experiments.zip"
    mat_p = REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_experiment_matrix.json"
    m = build_stage08b_bundle(zip_p, mat_p)
    print(f"Created {zip_p} ({zip_p.stat().st_size} bytes), experiments={m['total_experiments']}")
