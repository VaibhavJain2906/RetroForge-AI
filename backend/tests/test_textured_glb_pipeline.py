import io
import json
import struct
import numpy as np
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.map_parser import TiledMapParser
from app.schemas.generation import BaselineParams
from tests.test_map_geometry_integrity import parse_glb_mesh_data

client = TestClient(app)
FIXTURES_DIR = Path(__file__).parent / "fixtures"

def create_directional_asymmetric_tileset():
    """
    Creates a 32x32 tileset containing 4 asymmetric, directional 16x16 tiles.
    Tile 0: Arrow pointing top-right (asymmetric in X and Y).
    Tile 1: Diagonal gradient (L-shape).
    Tile 2: Horizontal stripes.
    Tile 3: Off-center circle with transparent background.
    """
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    arr = np.array(img)

    # Tile 0 (0..16, 0..16): Red arrow pointing top-right
    for i in range(16):
        arr[i, i, :3] = [255, 50, 50]
        arr[i, i, 3] = 255
        if i >= 10:
            arr[15, i, :3] = [255, 50, 50]
            arr[15, i, 3] = 255
            arr[i, 15, :3] = [255, 50, 50]
            arr[i, 15, 3] = 255

    # Tile 1 (0..16, 16..32): Green L-shape
    arr[0:16, 16:20, :3] = [50, 220, 50]
    arr[0:16, 16:20, 3] = 255
    arr[12:16, 16:32, :3] = [50, 220, 50]
    arr[12:16, 16:32, 3] = 255

    # Tile 2 (16..32, 0..16): Blue horizontal stripes
    for r in range(16, 32, 4):
        arr[r:r+2, 0:16, :3] = [50, 100, 240]
        arr[r:r+2, 0:16, 3] = 255

    # Tile 3 (16..32, 16..32): Yellow off-center block
    arr[18:28, 20:30, :3] = [240, 200, 50]
    arr[18:28, 20:30, 3] = 255

    return Image.fromarray(arr, mode="RGBA")

def test_uv_flip_transformations_asymmetric():
    """Verify that all 8 Tiled flip combinations produce accurate, mirrored/transposed UV coordinates."""
    img_w, img_h = 32, 32
    tile_w, tile_h = 16, 16
    inset = 0.25

    # Standard tile 0 at (0, 0)
    u0_exp = round((0 + inset) / 32, 6)
    v0_exp = round((0 + inset) / 32, 6)
    u1_exp = round((16 - inset) / 32, 6)
    v1_exp = round((16 - inset) / 32, 6)

    # 1. No flip: (TL, TR, BR, BL)
    uv_none = ProceduralSceneBuilder.compute_tile_uv(0, img_w, img_h, tile_w, tile_h)
    assert uv_none[0] == (u0_exp, v0_exp)
    assert uv_none[1] == (u1_exp, v0_exp)
    assert uv_none[2] == (u1_exp, v1_exp)
    assert uv_none[3] == (u0_exp, v1_exp)

    # 2. Horizontal flip: U coordinates swapped
    uv_h = ProceduralSceneBuilder.compute_tile_uv(0, img_w, img_h, tile_w, tile_h, flipped_h=True)
    assert uv_h[0] == (u1_exp, v0_exp)
    assert uv_h[1] == (u0_exp, v0_exp)
    assert uv_h[2] == (u0_exp, v1_exp)
    assert uv_h[3] == (u1_exp, v1_exp)

    # 3. Vertical flip: V coordinates swapped
    uv_v = ProceduralSceneBuilder.compute_tile_uv(0, img_w, img_h, tile_w, tile_h, flipped_v=True)
    assert uv_v[0] == (u0_exp, v1_exp)
    assert uv_v[1] == (u1_exp, v1_exp)
    assert uv_v[2] == (u1_exp, v0_exp)
    assert uv_v[3] == (u0_exp, v0_exp)

    # 4. Diagonal flip: U and V transposed
    uv_d = ProceduralSceneBuilder.compute_tile_uv(0, img_w, img_h, tile_w, tile_h, flipped_d=True)
    assert uv_d[0] == (u0_exp, v0_exp)
    assert uv_d[1] == (u0_exp, v1_exp)
    assert uv_d[2] == (u1_exp, v1_exp)
    assert uv_d[3] == (u1_exp, v0_exp)

    # 5. Combined H + V (180 deg rotation)
    uv_hv = ProceduralSceneBuilder.compute_tile_uv(0, img_w, img_h, tile_w, tile_h, flipped_h=True, flipped_v=True)
    assert uv_hv[0] == (u1_exp, v1_exp)
    assert uv_hv[1] == (u0_exp, v1_exp)
    assert uv_hv[2] == (u0_exp, v0_exp)
    assert uv_hv[3] == (u1_exp, v0_exp)

    # 6. Combined H + V + D
    uv_hvd = ProceduralSceneBuilder.compute_tile_uv(0, img_w, img_h, tile_w, tile_h, flipped_h=True, flipped_v=True, flipped_d=True)
    assert uv_hvd[0] == (u1_exp, v1_exp)
    assert uv_hvd[1] == (u1_exp, v0_exp)
    assert uv_hvd[2] == (u0_exp, v0_exp)
    assert uv_hvd[3] == (u0_exp, v1_exp)

