import io
import json
import struct
import zipfile
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import settings
from app.core.gltf_exporter import BinaryGLTFBuilder
from app.core.mesh_optimizer import derive_render_ready_glb, simplify_prop_glb
from app.core.mesh_validator import GLBMeshValidator, _read_accessor
from app.core.storage_paths import StoragePathError, resolve_storage_path, to_storage_relative
from app.database import init_db
from app.main import app


@pytest.fixture
def isolated_s07(tmp_path, monkeypatch):
    import app.database as db_mod

    storage = tmp_path / "storage"
    (storage / "uploads").mkdir(parents=True, exist_ok=True)
    (storage / "generated").mkdir(parents=True, exist_ok=True)
    (storage / "projects").mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "STORAGE_DIR", storage)
    monkeypatch.setattr(settings, "UPLOAD_DIR", storage / "uploads")
    monkeypatch.setattr(settings, "GENERATED_DIR", storage / "generated")
    monkeypatch.setattr(db_mod, "DB_PATH", storage / "retroforge.db")
    init_db()
    return storage


def _make_png(w=32, h=32, color=(120, 180, 90, 255)) -> bytes:
    im = Image.new("RGBA", (w, h), color)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_dense_vc_sphere_glb(subdiv_n: int = 24) -> bytes:
    """Creates a multi-triangle vertex-colored GLB for QEM simplification testing."""
    pts = []
    cols = []
    faces = []
    for i in range(subdiv_n + 1):
        lat = np.pi * i / subdiv_n
        for j in range(subdiv_n + 1):
            lon = 2 * np.pi * j / subdiv_n
            x = np.sin(lat) * np.cos(lon)
            y = np.cos(lat)
            z = np.sin(lat) * np.sin(lon)
            pts.append([x, y, z])
            cols.append([int((x + 1) * 127), int((y + 1) * 127), int((z + 1) * 127), 255])
    for i in range(subdiv_n):
        for j in range(subdiv_n):
            a = i * (subdiv_n + 1) + j
            b = a + 1
            c = a + (subdiv_n + 1)
            d = c + 1
            faces.append([a, c, b])
            faces.append([b, c, d])
    from app.core.mesh_optimizer import build_glb_from_arrays
    return build_glb_from_arrays(np.array(pts, dtype=np.float32), np.array(faces, dtype=np.int64), colors=np.array(cols, dtype=np.uint8))


def test_top_face_ccw_winding_and_normal_consistency():
    b = BinaryGLTFBuilder()
    b.add_cube(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
    glb = b.build_glb()
    gltf, bin_data = GLBMeshValidator.parse_glb(glb)
    prim = gltf["meshes"][0]["primitives"][0]
    pos = _read_accessor(gltf, bin_data, prim["attributes"]["POSITION"])
    nrm = _read_accessor(gltf, bin_data, prim["attributes"]["NORMAL"])
    idx = _read_accessor(gltf, bin_data, prim["indices"]).reshape((-1, 3))

    # Every triangle's geometric cross-product winding must align with its stored vertex normal (+dot > 0.9)
    for tri in idx:
        v0, v1, v2 = pos[tri[0]], pos[tri[1]], pos[tri[2]]
        geo_n = np.cross(v1 - v0, v2 - v0)
        geo_n /= np.linalg.norm(geo_n)
        assert float(np.dot(geo_n, nrm[tri[0]])) > 0.99


def test_portable_storage_paths_and_relocation(isolated_s07):
    f = isolated_s07 / "uploads" / "proj_x" / "tileset" / "ts.png"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"ok")

    rel = to_storage_relative(f)
    assert rel == "uploads/proj_x/tileset/ts.png"
    assert resolve_storage_path(rel) == f.resolve()

    # Simulate relocated Windows & macOS legacy absolute paths
    assert resolve_storage_path(r"D:\OldPC\RetroForge-AI\backend\storage\uploads\proj_x\tileset\ts.png") == f.resolve()
    assert resolve_storage_path("/Users/other/Desktop/storage/uploads/proj_x/tileset/ts.png") == f.resolve()

    # Reject traversal and escapes
    with pytest.raises(StoragePathError):
        resolve_storage_path("../secret.txt")
    with pytest.raises(StoragePathError):
        resolve_storage_path("/etc/passwd")


def test_mesh_simplification_preserves_colors_and_normals():
    dense = _make_dense_vc_sphere_glb(24)  # 24*24*2 = 1152 tris
    rr, rr_meta = derive_render_ready_glb(dense)
    assert rr_meta["has_normals"] is True and rr_meta["has_vertex_colors"] is True

    simp, s_meta = simplify_prop_glb(dense, 300)
    assert s_meta["achieved_triangles"] <= 350
    assert s_meta["has_vertex_colors"] is True
    assert s_meta["has_normals"] is True
    stats = GLBMeshValidator.validate(simp)
    assert stats.has_vertex_colors is True


