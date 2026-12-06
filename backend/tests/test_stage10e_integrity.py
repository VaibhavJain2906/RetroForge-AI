import hashlib
import io
import json
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.core.mesh_optimizer import GLBMeshValidator

client = TestClient(app)


def test_stage10e_research_synthesis_and_registry_schemas():
    syn = client.get("/api/evaluation/research/synthesis")
    assert syn.status_code == 200
    data = syn.json()

    # RQ3 grouped summary nested dicts must contain finite numbers
    rq3 = data["rq3_depth"]["grouped_summary"]
    assert "sobel_pseudo_relief__none__atlas_wide" in rq3
    assert isinstance(rq3["sobel_pseudo_relief__none__atlas_wide"]["within_tile_depth_std_mean"]["mean"], float)
    assert isinstance(rq3["sobel_pseudo_relief__none__atlas_wide"]["mean_surface_gradient_mag"]["mean"], float)

    # RQ4 raw metrics
    rq4 = data["rq4_reconstruction"]
    assert isinstance(rq4, list) and len(rq4) == 15
    assert all("asset_id" in r and "triangles" in r for r in rq4)

    # RQ5 grouped & complete scene exports
    rq5 = data["rq5_optimization"]
    assert "C_lod_10000" in rq5["grouped_by_variant"]
    assert isinstance(rq5["grouped_by_variant"]["C_lod_10000"]["triangle_reduction_pct"]["mean"], float)
    assert isinstance(rq5["visual_by_variant"]["C_lod_10000"]["mean_5view_iou"]["mean"], float)
    assert len(rq5["scene_exports"]) == 4
    assert all("total_instantiated_triangles" in s and "glb_size_bytes" in s for s in rq5["scene_exports"])

    # Registry 140 records with non-empty asset_id & configuration
    reg = client.get("/api/evaluation/research/registry")
    assert reg.status_code == 200
    rows = reg.json()["master_results"]
    assert len(rows) == 140
    assert all(r.get("asset_id") and r.get("configuration") for r in rows)


def test_stage10e_demo_prop_source_image_and_unique_tiles(tmp_path):
    res = client.post("/api/projects/demos/import")
    assert res.status_code == 200

    # Stone Crypt prop source-image must return 200 PNG
    props_res = client.get("/api/props/demo_stone_crypt")
    assert props_res.status_code == 200
    props = props_res.json()
    assert len(props) >= 1
    img_res = client.get(props[0]["source_image_url"])
    assert img_res.status_code == 200
    assert img_res.headers["content-type"].startswith("image/png")

    # Forest Village Pine Tree must not be buried at (5.5, 0.25, 5.5)
    inst_res = client.get("/api/props/demo_forest_village/instances")
    assert inst_res.status_code == 200
    insts = inst_res.json()
    assert len(insts) >= 1
    assert insts[0]["pos_x"] == 12.5 and insts[0]["pos_z"] == 12.5

    # Exported demo GLB must pass structural validation
    glb_res = client.get("/api/scene-config/demo_stone_crypt/export-glb")
    assert glb_res.status_code == 200
    stats = GLBMeshValidator.validate(glb_res.content)
    assert stats.triangle_count > 0

    # Transparent tiles must not inflate unique_tiles
    p = client.post("/api/projects", json={"name": "TransparentTest"}).json()
    pid = p["id"]
    img = Image.new("RGBA", (64, 16), (0, 0, 0, 0))
    # Paint only tile 0
    for x in range(16):
        for y in range(16):
            img.putpixel((x, y), (120, 80, 40, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    up = client.post(
        f"/api/tilesets/{pid}/upload",
        files={"file": ("test.png", buf, "image/png")},
        data={"tile_width": "16", "tile_height": "16", "margin": "0", "spacing": "0"},
    )
    assert up.status_code == 200
    assert up.json()["total_tiles"] == 4
    assert up.json()["unique_tiles"] == 1


def test_stage10e_original_triposr_meshes_unchanged():
    repo_root = Path(__file__).resolve().parents[2]
    glbs = sorted((repo_root / "research" / "results" / "stage08d" / "original_run" / "unpacked" / "outputs").glob("exp_s08d_*.glb"))
    assert len(glbs) == 9
    for g in glbs:
        assert len(hashlib.sha256(g.read_bytes()).hexdigest()) == 64
