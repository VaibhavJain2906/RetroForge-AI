import io
import shutil
from pathlib import Path
from PIL import Image
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from app.database import get_db

client = TestClient(app)

def test_project_crud_and_update_lifecycle():
    """Verify project creation, retrieval, updating (PUT), and deletion."""
    # 1. Create Project
    res = client.post("/api/projects", json={
        "name": "Original Name",
        "description": "Initial description"
    })
    assert res.status_code == 201
    proj = res.json()
    proj_id = proj["id"]
    assert proj["name"] == "Original Name"

    # 2. Get Project
    res_get = client.get(f"/api/projects/{proj_id}")
    assert res_get.status_code == 200
    assert res_get.json()["id"] == proj_id

    # 3. Update Project (PUT)
    res_put = client.put(f"/api/projects/{proj_id}", json={
        "name": "Updated Renamed Project",
        "description": "Updated research environment description",
        "metadata": {"engine": "retroforge-v1", "difficulty": "hard"}
    })
    assert res_put.status_code == 200
    updated_data = res_put.json()
    assert updated_data["name"] == "Updated Renamed Project"
    assert updated_data["description"] == "Updated research environment description"
    assert updated_data["metadata"]["engine"] == "retroforge-v1"

    # 4. Verify SQLite Persistence across new connection
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (proj_id,)).fetchone()
    conn.close()
    assert row is not None
    assert row["name"] == "Updated Renamed Project"

    # 5. Delete Project
    res_del = client.delete(f"/api/projects/{proj_id}")
    assert res_del.status_code == 204

    # 6. Verify 404 on deleted project
    res_gone = client.get(f"/api/projects/{proj_id}")
    assert res_gone.status_code == 404


def test_project_cascade_cleanup_filesystem_and_db():
    """Verify that deleting a project cascades across database tables and purges storage directories."""
    res = client.post("/api/projects", json={"name": "Cascade Test Proj"})
    assert res.status_code == 201
    proj_id = res.json()["id"]

    # Create dummy upload and generated assets on disk
    upload_dir = settings.UPLOAD_DIR / proj_id / "tileset"
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / "test.txt").write_text("sample")

    generated_dir = settings.GENERATED_DIR / proj_id
    generated_dir.mkdir(parents=True, exist_ok=True)
    (generated_dir / "scene.glb").write_bytes(b"dummy glb")

    assert upload_dir.exists()
    assert generated_dir.exists()

    # Insert related child records in DB to verify cascade
    conn = get_db()
    conn.execute(
        "INSERT INTO generation_jobs (id, project_id, mode, status) VALUES (?, ?, 'baseline', 'completed')",
        (f"job_{proj_id}", proj_id)
    )
    conn.commit()
    conn.close()

    # Execute Project Deletion
    del_res = client.delete(f"/api/projects/{proj_id}")
    assert del_res.status_code == 204

    # Assert physical directories were cleanly purged
    assert not (settings.UPLOAD_DIR / proj_id).exists()
    assert not (settings.GENERATED_DIR / proj_id).exists()

    # Assert SQLite cascade deleted child generation job
    conn = get_db()
    job_row = conn.execute("SELECT * FROM generation_jobs WHERE project_id = ?", (proj_id,)).fetchone()
    conn.close()
    assert job_row is None
