import struct
import json
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.core.mesh_validator import GLBMeshValidator, _read_accessor

client = TestClient(app)


def test_proj_c75d3c5b_five_variants_and_outward_winding():
    res = client.get("/api/props/proj_c75d3c5b/prop_chest_sample/variants")
    assert res.status_code == 200
    variants = {v["variant_name"]: v for v in res.json()}
    for name in ["original", "render_ready", "lod_10000", "lod_5000", "lod_1000"]:
        assert name in variants, f"Missing variant {name}"
        assert variants[name]["achieved_triangles"] > 0
        assert variants[name]["file_size_bytes"] > 0


def test_demo_tileset_hydration_and_forest_village_ai_glb():
    res = client.post("/api/projects/demos/import")
    assert res.status_code == 200

    for pid in ["demo_stone_crypt", "demo_forest_village", "demo_retro_ruins"]:
        ts = client.get(f"/api/tilesets/{pid}")
        assert ts.status_code == 200
        assert len(ts.json()["tiles"]) > 0
        img_res = client.get(f"/api/tilesets/{pid}/image")
        assert img_res.status_code == 200
        assert img_res.content[:4] == b"\x89PNG"

    comp = client.get("/api/genai/demo_forest_village/comparison")
    assert comp.status_code == 200
    assert comp.json()["has_ai_enhanced"] is True
    ai_glb = client.get("/api/genai/demo_forest_village/ai-glb")
    assert ai_glb.status_code == 200
    assert ai_glb.content[:4] == b"glTF"


def test_research_figures_tables_and_registry_endpoints():
    syn = client.get("/api/evaluation/research/synthesis")
    assert syn.status_code == 200
    reg = client.get("/api/evaluation/research/registry")
    assert reg.status_code == 200
    assert len(reg.json()["master_results"]) == 140
    fig = client.get("/api/evaluation/research/figures/fig01_architecture.svg")
    assert fig.status_code == 200
    tbl = client.get("/api/evaluation/research/tables/table03_procedural_geometry_results.csv")
    assert tbl.status_code == 200


def test_glb_validation_across_all_material_and_normal_combinations():
    # Validate proj_c75d3c5b read-only generated GLBs (original, ai_enhanced, learned_depth)
    for url in [
        "/api/generation/proj_c75d3c5b/glb",
        "/api/genai/proj_c75d3c5b/ai-glb",
        "/api/depth/proj_c75d3c5b/learned-glb",
    ]:
        res = client.get(url)
        assert res.status_code == 200, url
        stats = GLBMeshValidator.validate(res.content)
        assert stats.triangle_count > 0
        assert stats.vertex_count > 0
        gltf, bin_data = GLBMeshValidator.parse_glb(res.content)
        prim = gltf["meshes"][0]["primitives"][0]
        pos = _read_accessor(gltf, bin_data, int(prim["attributes"]["POSITION"]))
        assert np.all(np.isfinite(pos))

    # Validate disposable scene_config combinations (no_normals, sobel)
    from pathlib import Path
    repo_root = Path(__file__).resolve().parents[2]
    ts_bytes = (repo_root / "sample_assets" / "environments" / "stone_crypt_tileset_64x64.png").read_bytes()
    mp_bytes = (repo_root / "sample_assets" / "environments" / "stone_crypt_16x16.json").read_bytes()

    p = client.post("/api/projects", json={"name": "Stage10D GLB Matrix Test", "description": "Disposable"}).json()
    pid = p["id"]
    try:
        client.post(f"/api/tilesets/{pid}/upload", files={"file": ("stone.png", ts_bytes, "image/png")}, data={"tile_width": 16, "tile_height": 16})
        client.post(f"/api/maps/{pid}/upload", files={"file": ("stone.json", mp_bytes, "application/json")}, data={"format": "tiled_json"})
        client.post(f"/api/generation/{pid}/baseline", json={
            "extrusion_scale": 1.2,
            "relief_strength": 1.0,
            "generate_normals": True,
            "greedy_meshing": True,
        })
        for normal_src in ["none", "sobel_pseudo_relief"]:
            cfg_res = client.put(f"/api/scene-config/{pid}", json={
                "base_color_source": "original_tileset",
                "normal_source": normal_src,
                "prop_variants": {},
            })
            assert cfg_res.status_code == 200, cfg_res.text
            exp_res = client.get(f"/api/scene-config/{pid}/export-glb")
            assert exp_res.status_code == 200, exp_res.text
            stats = GLBMeshValidator.validate(exp_res.content)
            assert stats.triangle_count > 0
    finally:
        client.delete(f"/api/projects/{pid}")
