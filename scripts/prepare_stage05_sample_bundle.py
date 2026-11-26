"""
Prepares verified Stage 05 sample assets and generates an authentic .rfjob.zip bundle
for manual Google Colab execution.
"""
import os
import json
import io
import hashlib
import numpy as np
from pathlib import Path
from PIL import Image

import sys
backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.core.providers.colab_bundle_provider import ColabBundleProvider

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_DIR = ROOT_DIR / "sample_assets"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)


def create_original_crypt_tileset() -> Image.Image:
    """
    Creates an original 32x32 pixel-art tileset containing 4 distinct 16x16 tiles:
    Tile 0: Mossy dark stone wall with mortar lines
    Tile 1: Cracked stone paving slab (ground)
    Tile 2: Carved runic crypt block
    Tile 3: Cobblestone gravel
    """
    arr = np.zeros((32, 32, 4), dtype=np.uint8)

    # Base colors
    # Tile 0 (0..16, 0..16): Mossy Stone Wall
    arr[0:16, 0:16] = [70, 75, 80, 255]
    for r in range(0, 16, 4):
        arr[r, 0:16] = [40, 42, 46, 255]  # Horizontal mortar
    arr[0:4, 8] = [40, 42, 46, 255]
    arr[4:8, 4] = [40, 42, 46, 255]
    arr[4:8, 12] = [40, 42, 46, 255]
    arr[8:12, 8] = [40, 42, 46, 255]
    arr[12:16, 2] = [40, 42, 46, 255]
    arr[12:16, 14] = [40, 42, 46, 255]
    # Moss accents
    arr[3, 2:5] = [45, 120, 50, 255]
    arr[7, 9:13] = [50, 135, 55, 255]
    arr[11, 4:7] = [40, 110, 45, 255]

    # Tile 1 (0..16, 16..32): Cracked Flagstone Floor
    arr[0:16, 16:32] = [120, 115, 110, 255]
    arr[0:16, 16] = [80, 75, 70, 255]
    arr[0:16, 31] = [80, 75, 70, 255]
    arr[0, 16:32] = [80, 75, 70, 255]
    arr[15, 16:32] = [80, 75, 70, 255]
    # Crack lines
    for i in range(10):
        arr[3 + i, 20 + (i % 3)] = [60, 55, 50, 255]

    # Tile 2 (16..32, 0..16): Carved Runic Archway Pillar (with transparent arch corners)
    arr[16:32, 0:16] = [90, 80, 105, 255]
    arr[17:31, 2:14] = [60, 50, 75, 255]
    # Transparent negative space in corners of archway capital to test RGBA transparency
    arr[16:19, 0:3] = [0, 0, 0, 0]
    arr[16:19, 13:16] = [0, 0, 0, 0]
    # Rune diamond pattern
    arr[20, 8] = [180, 140, 240, 255]
    arr[21, 7:10] = [180, 140, 240, 255]
    arr[22, 6:11] = [180, 140, 240, 255]
    arr[23, 7:10] = [180, 140, 240, 255]
    arr[24, 8] = [180, 140, 240, 255]

    # Tile 3 (16..32, 16..32): Cobblestone Gravel
    arr[16:32, 16:32] = [95, 90, 85, 255]
    for r in range(17, 31, 3):
        for c in range(17, 31, 3):
            arr[r:r+2, c:c+2] = [135, 130, 120, 255]
            arr[r+2, c:c+2] = [65, 60, 55, 255]

    return Image.fromarray(arr, mode="RGBA")


