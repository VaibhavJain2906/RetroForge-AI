from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_demo_import_and_props_and_terrain_glb():
    """
    Regression test for Stage 10C Task 1:
    - POST /api/projects/demos/import succeeds idempotently
    - GET /api/props/{demo_id} returns HTTP 200 (never HTTP 500)
    - Each demo has a genuine generated terrain scene.glb and completed job
    - Forest Village reports 24x24 dimensions
    """
    res = client.post("/api/projects/demos/import")
    assert res.status_code == 200, res.text

    for demo_id, expected_dim in [
        ("demo_stone_crypt", (16, 16)),
        ("demo_forest_village", (24, 24)),
        ("demo_retro_ruins", (16, 16)),
    ]:
        proj_res = client.get(f"/api/projects/{demo_id}")
        assert proj_res.status_code == 200, proj_res.text
        proj = proj_res.json()
        assert proj["metadata"]["map_width"] == expected_dim[0]
        assert proj["metadata"]["map_height"] == expected_dim[1]

        props_res = client.get(f"/api/props/{demo_id}")
        assert props_res.status_code == 200, props_res.text
        props = props_res.json()
        assert len(props) >= 1
        assert props[0]["mesh_url"] is not None

        glb_res = client.get(f"/api/generation/{demo_id}/glb")
        assert glb_res.status_code == 200, glb_res.text
        assert glb_res.content[:4] == b"glTF"

        jobs_res = client.get(f"/api/jobs/{demo_id}")
        assert jobs_res.status_code == 200
        assert any(j["status"] == "completed" for j in jobs_res.json())
