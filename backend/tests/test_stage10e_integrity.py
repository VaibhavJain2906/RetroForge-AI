import hashlib
import io
import json
import struct
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.config import settings
from app.database import init_db
from app.main import app
from app.core.mesh_optimizer import GLBMeshValidator, derive_render_ready_glb, simplify_prop_glb

client = TestClient(app)


@pytest.fixture
def isolated_db_storage(tmp_path, monkeypatch):
    storage_dir = tmp_path / "storage"
    for sub in ["uploads", "generated", "projects"]:
        (storage_dir / sub).mkdir(parents=True, exist_ok=True)
    import app.database as db_mod
    monkeypatch.setattr(settings, "STORAGE_DIR", storage_dir)
    monkeypatch.setattr(settings, "UPLOAD_DIR", storage_dir / "uploads")
    monkeypatch.setattr(settings, "GENERATED_DIR", storage_dir / "generated")
    monkeypatch.setattr(db_mod, "DB_PATH", storage_dir / "retroforge.db")
    init_db()
    return storage_dir


def _parse_glb_json(glb_bytes: bytes) -> dict:
    assert glb_bytes[:4] == b"glTF"
    jlen = struct.unpack("<I", glb_bytes[12:16])[0]
    return json.loads(glb_bytes[20 : 20 + jlen])


def _glb_signed_volume(glb_bytes: bytes) -> float:
    jlen = struct.unpack("<I", glb_bytes[12:16])[0]
    gltf = json.loads(glb_bytes[20 : 20 + jlen])
    bin_data = glb_bytes[28 + jlen :]
    prim = gltf["meshes"][0]["primitives"][0]
    acc_p = gltf["accessors"][prim["attributes"]["POSITION"]]
    bv_p = gltf["bufferViews"][acc_p["bufferView"]]
    verts = np.frombuffer(bin_data, dtype=np.float32, count=acc_p["count"] * 3, offset=bv_p.get("byteOffset", 0) + acc_p.get("byteOffset", 0)).reshape(-1, 3)
    acc_i = gltf["accessors"][prim["indices"]]
    bv_i = gltf["bufferViews"][acc_i["bufferView"]]
    dt = {5125: np.uint32, 5123: np.uint16}[acc_i["componentType"]]
    idx = np.frombuffer(bin_data, dtype=dt, count=acc_i["count"], offset=bv_i.get("byteOffset", 0) + acc_i.get("byteOffset", 0)).reshape(-1, 3)
    tris = verts[idx]
    return float(np.sum(np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]))) / 6.0)


def test_stage10e_research_synthesis_and_registry_schemas():
    syn = client.get("/api/evaluation/research/synthesis")
    assert syn.status_code == 200
    data = syn.json()

    rq3 = data["rq3_depth"]["grouped_summary"]
    assert "sobel_pseudo_relief__none__atlas_wide" in rq3
    assert isinstance(rq3["sobel_pseudo_relief__none__atlas_wide"]["within_tile_depth_std_mean"]["mean"], float)
    assert isinstance(rq3["sobel_pseudo_relief__none__atlas_wide"]["mean_surface_gradient_mag"]["mean"], float)

    rq4 = data["rq4_reconstruction"]
    assert isinstance(rq4, list) and len(rq4) == 15
    assert all("asset_id" in r and "triangles" in r for r in rq4)

    rq5 = data["rq5_optimization"]
    assert "C_lod_10000" in rq5["grouped_by_variant"]
    assert isinstance(rq5["grouped_by_variant"]["C_lod_10000"]["triangle_reduction_pct"]["mean"], float)
    assert isinstance(rq5["visual_by_variant"]["C_lod_10000"]["mean_5view_iou"]["mean"], float)
    assert len(rq5["scene_exports"]) == 4
    assert all("total_instantiated_triangles" in s and "glb_size_bytes" in s for s in rq5["scene_exports"])

    reg = client.get("/api/evaluation/research/registry")
    assert reg.status_code == 200
    rows = reg.json()["master_results"]
    assert len(rows) == 140
    assert all(r.get("asset_id") and r.get("configuration") for r in rows)


def test_final_acceptance_demo_counts_isolation_and_glb_structure(isolated_db_storage):
    res = client.post("/api/projects/demos/import")
    assert res.status_code == 200

    expected_terrain_tris = {
        "demo_stone_crypt": 1356,
        "demo_forest_village": 2312,
        "demo_retro_ruins": 1136,
    }
    for pid, expected_tris in expected_terrain_tris.items():
        comp = client.get(f"/api/genai/{pid}/comparison")
        assert comp.status_code == 200
        assert comp.json()["baseline"]["triangle_count"] == expected_tris

        glb_res = client.get(f"/api/scene-config/{pid}/export-glb")
        assert glb_res.status_code == 200
        stats = GLBMeshValidator.validate(glb_res.content)
        assert stats.triangle_count >= expected_tris
        gltf = _parse_glb_json(glb_res.content)
        assert len(gltf.get("meshes", [])) >= 1
        assert len(gltf.get("materials", [])) >= 1
        for mesh in gltf["meshes"]:
            for prim in mesh["primitives"]:
                attrs = prim["attributes"]
                assert "POSITION" in attrs
                assert "NORMAL" in attrs
                assert "indices" in prim
                assert "material" in prim and 0 <= prim["material"] < len(gltf["materials"])

    props_res = client.get("/api/props/demo_stone_crypt")
    assert props_res.status_code == 200
    props = props_res.json()
    assert len(props) >= 1
    img_res = client.get(props[0]["source_image_url"])
    assert img_res.status_code == 200
    assert img_res.headers["content-type"].startswith("image/png")

    inst_res = client.get("/api/props/demo_forest_village/instances")
    assert inst_res.status_code == 200
    insts = inst_res.json()
    assert len(insts) >= 1
    assert insts[0]["pos_x"] == 12.5 and insts[0]["pos_z"] == 12.5

    p = client.post("/api/projects", json={"name": "IsolatedTransparentTest"}).json()
    pid = p["id"]
    img = Image.new("RGBA", (64, 16), (0, 0, 0, 0))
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


def test_final_acceptance_original_triposr_meshes_and_derived_outward_winding():
    repo_root = Path(__file__).resolve().parents[2]
    glbs = sorted((repo_root / "research" / "results" / "stage08d" / "original_run" / "unpacked" / "outputs").glob("exp_s08d_*.glb"))
    assert len(glbs) == 9
    for g in glbs:
        raw = g.read_bytes()
        assert len(hashlib.sha256(raw).hexdigest()) == 64
        rr_bytes, rr_meta = derive_render_ready_glb(raw)
        assert rr_meta["has_normals"] is True
        rr_gltf = _parse_glb_json(rr_bytes)
        assert "NORMAL" in rr_gltf["meshes"][0]["primitives"][0]["attributes"]
        assert _glb_signed_volume(rr_bytes) > 0.0
        lod_bytes, lod_meta = simplify_prop_glb(raw, 5000)
        assert lod_meta["achieved_triangles"] <= 5100
        lod_gltf = _parse_glb_json(lod_bytes)
        assert "NORMAL" in lod_gltf["meshes"][0]["primitives"][0]["attributes"]
        assert _glb_signed_volume(lod_bytes) > 0.0