def create_crypt_tiled_map_json() -> dict:
    """
    Creates a matching 6x5 finite orthogonal Tiled map using the 4-tile crypt tileset.
    Layer 0: Ground (Flagstones & Cobbles)
    Layer 1: Obstacles & Walls (Mossy Stone & Runic Pillars)
    """
    # 6x5 = 30 tiles
    # GIDs: 1=Wall, 2=Floor, 3=Runic Pillar, 4=Cobbles
    ground_layer = [
        2, 2, 2, 4, 4, 2,
        2, 2, 4, 4, 2, 2,
        2, 4, 4, 2, 2, 2,
        4, 4, 2, 2, 4, 4,
        2, 2, 2, 4, 4, 2
    ]
    
    wall_layer = [
        1, 1, 1, 1, 1, 1,
        1, 0, 0, 0, 3, 1,
        1, 0, 0, 0, 0, 1,
        1, 3, 0, 0, 0, 1,
        1, 1, 1, 0, 1, 1
    ]

    tiled_map = {
        "compressionlevel": -1,
        "height": 5,
        "infinite": False,
        "layers": [
            {
                "data": ground_layer,
                "height": 5,
                "id": 1,
                "name": "GroundLayer",
                "opacity": 1,
                "type": "tilelayer",
                "visible": True,
                "width": 6,
                "x": 0,
                "y": 0,
                "properties": [{"name": "elevation", "type": "float", "value": 0.0}]
            },
            {
                "data": wall_layer,
                "height": 5,
                "id": 2,
                "name": "WallsAndPillars",
                "opacity": 1,
                "type": "tilelayer",
                "visible": True,
                "width": 6,
                "x": 0,
                "y": 0,
                "properties": [{"name": "elevation", "type": "float", "value": 1.2}]
            }
        ],
        "nextlayerid": 3,
        "nextobjectid": 1,
        "orientation": "orthogonal",
        "renderorder": "right-down",
        "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [
            {
                "columns": 2,
                "firstgid": 1,
                "image": "crypt_tileset_32x32.png",
                "imageheight": 32,
                "imagewidth": 32,
                "margin": 0,
                "name": "CryptTileset",
                "spacing": 0,
                "tilecount": 4,
                "tileheight": 16,
                "tilewidth": 16
            }
        ],
        "tilewidth": 16,
        "type": "map",
        "version": "1.10",
        "width": 6
    }
    return tiled_map


def main():
    print("=== Generating Authentic Stage 05 Sample Assets & Job Bundle ===")

    # 1. Save PNG Tileset
    tileset_img = create_original_crypt_tileset()
    tileset_path = SAMPLE_DIR / "crypt_tileset_32x32.png"
    tileset_img.save(tileset_path, format="PNG")
    with open(tileset_path, "rb") as f:
        tileset_hash = hashlib.sha256(f.read()).hexdigest()
    print(f"  ✓ Saved {tileset_path.name} ({tileset_img.size[0]}x{tileset_img.size[1]} px)")
    print(f"    SHA-256: {tileset_hash}")

    # 2. Save Tiled Map JSON
    map_dict = create_crypt_tiled_map_json()
    map_path = SAMPLE_DIR / "crypt_dungeon_6x5.json"
    with open(map_path, "w", encoding="utf-8") as f:
        json.dump(map_dict, f, indent=2)
    with open(map_path, "rb") as f:
        map_hash = hashlib.sha256(f.read()).hexdigest()
    print(f"  ✓ Saved {map_path.name} (6x5 orthogonal, 2 layers)")
    print(f"    SHA-256: {map_hash}")

    # 3. Generate Real .rfjob.zip using Backend ColabBundleProvider
    provider = ColabBundleProvider()
    params = {
        "style_prompt": "16-bit retro stone catacomb, mossy brickwork, warm lighting",
        "negative_prompt": "blurry, photorealistic, chromatic aberration, low quality, noise",
        "seed": 42,
        "denoising_strength": 0.40,
        "guidance_scale": 7.5,
        "num_inference_steps": 30,
        "model_id": "runwayml/stable-diffusion-v1-5",
        "downsampling_method": "nearest"
    }

    job_id, bundle_bytes = provider.prepare_job(
        project_id="sample_crypt_proj",
        params=params,
        tileset_img=tileset_img,
        tileset_filename="crypt_tileset_32x32.png",
        tile_width=16,
        tile_height=16,
        margin=0,
        spacing=0,
        downsampling_method="nearest"
    )

    bundle_path_1 = SAMPLE_DIR / f"{job_id}.rfjob.zip"
    bundle_path_2 = NOTEBOOKS_DIR / "sample_stage05.rfjob.zip"
    bundle_path_3 = SAMPLE_DIR / "sample_stage05.rfjob.zip"

    with open(bundle_path_1, "wb") as f:
        f.write(bundle_bytes)
    with open(bundle_path_2, "wb") as f:
        f.write(bundle_bytes)
    with open(bundle_path_3, "wb") as f:
        f.write(bundle_bytes)

    print(f"  ✓ Generated authentic job bundle: {bundle_path_1.name} ({len(bundle_bytes):,} bytes)")
    print(f"    Mirrored to: {bundle_path_2.relative_to(ROOT_DIR)}")
    print(f"    Mirrored to: {bundle_path_3.relative_to(ROOT_DIR)}")
    print(f"    Job ID: {job_id}")

    print("\n=== All Sample Assets and Job Bundles Ready for Colab Execution ===")


if __name__ == "__main__":
    main()