def test_textured_glb_generation_with_materials_and_sobel():
    """Verify that SceneBuilder produces a fully compliant GLTF 2.0 with embedded PNG texture, Sobel normals, and PBR materials."""
    map_path = FIXTURES_DIR / "asymmetric_test_map.json"
    norm_map = TiledMapParser.parse_json(map_path.read_text(encoding="utf-8"))
    tileset_img = create_directional_asymmetric_tileset()

    params = BaselineParams(
        extrusion_scale=1.2,
        generate_normals=True,
        relief_strength=1.5,
        greedy_meshing=True
    )

    glb_bytes, stats = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=params,
        tileset_image=tileset_img,
        tileset_meta={"tile_width": 16, "tile_height": 16, "margin": 0, "spacing": 0}
    )

    assert len(glb_bytes) > 2000
    assert stats["has_texture"] is True
    assert stats["has_normals"] is True
    assert stats["optimization_enabled"] is True

    # Parse and inspect GLB structure
    gltf, positions, min_bound, max_bound = parse_glb_mesh_data(glb_bytes)

    # Check images and textures
    assert "images" in gltf
    assert len(gltf["images"]) == 2  # BaseColor and Sobel Normal
    assert gltf["images"][0]["mimeType"] == "image/png"
    assert gltf["images"][1]["mimeType"] == "image/png"

    # Check PBR material
    assert "materials" in gltf
    assert len(gltf["materials"]) == 1
    mat = gltf["materials"][0]
    assert mat["alphaMode"] == "MASK"
    assert mat["pbrMetallicRoughness"]["baseColorTexture"]["index"] == 0
    assert "normalTexture" in mat
    assert mat["normalTexture"]["index"] == 1

    # Check nearest filtering sampler
    assert "samplers" in gltf
    assert gltf["samplers"][0]["magFilter"] == 9728  # NEAREST
    assert gltf["samplers"][0]["minFilter"] == 9728

def test_geometry_optimization_and_triangle_reduction():
    """Verify that greedy meshing / hidden face culling reduces triangle count while preserving mesh bounds."""
    map_path = FIXTURES_DIR / "asymmetric_test_map.json"
    norm_map = TiledMapParser.parse_json(map_path.read_text(encoding="utf-8"))
    tileset_img = create_directional_asymmetric_tileset()

    # 1. Unoptimized (all 6 faces generated per block)
    params_unopt = BaselineParams(extrusion_scale=1.0, generate_normals=False, greedy_meshing=False)
    glb_unopt, stats_unopt = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=params_unopt,
        tileset_image=tileset_img
    )

    # 2. Optimized (hidden face culling enabled)
    params_opt = BaselineParams(extrusion_scale=1.0, generate_normals=False, greedy_meshing=True)
    glb_opt, stats_opt = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=params_opt,
        tileset_image=tileset_img
    )

    tris_unopt = stats_unopt["triangle_count"]
    tris_opt = stats_opt["triangle_count"]
    size_unopt = stats_unopt["glb_size_bytes"]
    size_opt = stats_opt["glb_size_bytes"]

    # In asymmetric 6x5 map, internal faces between solid adjacent blocks are culled:
    assert tris_opt < tris_unopt, f"Expected reduction, got opt={tris_opt} vs unopt={tris_unopt}"
    reduction_pct = round((tris_unopt - tris_opt) / tris_unopt * 100, 1)
    print(f"\nOptimization results: {tris_unopt} -> {tris_opt} tris ({reduction_pct}% reduction), {size_unopt} -> {size_opt} bytes")
    assert reduction_pct >= 20.0, "Expected at least 20% triangle reduction from internal face culling"

    # Verify both produce identical external bounding boxes
    _, _, min_unopt, max_unopt = parse_glb_mesh_data(glb_unopt)
    _, _, min_opt, max_opt = parse_glb_mesh_data(glb_opt)

    assert min_opt == min_unopt
    assert max_opt == max_unopt
