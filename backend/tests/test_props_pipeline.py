import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import settings
from app.core.gltf_exporter import BinaryGLTFBuilder
from app.core.mesh_validator import GLBMeshValidator, MeshValidationError
from app.core.providers.colab_prop_provider import ColabPropProvider, PropSecurityError
from app.core.scene_composer import compose_complete_scene_glb
from app.database import init_db
from app.main import app


@pytest.fixture
def isolated_env(tmp_path, monkeypatch):
    """Isolates SQLite DB and storage directories to tmp_path so production/research data is untouched."""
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


def _make_png_bytes(w=16, h=16, color=(200, 120, 40, 255)) -> bytes:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            img.putpixel((x, y), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_valid_cube_glb() -> bytes:
    builder = BinaryGLTFBuilder()
    builder.add_cube(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
    return builder.build_glb()


def _make_prop_result_zip(
    project_id: str,
    prop_id: str,
    job_id: str,
    glb_bytes: bytes,
    tamper_hash: bool = False,
    extra_entries: int = 0,
    bad_entry_name: str = None,
) -> bytes:
    mesh_sha = "0" * 64 if tamper_hash else hashlib.sha256(glb_bytes).hexdigest()
    manifest = {
        "manifest_version": "1.0.0",
        "job_id": job_id,
        "project_id": project_id,
        "prop_id": prop_id,
        "status": "completed",
        "model_id": "stabilityai/TripoSR",
        "model_revision": "main",
        "provenance": "synthetic_test_fixture",
        "material_type": "vertex_colors",
        "mesh_filename": f"{prop_id}.glb",
        "mesh_sha256": mesh_sha,
        "hardware": {"device": "cpu", "gpu_model": "Synthetic Test Fixture"},
        "telemetry": {"inference_time_seconds": 0.01},
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("prop_result_manifest.json", json.dumps(manifest))
        zf.writestr(bad_entry_name or f"{prop_id}.glb", glb_bytes)
        for i in range(extra_entries):
            zf.writestr(f"extra_{i}.txt", "x")
    return buf.getvalue()


def test_mesh_validator_accepts_valid_and_rejects_malformed():
    valid_glb = _make_valid_cube_glb()
    stats = GLBMeshValidator.validate(valid_glb)
    assert stats.vertex_count == 24
    assert stats.triangle_count == 12
    assert stats.bbox_size == [1.0, 1.0, 1.0]

    # 1. External URI rejection
    gltf, bin_data = GLBMeshValidator.parse_glb(valid_glb)
    gltf["images"] = [{"uri": "https://evil.example.com/tex.png"}]
    j_bytes = json.dumps(gltf).encode("utf-8")
    j_bytes += b" " * ((4 - len(j_bytes) % 4) % 4)
    total = 12 + 8 + len(j_bytes) + 8 + len(bin_data)
    evil_glb = struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<II", len(j_bytes), 0x4E4F534A) + j_bytes + struct.pack("<II", len(bin_data), 0x004E4942) + bin_data
    with pytest.raises(MeshValidationError, match="External image URI prohibited"):
        GLBMeshValidator.validate(evil_glb)

    # 2. Non-finite vertex coordinate (NaN) rejection
    gltf2, bin2 = GLBMeshValidator.parse_glb(valid_glb)
    pos_acc = gltf2["accessors"][gltf2["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    bv = gltf2["bufferViews"][pos_acc["bufferView"]]
    off = int(bv.get("byteOffset", 0)) + int(pos_acc.get("byteOffset", 0))
    bad_bin = bytearray(bin2)
    bad_bin[off:off + 4] = struct.pack("<f", float("nan"))
    j2 = json.dumps(gltf2).encode("utf-8")
    j2 += b" " * ((4 - len(j2) % 4) % 4)
    nan_glb = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j2) + 8 + len(bad_bin)) + struct.pack("<II", len(j2), 0x4E4F534A) + j2 + struct.pack("<II", len(bad_bin), 0x004E4942) + bytes(bad_bin)
    with pytest.raises(MeshValidationError, match="Non-finite"):
        GLBMeshValidator.validate(nan_glb)

    # 3. Invalid face index out-of-bounds rejection
    gltf3, bin3 = GLBMeshValidator.parse_glb(valid_glb)
    idx_acc = gltf3["accessors"][gltf3["meshes"][0]["primitives"][0]["indices"]]
    ibv = gltf3["bufferViews"][idx_acc["bufferView"]]
    ioff = int(ibv.get("byteOffset", 0)) + int(idx_acc.get("byteOffset", 0))
    bad_ibin = bytearray(bin3)
    bad_ibin[ioff:ioff + 2] = struct.pack("<H", 9999)
    j3 = json.dumps(gltf3).encode("utf-8")
    j3 += b" " * ((4 - len(j3) % 4) % 4)
    oob_glb = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j3) + 8 + len(bad_ibin)) + struct.pack("<II", len(j3), 0x4E4F534A) + j3 + struct.pack("<II", len(bad_ibin), 0x004E4942) + bytes(bad_ibin)
    with pytest.raises(MeshValidationError, match="Face index out of vertex bounds"):
        GLBMeshValidator.validate(oob_glb)


def test_prop_bundle_security_and_strict_association(isolated_env):
    provider = ColabPropProvider()
    glb = _make_valid_cube_glb()

    # Strict cross-project rejection (no sample_ prefix reassociation)
    z_cross = _make_prop_result_zip("sample_other", "prop_1", "rfpjob_1", glb)
    with pytest.raises(PropSecurityError, match="Strict project mismatch"):
        provider.import_results("proj_target", "prop_1", z_cross)

    # Hash mismatch rejection
    z_tamper = _make_prop_result_zip("proj_target", "prop_1", "rfpjob_1", glb, tamper_hash=True)
    with pytest.raises(PropSecurityError, match="SHA-256 mismatch"):
        provider.import_results("proj_target", "prop_1", z_tamper)

    # Path traversal rejection
    z_trav = _make_prop_result_zip("proj_target", "prop_1", "rfpjob_1", glb, bad_entry_name="../evil.glb")
    with pytest.raises(PropSecurityError, match="Path traversal"):
        provider.import_results("proj_target", "prop_1", z_trav)

    # Excessive entries rejection
    z_many = _make_prop_result_zip("proj_target", "prop_1", "rfpjob_1", glb, extra_entries=26)
    with pytest.raises(PropSecurityError, match="maximum entry count"):
        provider.import_results("proj_target", "prop_1", z_many)


def test_end_to_end_prop_api_instances_and_complete_scene_glb(isolated_env):
    client = TestClient(app)

    # 1. Create disposable project
    p_res = client.post("/api/projects", json={"name": "Disposable Prop Test", "description": "Isolated"})
    assert p_res.status_code in (200, 201)
    pid = p_res.json()["id"]

    # 2. Reject invalid PNG upload
    bad_up = client.post(
        f"/api/props/{pid}/upload",
        files={"file": ("fake.png", b"NOTAPNG", "image/png")},
        data={"name": "Fake", "category": "Other"},
    )
    assert bad_up.status_code == 400

    # 3. Upload valid PNG prop with preprocessing
    png_bytes = _make_png_bytes(16, 16)
    up_res = client.post(
        f"/api/props/{pid}/upload",
        files={"file": ("chest.png", png_bytes, "image/png")},
        data={"name": "Test Chest", "category": "Treasure chest", "upscale_factor": "4", "padding_px": "4"},
    )
    assert up_res.status_code == 200
    prop = up_res.json()
    prop_id = prop["id"]
    assert prop["category"] == "Treasure chest"
    assert prop["provenance"] == "pending_reconstruction"
    assert any("nearest_upscale" in op for op in prop["preprocessing"]["operations_applied"])

    # 4. Export .rfpjob.zip and verify manifest
    exp_res = client.post(f"/api/props/{pid}/{prop_id}/export-bundle", json={"mc_resolution": 192, "seed": 42})
    assert exp_res.status_code == 200
    job_id = exp_res.headers["X-Prop-Job-Id"]
    with zipfile.ZipFile(io.BytesIO(exp_res.content), "r") as zf:
        manifest = json.loads(zf.read("prop_manifest.json"))
        assert manifest["project_id"] == pid
        assert manifest["prop_id"] == prop_id
        assert manifest["job_id"] == job_id

    # 5. Import synthetic fixture bundle
    cube_glb = _make_valid_cube_glb()
    res_zip = _make_prop_result_zip(pid, prop_id, job_id, cube_glb)
    imp_res = client.post(
        f"/api/props/{pid}/{prop_id}/import-bundle",
        files={"file": ("result.zip", res_zip, "application/zip")},
    )
    assert imp_res.status_code == 200
    assert imp_res.json()["geometry_stats"]["triangle_count"] == 12

    # 6. Rename & place two instances with transforms
    ren = client.patch(f"/api/props/{pid}/{prop_id}", json={"name": "Renamed Chest"})
    assert ren.status_code == 200 and ren.json()["name"] == "Renamed Chest"

    i1 = client.post(f"/api/props/{pid}/instances", json={"prop_id": prop_id, "pos_x": 1.5, "pos_z": 2.0, "rot_y": 45.0, "scale_x": 1.2, "scale_y": 1.2, "scale_z": 1.2})
    assert i1.status_code == 200
    inst_id = i1.json()["id"]
    upd = client.patch(f"/api/props/{pid}/instances/{inst_id}", json={"pos_x": 2.5})
    assert upd.status_code == 200 and upd.json()["pos_x"] == 2.5

    # 7. Create a baseline terrain GLB and export complete scene GLB
    gen_dir = settings.GENERATED_DIR / pid
    gen_dir.mkdir(parents=True, exist_ok=True)
    (gen_dir / "scene.glb").write_bytes(_make_valid_cube_glb())

    comp_res = client.get(f"/api/props/{pid}/complete-scene-glb?terrain_mode=baseline")
    assert comp_res.status_code == 200
    comp_stats = GLBMeshValidator.validate(comp_res.content)
    # 12 terrain tris + 12 prop tris = 24 tris
    assert comp_stats.triangle_count == 24
    gltf_out, _ = GLBMeshValidator.parse_glb(comp_res.content)
    assert len(gltf_out["nodes"]) >= 2


def test_complete_scene_composition_preserves_textures_normals_and_vertex_colors():
    """Verifies terrain baseColorTexture + normalTexture, prop COLOR_0 vertex colors, and transforms survive composition."""
    tex_png = _make_png_bytes(16, 16, (100, 150, 200, 255))
    norm_png = _make_png_bytes(16, 16, (128, 128, 255, 255))
    t_builder = BinaryGLTFBuilder(
        base_color_png=tex_png,
        normal_png=norm_png,
        normal_provenance="learned_relative_depth",
    )
    t_builder.add_cube(0.0, 0.0, 0.0, 2.0, 1.0, 2.0)
    terrain_glb = t_builder.build_glb()

    # Build a prop GLB with COLOR_0 vertex colors
    p_builder = BinaryGLTFBuilder()
    p_builder.add_cube(0.0, 0.0, 0.0, 1.0, 2.0, 1.0)
    p_glb_raw = p_builder.build_glb()
    p_gltf, p_bin = GLBMeshValidator.parse_glb(p_glb_raw)
    n_verts = p_gltf["accessors"][p_gltf["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]["count"]
    vc = np.tile(np.array([0.8, 0.5, 0.2], dtype=np.float32), (n_verts, 1)).tobytes()
    vc_offset = len(p_bin)
    new_p_bin = p_bin + vc
    p_gltf["buffers"][0]["byteLength"] = len(new_p_bin)
    bv_idx = len(p_gltf["bufferViews"])
    p_gltf["bufferViews"].append({"buffer": 0, "byteOffset": vc_offset, "byteLength": len(vc)})
    acc_idx = len(p_gltf["accessors"])
    p_gltf["accessors"].append({
        "bufferView": bv_idx, "componentType": 5126, "count": n_verts, "type": "VEC3",
        "min": [0.8, 0.5, 0.2], "max": [0.8, 0.5, 0.2]
    })
    p_gltf["meshes"][0]["primitives"][0]["attributes"]["COLOR_0"] = acc_idx
    pj = json.dumps(p_gltf, separators=(",", ":")).encode("utf-8")
    pj += b" " * ((4 - len(pj) % 4) % 4)
    p_glb_vc = (
        struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(pj) + 8 + len(new_p_bin))
        + struct.pack("<II", len(pj), 0x4E4F534A) + pj
        + struct.pack("<II", len(new_p_bin), 0x004E4942) + new_p_bin
    )
    p_stats = GLBMeshValidator.validate(p_glb_vc)
    assert p_stats.has_vertex_colors is True

    composed = compose_complete_scene_glb(
        terrain_glb_bytes=terrain_glb,
        prop_assets={"prop_vc": {"glb_bytes": p_glb_vc, "stats": p_stats.model_dump(), "provenance": "ai_reconstructed_prop"}},
        instances=[{
            "id": "inst_vc", "prop_id": "prop_vc", "label": "VC Prop",
            "pos_x": 1.0, "pos_y": 0.0, "pos_z": -1.0,
            "rot_x": 0.0, "rot_y": 90.0, "rot_z": 0.0,
            "scale_x": 1.5, "scale_y": 1.5, "scale_z": 1.5,
            "ground_aligned": True,
        }],
        scene_provenance={"terrain_mode": "learned_depth"},
    )
    c_stats = GLBMeshValidator.validate(composed)
    assert c_stats.has_vertex_colors is True
    assert c_stats.has_uvs is True
    c_gltf, _ = GLBMeshValidator.parse_glb(composed)
    assert len(c_gltf.get("images", [])) == 2
    assert "normalTexture" in c_gltf["materials"][0]
    prop_node = [n for n in c_gltf["nodes"] if n.get("name") == "VC Prop"][0]
    assert prop_node["translation"] == [1.0, 0.0, -1.0]
    assert prop_node["extras"]["provenance"] == "ai_reconstructed_prop"
