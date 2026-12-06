import uuid
import json
import time
from pathlib import Path
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from PIL import Image

from app.config import settings
from app.database import get_db
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.storage_paths import resolve_storage_path
from app.schemas.maps import NormalizedMap, NormalizedLayer, NormalizedTileCell
from app.schemas.generation import BaselineParams, GenAIParams, JobResponse

router = APIRouter(prefix="/generation", tags=["generation"])

def run_procedural_baseline_job(job_id: str, project_id: str, params: BaselineParams):
    conn = get_db()
    try:
        conn.execute(
            "UPDATE generation_jobs SET status = 'processing', stage = 'generating_geometry', progress = 0.3 WHERE id = ?",
            (job_id,)
        )
        conn.commit()

        # Check if project has an uploaded map and tileset
        map_row = conn.execute("SELECT * FROM maps WHERE project_id = ?", (project_id,)).fetchone()
        ts_row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()

        tileset_img: Optional[Image.Image] = None
        tileset_meta: Optional[Dict[str, Any]] = None

        if ts_row and ts_row["filepath"]:
            ts_path = resolve_storage_path(ts_row["filepath"])
            if ts_path.exists():
                try:
                    tileset_img = Image.open(ts_path)
                    tileset_meta = dict(ts_row)
                except Exception:
                    tileset_img = None

        if map_row and map_row["layers_json"]:
            normalized_map = NormalizedMap.model_validate_json(map_row["layers_json"])
        else:
            # Fallback 10x10 perimeter room with center pillar
            grid_size = 10
            cells = []
            for y in range(grid_size):
                for x in range(grid_size):
                    is_wall = (x == 0 or x == grid_size - 1 or y == 0 or y == grid_size - 1)
                    is_pillar = (x % 3 == 0 and y % 3 == 0 and not is_wall)
                    is_empty = not (is_wall or is_pillar or (x >= 2 and x <= 7 and y >= 2 and y <= 7))
                    cells.append(NormalizedTileCell(
                        x=x,
                        y=y,
                        raw_gid=1 if not is_empty else 0,
                        clean_gid=1 if not is_empty else 0,
                        local_tile_id=0,
                        is_empty=is_empty,
                        is_collidable=is_wall or is_pillar
                    ))

            normalized_map = NormalizedMap(
                map_width=grid_size,
                map_height=grid_size,
                tile_width=16,
                tile_height=16,
                format="procedural_default",
                layers=[
                    NormalizedLayer(
                        id=1,
                        name="DefaultGround",
                        elevation=0.0,
                        width=grid_size,
                        height=grid_size,
                        tiles=cells
                    )
                ]
            )

        conn.execute(
            "UPDATE generation_jobs SET stage = 'building_textured_glb', progress = 0.7 WHERE id = ?",
            (job_id,)
        )
        conn.commit()

        # Build textured GLB with ProceduralSceneBuilder
        glb_bytes, stats = ProceduralSceneBuilder.build_scene(
            normalized_map=normalized_map,
            params=params,
            tileset_image=tileset_img,
            tileset_meta=tileset_meta
        )

        output_dir = settings.GENERATED_DIR / project_id
        output_dir.mkdir(parents=True, exist_ok=True)
        glb_path = output_dir / "scene.glb"
        with open(glb_path, "wb") as f:
            f.write(glb_bytes)

        result_payload = {
            "glb_url": f"/api/generation/{project_id}/glb",
            "stats": stats
        }

        conn.execute(
            """
            UPDATE generation_jobs 
            SET status = 'completed', progress = 1.0, stage = 'finished',
                result_json = ?, completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (json.dumps(result_payload), job_id)
        )
        conn.commit()
    except Exception as e:
        conn.execute(
            "UPDATE generation_jobs SET status = 'failed', error_message = ? WHERE id = ?",
            (str(e), job_id)
        )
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

    result_dict = json.loads(row["result_json"]) if row["result_json"] else {}
    stats_dict = result_dict.get("stats")
    glb_url = f"/api/generation/{project_id}/glb" if row["status"] == "completed" else None

    return JobResponse(
        id=row["id"],
        project_id=row["project_id"],
        mode=row["mode"],
        status=row["status"],
        progress=row["progress"],
        stage=row["stage"],
        error_message=row["error_message"] or None,
        glb_url=glb_url,
        stats=stats_dict,
        result=result_dict
    )

@router.get("/{project_id}/glb")
def download_scene_glb(project_id: str):
    glb_path = settings.GENERATED_DIR / project_id / "scene.glb"
    if not glb_path.exists():
        raise HTTPException(status_code=404, detail="GLB asset not yet generated")
    return FileResponse(
        str(glb_path),
        media_type="model/gltf-binary",
        filename="retroforge_scene.glb"
    )
