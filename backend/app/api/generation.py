import uuid
import time
from pathlib import Path
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from app.config import settings
from app.database import get_db
from app.core.gltf_exporter import BinaryGLTFBuilder
from app.schemas.generation import BaselineParams, GenAIParams, JobResponse

router = APIRouter(prefix="/generation", tags=["generation"])

def run_procedural_baseline_job(job_id: str, project_id: str, params: BaselineParams):
    conn = get_db()
    try:
        conn.execute("UPDATE generation_jobs SET status = 'processing', stage = 'generating_geometry', progress = 0.3 WHERE id = ?", (job_id,))
        conn.commit()

        # Build 3D mesh
        builder = BinaryGLTFBuilder()
        # Build ground plane grid and sample extruded walls
        grid_size = 10
        for x in range(grid_size):
            for z in range(grid_size):
                # Elevation logic: perimeter walls
                is_wall = (x == 0 or x == grid_size - 1 or z == 0 or z == grid_size - 1)
                height = 1.0 * params.extrusion_scale if is_wall else 0.1
                builder.add_cube(float(x), 0.0, float(z), 1.0, height, 1.0)

        glb_bytes = builder.build_glb()
        output_dir = settings.GENERATED_DIR / project_id
        output_dir.mkdir(parents=True, exist_ok=True)
        glb_path = output_dir / "scene.glb"
        with open(glb_path, "wb") as f:
            f.write(glb_bytes)

        conn.execute(
            """
            UPDATE generation_jobs 
            SET status = 'completed', progress = 1.0, stage = 'finished',
                result_json = '{\"glb_url\": \"/api/generation/' || ? || '/glb\"}',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (project_id, job_id)
        )
        conn.commit()
    except Exception as e:
        conn.execute("UPDATE generation_jobs SET status = 'failed', error_message = ? WHERE id = ?", (str(e), job_id))
        conn.commit()
    finally:
        conn.close()

@router.post("/{project_id}/baseline", response_model=JobResponse)
def trigger_baseline_generation(
    project_id: str,
    params: BaselineParams,
    background_tasks: BackgroundTasks
):
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    job_id = f"job_base_{uuid.uuid4().hex[:8]}"
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json)
        VALUES (?, ?, 'baseline', 'pending', 0.0, 'queued', ?)
        """,
        (job_id, project_id, params.model_dump_json())
    )
    conn.commit()
    conn.close()

    background_tasks.add_task(run_procedural_baseline_job, job_id, project_id, params)

    return JobResponse(
        id=job_id,
        project_id=project_id,
        mode="baseline",
        status="pending",
        progress=0.0,
        stage="queued",
        result={}
    )

@router.get("/{project_id}/jobs/{job_id}", response_model=JobResponse)
def get_job_status(project_id: str, job_id: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM generation_jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")

    glb_url = f"/api/generation/{project_id}/glb" if row["status"] == "completed" else None
    return JobResponse(
        id=row["id"],
        project_id=row["project_id"],
        mode=row["mode"],
        status=row["status"],
        progress=row["progress"],
        stage=row["stage"],
        error_message=row["error_message"] or None,
        glb_url=glb_url
    )

@router.get("/{project_id}/glb")
def download_scene_glb(project_id: str):
    glb_path = settings.GENERATED_DIR / project_id / "scene.glb"
    if not glb_path.exists():
        raise HTTPException(status_code=404, detail="GLB asset not yet generated")
    return FileResponse(str(glb_path), media_type="model/gltf-binary", filename="retroforge_scene.glb")
