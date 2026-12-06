import io
import json
import uuid
from pathlib import Path
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import Response, FileResponse
from PIL import Image

from app.config import settings
from app.database import get_db
from app.schemas.diffusion import (
    ExportJobBundleRequest,
    ImportBundleResponse,
    ProviderAvailability
)
from app.core.providers.colab_bundle_provider import ColabBundleProvider
from app.core.providers.local_gpu_provider import LocalGPUProvider
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.storage_paths import resolve_storage_path
from app.schemas.generation import BaselineParams
from app.schemas.maps import NormalizedMap, NormalizedLayer, NormalizedTileCell

router = APIRouter(prefix="/genai", tags=["genai"])

bundle_provider = ColabBundleProvider()
local_gpu_provider = LocalGPUProvider()


@router.get("/providers", response_model=List[ProviderAvailability])
def list_providers():
    """Returns available AI texture generation providers."""
    return [
        ProviderAvailability(**bundle_provider.availability()),
        ProviderAvailability(**local_gpu_provider.availability())
    ]


@router.post("/{project_id}/export-bundle")
def export_job_bundle(project_id: str, request: ExportJobBundleRequest):
    """
    Exports a self-contained .rfjob.zip bundle for execution on Google Colab or Kaggle GPU.
    """
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    ts_row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()
    if not ts_row:
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot export job bundle: project has no uploaded tileset asset.")
    ts_path = resolve_storage_path(ts_row["filepath"])
    if not ts_path.exists():
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot export job bundle: tileset file missing.")
    try:
        tileset_img = Image.open(ts_path)
        tileset_img.load()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to read tileset image: {str(e)}")

    tile_width = ts_row["tile_width"] if ("tile_width" in ts_row.keys() and ts_row["tile_width"]) else 16
    tile_height = ts_row["tile_height"] if ("tile_height" in ts_row.keys() and ts_row["tile_height"]) else 16
    margin = ts_row["margin"] if ("margin" in ts_row.keys() and ts_row["margin"]) else 0
    spacing = ts_row["spacing"] if ("spacing" in ts_row.keys() and ts_row["spacing"]) else 0

    job_id, zip_bytes = bundle_provider.prepare_job(
        project_id=project_id,
        params=request.model_dump(),
        tileset_img=tileset_img,
        tileset_filename=ts_row["filename"] or "tileset.png",
        tile_width=tile_width,
        tile_height=tile_height,
        margin=margin,
        spacing=spacing
    )

    # Register GenAI Job in database
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json)
        VALUES (?, ?, 'genai', 'exported_bundle', 0.5, 'awaiting_colab_worker', ?)
        """,
        (job_id, project_id, request.model_dump_json())
    )
    conn.commit()
    conn.close()

    filename = f"{job_id}.rfjob.zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.post("/{project_id}/import-bundle", response_model=ImportBundleResponse)
async def import_results_bundle(
    project_id: str,
    file: UploadFile = File(...)
):
    """
    Safely unpacks, validates, and imports a completed diffusion result bundle.
    Re-runs 3D scene assembly using the AI-enhanced texture and produces scene_ai_enhanced.glb.
    """
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    map_row = conn.execute("SELECT * FROM maps WHERE project_id = ?", (project_id,)).fetchone()
    ts_row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()

    bundle_bytes = await file.read()
    if not bundle_bytes:
        conn.close()
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        import_data = bundle_provider.import_results(
            project_id=project_id,
            bundle_bytes=bundle_bytes,
            target_tileset_meta=dict(ts_row) if ts_row else None
        )
    except ValueError as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Result Bundle Rejection: {str(e)}")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Internal import error: {str(e)}")

    res_manifest = import_data["result_manifest"]
    ai_tileset_img = import_data["ai_tileset_image"]

    # Stage 09 Task 3: Detect safety-filtered black replacement outputs without overwriting valid textures
    import numpy as np
    rgb_max = int(np.array(ai_tileset_img.convert("RGB"), dtype=np.uint8).max())
    flagged_in_manifest = bool(
        res_manifest.parameters.get("safety_filter_triggered")
        or res_manifest.parameters.get("nsfw_content_detected")
        or res_manifest.status == "safety_filtered"
    )
    if flagged_in_manifest or rgb_max == 0:
        err_msg = (
            "Diffusion output was flagged by the Stable Diffusion safety checker (black replacement image). "
            "Original project tileset and existing textures have been preserved."
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO generation_jobs (id, project_id, mode, status, progress, stage, result_json, error_message, completed_at)
            VALUES (?, ?, 'genai', 'safety_filtered', 1.0, 'safety_filtered', ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                res_manifest.job_id,
                project_id,
                json.dumps({"job_id": res_manifest.job_id, "output_usable": False, "rgb_max": rgb_max}),
                err_msg,
            ),
        )
        conn.commit()
        conn.close()
        raise HTTPException(status_code=422, detail=err_msg)

    # 1. Retrieve or synthesize normalized map
    if map_row and map_row["layers_json"]:
        normalized_map = NormalizedMap.model_validate_json(map_row["layers_json"])
    else:
        # Fallback 10x10 perimeter
        grid_size = 10
        cells = []
        for y in range(grid_size):
            for x in range(grid_size):
                is_wall = (x == 0 or x == grid_size - 1 or y == 0 or y == grid_size - 1)
                cells.append(NormalizedTileCell(
                    x=x, y=y, raw_gid=1 if is_wall else 0, clean_gid=1 if is_wall else 0,
                    local_tile_id=0, is_empty=not is_wall, is_collidable=is_wall
                ))
        normalized_map = NormalizedMap(
            map_width=grid_size, map_height=grid_size, tile_width=16, tile_height=16,
            format="procedural_default",
            layers=[NormalizedLayer(id=1, name="DefaultGround", elevation=0.0, width=grid_size, height=grid_size, tiles=cells)]
        )

    # 2. Assemble AI-Enhanced 3D Scene
    params = BaselineParams(
        extrusion_scale=1.2,
        generate_normals=True,
        relief_strength=1.5,
        greedy_meshing=True
    )

    tileset_meta = dict(ts_row) if ts_row else None

    glb_bytes, stats = ProceduralSceneBuilder.build_scene(
        normalized_map=normalized_map,
        params=params,
        tileset_image=ai_tileset_img,
        tileset_meta=tileset_meta
    )

    output_dir = settings.GENERATED_DIR / project_id
    output_dir.mkdir(parents=True, exist_ok=True)
    ai_glb_path = output_dir / "scene_ai_enhanced.glb"
    with open(ai_glb_path, "wb") as f:
        f.write(glb_bytes)

    # 3. Update Database Job Status
    job_id = res_manifest.job_id
    result_payload = {
        "job_id": job_id,
        "mode": "genai",
        "model_id": res_manifest.model_id,
        "ai_glb_url": f"/api/genai/{project_id}/ai-glb",
        "ai_texture_url": f"/api/genai/{project_id}/ai-texture",
        "stats": stats,
        "hardware": res_manifest.hardware,
        "parameters": res_manifest.parameters,
        "telemetry": res_manifest.telemetry
    }

    conn.execute(
        """
        INSERT OR REPLACE INTO generation_jobs (id, project_id, mode, status, progress, stage, result_json, completed_at)
        VALUES (?, ?, 'genai', 'completed', 1.0, 'finished', ?, CURRENT_TIMESTAMP)
        """,
        (job_id, project_id, json.dumps(result_payload))
    )
    conn.commit()
    conn.close()

    provenance_suffix = " (Reassociated from sample)" if import_data.get("reassociated") else ""
    provenance_str = (
        f"AI-Enhanced Texture ({res_manifest.model_id}) • "
        f"Generated on {res_manifest.hardware.get('gpu_model', 'Remote GPU')} in "
        f"{res_manifest.telemetry.get('inference_time_seconds', 0.0)}s{provenance_suffix} • "
        f"Geometry: {stats['triangle_count']} tris"
    )

    return ImportBundleResponse(
        success=True,
        job_id=job_id,
        project_id=project_id,
        model_id=res_manifest.model_id,
        inference_time_seconds=float(res_manifest.telemetry.get("inference_time_seconds", 0.0)),
        hardware=res_manifest.hardware,
        output_texture_url=f"/api/genai/{project_id}/ai-texture",
        ai_glb_url=f"/api/genai/{project_id}/ai-glb",
        polycount=stats["triangle_count"],
        provenance=provenance_str,
        source_project_id=import_data.get("source_project_id", res_manifest.project_id),
        target_project_id=project_id,
        reassociated=import_data.get("reassociated", False),
        source_job_id=res_manifest.job_id
    )


@router.get("/{project_id}/ai-glb")
def download_ai_glb(project_id: str):
    """Streams the AI-enhanced GLB scene."""
    glb_path = settings.GENERATED_DIR / project_id / "scene_ai_enhanced.glb"
    if not glb_path.exists():
        raise HTTPException(status_code=404, detail="AI-enhanced GLB asset not yet generated.")
    return FileResponse(
        str(glb_path),
        media_type="model/gltf-binary",
        filename="retroforge_scene_ai_enhanced.glb"
    )


@router.get("/{project_id}/ai-texture")
def download_ai_texture(project_id: str):
    """Streams the imported AI-enhanced tileset PNG."""
    img_path = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="AI-enhanced texture asset not yet imported.")
    return FileResponse(
        str(img_path),
        media_type="image/png",
        filename="ai_enhanced_tileset.png"
    )


@router.get("/{project_id}/comparison")
def get_scene_comparison(project_id: str):
    """
    Returns comparative data between procedural baseline and AI-enhanced scenes.
    """
    conn = get_db()
    base_job = conn.execute(
        "SELECT * FROM generation_jobs WHERE project_id = ? AND mode = 'baseline' AND status = 'completed' ORDER BY created_at DESC LIMIT 1",
        (project_id,)
    ).fetchone()
    ai_job = conn.execute(
        "SELECT * FROM generation_jobs WHERE project_id = ? AND mode = 'genai' AND status = 'completed' ORDER BY created_at DESC LIMIT 1",
        (project_id,)
    ).fetchone()
    conn.close()

    base_glb = settings.GENERATED_DIR / project_id / "scene.glb"
    ai_glb = settings.GENERATED_DIR / project_id / "scene_ai_enhanced.glb"
    ai_tex = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"

    base_res = json.loads(base_job["result_json"]) if base_job and base_job["result_json"] else {}
    ai_res = json.loads(ai_job["result_json"]) if ai_job and ai_job["result_json"] else {}

    return {
        "project_id": project_id,
        "has_baseline": base_glb.exists(),
        "has_ai_enhanced": ai_glb.exists(),
        "baseline": {
            "glb_url": f"/api/generation/{project_id}/glb" if base_glb.exists() else None,
            "triangle_count": base_res.get("stats", {}).get("triangle_count", 0),
            "generation_time_ms": base_res.get("stats", {}).get("generation_time_ms", 0.0),
            "provenance": "Deterministic Procedural CPU Baseline"
        },
        "ai_enhanced": {
            "glb_url": f"/api/genai/{project_id}/ai-glb" if ai_glb.exists() else None,
            "texture_url": f"/api/genai/{project_id}/ai-texture" if ai_tex.exists() else None,
            "triangle_count": ai_res.get("stats", {}).get("triangle_count", 0),
            "inference_time_seconds": ai_res.get("telemetry", {}).get("inference_time_seconds", 0.0),
            "model_id": ai_res.get("model_id"),
            "provenance": f"Stable Diffusion v1.5 ({ai_res.get('model_id')})" if ai_job else "Unavailable"
        }
    }
