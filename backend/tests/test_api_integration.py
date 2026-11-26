import io
from PIL import Image
import numpy as np
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_http_health_check():
    """Verify system health, service metadata, and hardware telemetry via HTTP."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "hardware" in data
    assert "device" in data["hardware"]
    assert "python_version" in data["hardware"]

def test_http_root_endpoint():
    """Verify welcome root endpoint documentation links."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "docs_url" in data
    assert "health_url" in data

def test_http_project_and_generation_lifecycle():
    """Test full HTTP workflow: create project, verify retrieval, trigger baseline, inspect job, and cleanup."""
    # 1. Create Project
    res_create = client.post("/api/projects", json={
        "name": "Integration Test Dungeon",
        "description": "Automated end-to-end integration test"
    })
    assert res_create.status_code == 201
    proj = res_create.json()
    proj_id = proj["id"]
    assert proj["name"] == "Integration Test Dungeon"
    assert proj["has_tileset"] is False

    # 2. Upload Tileset via Multipart Form
    # Generate 32x32 synthetic 4-tile test image
    img_data = np.zeros((32, 32, 4), dtype=np.uint8)
    img_data[0:16, 0:16] = [200, 50, 50, 255]
    img_data[0:16, 16:32] = [50, 200, 50, 255]
    img_data[16:32, 0:16] = [50, 50, 200, 255]
    img_data[16:32, 16:32] = [200, 200, 50, 255]
    img = Image.fromarray(img_data, mode="RGBA")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    res_upload = client.post(
        f"/api/tilesets/{proj_id}/upload",
        files={"file": ("test_tileset.png", buf, "image/png")},
        data={"tile_width": 16, "tile_height": 16}
    )
    assert res_upload.status_code == 200
    ts_data = res_upload.json()
    assert ts_data["total_tiles"] == 4
    assert len(ts_data["tiles"]) == 4

    # 3. Retrieve Individual Sliced Tile via HTTP
    res_tile = client.get(f"/api/tilesets/{proj_id}/tiles/0.png")
    assert res_tile.status_code == 200
    assert res_tile.headers["content-type"] == "image/png"

    # 4. Trigger Baseline Generation Job
    res_gen = client.post(f"/api/generation/{proj_id}/baseline", json={
        "extrusion_scale": 1.2,
        "generate_normals": True,
        "relief_strength": 1.0,
        "greedy_meshing": True
    })
    assert res_gen.status_code == 200
    job = res_gen.json()
    job_id = job["id"]
    assert job["mode"] == "baseline"

    # 5. Poll Job Status
    res_status = client.get(f"/api/generation/{proj_id}/jobs/{job_id}")
    assert res_status.status_code == 200
    status_data = res_status.json()
    assert status_data["id"] == job_id

    # 6. Fetch Evaluation Metrics (Assert honest un-evaluated state before Phase 4 benchmark)
    res_eval = client.get(f"/api/evaluation/{proj_id}")
    assert res_eval.status_code == 200
    eval_data = res_eval.json()
    assert eval_data["evaluated"] is False
    assert eval_data["metrics"] is None
    assert eval_data["status"] == "Not evaluated"

    # 7. Clean up Project
    res_del = client.delete(f"/api/projects/{proj_id}")
    assert res_del.status_code == 204

    # Verify project is gone
    res_verify = client.get(f"/api/projects/{proj_id}")
    assert res_verify.status_code == 404


def test_missing_evaluation_data_cannot_appear_as_successful_experiment():
    """Verify that a project without an empirical benchmark returns evaluated=False and metrics=None."""
    res_create = client.post("/api/projects", json={
        "name": "Audit Unevaluated Project",
        "description": "Scientific integrity test ensuring missing metrics are never fabricated."
    })
    assert res_create.status_code == 201
    proj_id = res_create.json()["id"]

    try:
        res_eval = client.get(f"/api/evaluation/{proj_id}")
        assert res_eval.status_code == 200
        data = res_eval.json()
        assert data["evaluated"] is False
        assert data["metrics"] is None
        assert data["status"] == "Not evaluated"
        assert "No empirical evaluation" in data["message"]
    finally:
        client.delete(f"/api/projects/{proj_id}")