def test_stage07_unified_workflow_config_collisions_and_shared_export(isolated_s07):
    client = TestClient(app)
    pid = client.post("/api/projects", json={"name": "S07 Test", "description": "Isolated"}).json()["id"]

    # Upload tileset & map
    assert client.post(f"/api/tilesets/{pid}/upload", files={"file": ("ts.png", _make_png(32, 32), "image/png")}, data={"tile_width": "16", "tile_height": "16"}).status_code == 200
    map_json = json.dumps({
        "width": 4, "height": 4, "tilewidth": 16, "tileheight": 16, "orientation": "orthogonal", "infinite": False,
        "tilesets": [{"firstgid": 1, "name": "ts", "tilewidth": 16, "tileheight": 16, "tilecount": 4, "columns": 2}],
        "layers": [
            {"id": 1, "name": "Ground", "type": "tilelayer", "width": 4, "height": 4, "data": [1]*16, "properties": [{"name": "elevation", "type": "float", "value": 0.0}]},
            {"id": 2, "name": "Walls", "type": "tilelayer", "width": 4, "height": 4, "data": [2,0,0,0] + [0]*12, "properties": [{"name": "elevation", "type": "float", "value": 1.0}]},
        ],
    }).encode("utf-8")
    assert client.post(f"/api/maps/{pid}/upload", files={"file": ("m.json", map_json, "application/json")}).status_code == 200

    # Procedural baseline generation
    assert client.post(f"/api/generation/{pid}/baseline", json={"extrusion_scale": 1.2, "relief_strength": 1.0, "generate_normals": True, "greedy_meshing": True}).status_code == 200

    wf = client.get(f"/api/workflow/{pid}").json()
    assert wf["steps"]["baseline_terrain"] == "validated"

    # Upload prop, import synthetic fixture, optimize to 300 tris, place 2 instances (1 colliding with wall (0,0))
    prop_id = client.post(f"/api/props/{pid}/upload", files={"file": ("p.png", _make_png(16, 16), "image/png")}, data={"name": "Sphere", "category": "Rock"}).json()["id"]
    job_id = client.post(f"/api/props/{pid}/{prop_id}/export-bundle", json={}).headers["X-Prop-Job-Id"]
    dense = _make_dense_vc_sphere_glb(20)
    zbuf = io.BytesIO()
    import hashlib
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("prop_result_manifest.json", json.dumps({
            "manifest_version": "1.0.0", "job_id": job_id, "project_id": pid, "prop_id": prop_id,
            "status": "completed", "model_id": "stabilityai/TripoSR", "provenance": "synthetic_test_fixture",
            "material_type": "vertex_colors", "mesh_filename": f"{prop_id}.glb", "mesh_sha256": hashlib.sha256(dense).hexdigest(),
        }))
        zf.writestr(f"{prop_id}.glb", dense)
    assert client.post(f"/api/props/{pid}/{prop_id}/import-bundle", files={"file": ("r.zip", zbuf.getvalue(), "application/zip")}).status_code == 200

    opt = client.post(f"/api/props/{pid}/{prop_id}/optimize", json={"variant_name": "lod_300", "target_triangles": 300})
    assert opt.status_code == 200

    # Place 1st instance inside wall (0,0) -> collision detected!
    client.post(f"/api/props/{pid}/instances", json={"prop_id": prop_id, "pos_x": 0.5, "pos_z": 0.5})
    client.post(f"/api/props/{pid}/instances", json={"prop_id": prop_id, "pos_x": 2.5, "pos_z": 2.5})
    col = client.get(f"/api/props/{pid}/collisions").json()
    assert col["has_collision"] is True and len(col["terrain_collisions"]) == 1

    # Explicit scene config selecting lod_300 & export complete scene GLB -> shared mesh reference!
    assert client.put(f"/api/scene-config/{pid}", json={"base_color_source": "original_tileset", "normal_source": "sobel_pseudo_relief", "prop_variants": {prop_id: "lod_300"}}).status_code == 200
    comp = client.get(f"/api/scene-config/{pid}/export-glb")
    assert comp.status_code == 200
    gltf, _ = GLBMeshValidator.parse_glb(comp.content)
    # 1 terrain mesh + 1 shared prop mesh = 2 meshes total, referenced by 3 nodes
    assert len(gltf["meshes"]) == 2
    assert len(gltf["nodes"]) == 3

    # Research sync & CSV export
    assert client.post(f"/api/research/experiments/sync/{pid}").json()["synced_records"] >= 2
    csv_res = client.get(f"/api/research/experiments/export?project_id={pid}&format=csv")
    assert csv_res.status_code == 200 and "mesh_simplification" in csv_res.text
