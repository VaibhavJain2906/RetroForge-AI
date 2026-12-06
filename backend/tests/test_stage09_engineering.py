"""Stage 09 engineering, research-informed features, job retry, demos, and synthesis API tests."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import settings
from app.database import get_db, init_db
from app.main import app

client = TestClient(app)


@pytest.fixture()
def isolated_storage(tmp_path, monkeypatch):
    orig_storage = settings.STORAGE_DIR
    orig_upload = settings.UPLOAD_DIR
    orig_gen = settings.GENERATED_DIR
    monkeypatch.setattr(settings, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(settings, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(settings, "GENERATED_DIR", tmp_path / "generated")
    (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
    (tmp_path / "generated").mkdir(parents=True, exist_ok=True)
    import app.database as db_mod
    monkeypatch.setattr(db_mod, "DB_PATH", tmp_path / "retroforge.db")
    init_db()
    yield tmp_path
    monkeypatch.setattr(settings, "STORAGE_DIR", orig_storage)
    monkeypatch.setattr(settings, "UPLOAD_DIR", orig_upload)
    monkeypatch.setattr(settings, "GENERATED_DIR", orig_gen)


def _create_project_with_assets(pid_name: str = "Stage09Test"):
    r = client.post("/api/projects/", json={"name": pid_name, "description": "test"})
    assert r.status_code == 201
    pid = r.json()["id"]

    ts_img = Image.new("RGBA", (32, 32), (80, 120, 160, 255))
    buf = io.BytesIO()
    ts_img.save(buf, format="PNG")
    r_ts = client.post(
        f"/api/tilesets/{pid}/upload",
        files={"file": ("tiles.png", buf.getvalue(), "image/png")},
        data={"tile_width": "16", "tile_height": "16"},
    )
    assert r_ts.status_code == 200

    map_json = {
        "width": 2, "height": 2, "tilewidth": 16, "tileheight": 16,
        "orientation": "orthogonal",
        "layers": [{"id": 1, "name": "Ground", "type": "tilelayer", "width": 2, "height": 2, "data": [1, 2, 3, 4], "visible": True}],
    }
    r_mp = client.post(
        f"/api/maps/{pid}/upload",
        files={"file": ("map.json", json.dumps(map_json).encode("utf-8"), "application/json")},
    )
    assert r_mp.status_code == 200
    return pid


def test_prop_baselines_and_relative_reduction_and_retry(isolated_storage):
    pid = _create_project_with_assets()

    spr = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(4, 12):
        for x in range(4, 12):
            spr.putpixel((x, y), (200, 140, 60, 255))
    buf = io.BytesIO()
    spr.save(buf, format="PNG")

    up = client.post(
        f"/api/props/{pid}/upload",
        files={"file": ("chest.png", buf.getvalue(), "image/png")},
        data={"name": "Chest", "category": "Other"},
    )
    assert up.status_code == 200
    prop_id = up.json()["id"]

    # 1. Billboard baseline
    rb = client.post(f"/api/props/{pid}/{prop_id}/generate-baseline", json={"method": "billboard"})
    assert rb.status_code == 200
    assert rb.json()["provenance"] == "procedural_billboard"
    assert rb.json()["triangles"] == 2

    # 2. Extrusion baseline + relative 50% QEM reduction + job retry
    re = client.post(f"/api/props/{pid}/{prop_id}/generate-baseline", json={"method": "extrusion", "extrusion_depth": 0.3})
    assert re.status_code == 200
    assert re.json()["provenance"] == "procedural_extrusion"
    orig_tris = re.json()["triangles"]
    assert orig_tris > 100

    ro = client.post(
        f"/api/props/{pid}/{prop_id}/optimize",
        json={"reduction_pct": 50, "preset": "balanced"},
    )
    assert ro.status_code == 200
    assert ro.json()["achieved_triangles"] <= orig_tris
    assert "topology_warning" in ro.json()

    jobs = client.get(f"/api/jobs/{pid}").json()
    assert len(jobs) >= 3
    retry_res = client.post(f"/api/jobs/{pid}/{jobs[0]['id']}/retry")
    assert retry_res.status_code == 200
    assert retry_res.json()["retry_of_job_id"] == jobs[0]["id"]


def test_diffusion_safety_filtered_black_output_rejected_safely(isolated_storage):
    pid = _create_project_with_assets("SafetyFilterTest")

    # Export a job bundle first so we get a valid job_id
    exp_res = client.post(f"/api/genai/{pid}/export-bundle", json={"style_prompt": "stone", "denoising_strength": 0.4, "seed": 42})
    assert exp_res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp_res.content), "r") as zf:
        job_manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    job_id = job_manifest["job_id"]

    # Construct a result bundle with an all-zero black replacement PNG
    black_png = io.BytesIO()
    Image.new("RGBA", (32, 32), (0, 0, 0, 255)).save(black_png, format="PNG")
    black_bytes = black_png.getvalue()
    res_manifest = {
        "manifest_version": "1.0.0",
        "job_id": job_id,
        "project_id": pid,
        "status": "completed",
        "model_id": "runwayml/stable-diffusion-v1-5",
        "hardware": {"gpu_model": "SYNTHETIC_TEST"},
        "parameters": {"safety_filter_triggered": True},
        "telemetry": {"inference_time_seconds": 1.0},
        "output_assets": [
            {
                "filename": "ai_enhanced_tileset.png",
                "role": "ai_enhanced_tileset",
                "width": 32,
                "height": 32,
                "sha256": hashlib.sha256(black_bytes).hexdigest(),
            }
        ],
    }
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("result_manifest.json", json.dumps(res_manifest))
        zf.writestr("ai_enhanced_tileset.png", black_bytes)

    imp = client.post(
        f"/api/genai/{pid}/import-bundle",
        files={"file": ("result.zip", zbuf.getvalue(), "application/zip")},
    )
    assert imp.status_code == 422
    assert "safety checker" in imp.json()["detail"].lower()

    jobs = client.get(f"/api/jobs/{pid}").json()
    assert any(j["status"] == "safety_filtered" for j in jobs)


def test_tile_aware_scene_config_and_demo_import_and_synthesis(isolated_storage):
    pid = _create_project_with_assets("TileAwareTest")
    upd = client.put(
        f"/api/scene-config/{pid}",
        json={"base_color_source": "original_tileset", "normal_source": "sobel_pseudo_relief", "normal_derivation_mode": "tile_aware", "prop_variants": {}},
    )
    assert upd.status_code == 200
    assert upd.json()["normal_derivation_mode"] == "tile_aware"

    glb_res = client.get(f"/api/scene-config/{pid}/export-glb")
    assert glb_res.status_code == 200
    assert glb_res.content[:4] == b"glTF"

    # Idempotent demo project import
    d1 = client.post("/api/projects/demos/import")
    assert d1.status_code == 200
    assert len(d1.json()["demos"]) == 3
    d2 = client.post("/api/projects/demos/import")
    assert d2.status_code == 200
    assert all(x["status"] == "already_exists" for x in d2.json()["demos"])

    # Stage 08F synthesis endpoint
    syn = client.get("/api/evaluation/research/synthesis")
    assert syn.status_code == 200
    assert syn.json()["consolidated_record_count"] == 140
    assert client.get("/api/evaluation/research/export/csv").status_code == 200
