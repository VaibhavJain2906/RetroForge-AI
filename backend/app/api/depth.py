import io
import json
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import Response, FileResponse
from PIL import Image

from app.config import settings
from app.database import get_db
from app.schemas.depth import (
    ExportDepthBundleRequest,
    ImportDepthBundleResponse,
    DepthProviderAvailability
)
from app.core.providers.colab_depth_provider import ColabDepthProvider, SecurityError
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.storage_paths import resolve_storage_path
from app.schemas.generation import BaselineParams
from app.schemas.maps import NormalizedMap

router = APIRouter(prefix="/depth", tags=["depth"])
depth_provider = ColabDepthProvider()

@router.get("/providers", response_model=List[DepthProviderAvailability])
def list_depth_providers():
    """Returns available relative-depth estimation providers."""
    return [
        DepthProviderAvailability(**depth_provider.availability()),
        DepthProviderAvailability(
            id="sobel_pseudo_relief",
            name="Procedural Sobel Gradient (CPU Baseline)",
            available=True,
            description="Deterministic luminance gradient filter. Computes 2D gradients, not learned depth.",
            provenance="sobel_pseudo_relief",
            gpu_model="CPU",
            vram_detected_gb=None,
            reason=None
        )
    ]

@router.post("/{project_id}/export-bundle")
def export_depth_bundle(project_id: str, request: ExportDepthBundleRequest):
    """
    Exports a self-contained .rfdjob.zip bundle for Depth Anything V2 Small inference.
    """
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    ts_row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()
    if not ts_row:
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot export depth job bundle: project has no uploaded tileset asset.")
    target_img_path = resolve_storage_path(ts_row["filepath"])
    if not target_img_path.exists():
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot export depth job bundle: tileset file missing.")
    asset_filename = ts_row["filename"] or "tileset.png"

    if request.input_source == "ai_enhanced_tileset":
        ai_tex_path = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
        if not ai_tex_path.exists():
            conn.close()
            raise HTTPException(
                status_code=400,
                detail="Cannot export depth bundle for AI texture: no AI-enhanced tileset found. Generate or import one first."
            )
        target_img_path = ai_tex_path
        asset_filename = "ai_enhanced_tileset.png"

    try:
        tileset_img = Image.open(target_img_path)
        tileset_img.load()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to read input texture image: {str(e)}")

    tile_width = ts_row["tile_width"] if ("tile_width" in ts_row.keys() and ts_row["tile_width"]) else 16
    tile_height = ts_row["tile_height"] if ("tile_height" in ts_row.keys() and ts_row["tile_height"]) else 16
    margin = ts_row["margin"] if ("margin" in ts_row.keys() and ts_row["margin"]) else 0
    spacing = ts_row["spacing"] if ("spacing" in ts_row.keys() and ts_row["spacing"]) else 0

    job_id, zip_bytes = depth_provider.prepare_job(
        project_id=project_id,
        params=request.model_dump(),
        tileset_img=tileset_img,
        tileset_filename=asset_filename,
        input_source=request.input_source,
        tile_width=tile_width,
        tile_height=tile_height,
        margin=margin,
        spacing=spacing
    )

    # Record job in database
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json)
        VALUES (?, ?, 'learned_depth', 'exported_bundle', 0.5, 'awaiting_colab_depth_worker', ?)
        """,
        (job_id, project_id, request.model_dump_json())
    )
    conn.commit()
    conn.close()

    filename = f"{job_id}.rfdjob.zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

@router.post("/{project_id}/import-bundle", response_model=ImportDepthBundleResponse)
async def import_depth_bundle(
    project_id: str,
    file: UploadFile = File(...)
):
    """
    Securely validates and unpacks a learned relative depth result bundle.
    Generates an updated GLB with learned-depth normal maps.
    """
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    content = await file.read()
    try:
        import_res = depth_provider.import_results(
            project_id=project_id,
            bundle_bytes=content
        )
    except SecurityError as se:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Depth Bundle Security Rejection: {str(se)}")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to process depth bundle: {str(e)}")

    # Assemble GLB with the learned normal map
    map_row = conn.execute("SELECT * FROM maps WHERE project_id = ?", (project_id,)).fetchone()
    ts_row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()

    if map_row and ts_row and Path(ts_row["filepath"]).exists():
        try:
            layers_data = map_row["layers_json"] if "layers_json" in map_row.keys() else map_row[2]
            norm_map = NormalizedMap.model_validate_json(layers_data)
            
            # Use AI enhanced texture if present, else original
            ai_tex_path = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
            tex_path = ai_tex_path if ai_tex_path.exists() else Path(ts_row["filepath"])
            tileset_img = Image.open(tex_path)

            normal_path = settings.STORAGE_DIR / "projects" / project_id / "learned_normal_map.png"
            learned_normal_img = Image.open(normal_path) if normal_path.exists() else None

            glb_bytes, stats = ProceduralSceneBuilder.build_scene(
                normalized_map=norm_map,
                params=BaselineParams(generate_normals=True, relief_strength=1.5),
                tileset_image=tileset_img,
                tileset_meta=dict(ts_row),
                custom_normal_image=learned_normal_img,
                normal_provenance="learned_relative_depth",
                normal_scale=1.5
            )

            # Persist learned-depth GLB
            out_dir = settings.GENERATED_DIR / project_id
            out_dir.mkdir(parents=True, exist_ok=True)
            learned_glb_path = out_dir / "scene_learned_depth.glb"
            learned_glb_path.write_bytes(glb_bytes)
        except Exception as e:
            # Non-fatal for bundle import, but logged
            print(f"[WARN] Failed to assemble scene_learned_depth.glb: {e}")

    # Register completed job
    conn.execute(
        """
        INSERT OR REPLACE INTO generation_jobs (id, project_id, mode, status, progress, stage, result_json)
        VALUES (?, ?, 'learned_depth', 'completed', 1.0, 'completed', ?)
        """,
        (import_res["job_id"], project_id, json.dumps(import_res))
    )
    conn.commit()
    conn.close()

    return ImportDepthBundleResponse(**import_res)

@router.get("/{project_id}/status")
def get_depth_status(project_id: str):
    """
    Returns the depth estimation status, previews, and metadata for a project.
    """
    project_storage = settings.STORAGE_DIR / "projects" / project_id
    preview_path = project_storage / "learned_depth_preview.png"
    depth16_path = project_storage / "learned_depth_16bit.png"
    normal_path = project_storage / "learned_normal_map.png"
    manifest_path = project_storage / "depth_result_manifest.json"
    learned_glb_path = settings.GENERATED_DIR / project_id / "scene_learned_depth.glb"

    manifest_data = None
    if manifest_path.exists():
        try:
            manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    return {
        "project_id": project_id,
        "has_learned_depth": normal_path.exists() and (preview_path.exists() or depth16_path.exists()),
        "has_depth_preview": preview_path.exists(),
        "has_depth_16bit": depth16_path.exists(),
        "has_learned_normal": normal_path.exists(),
        "has_learned_glb": learned_glb_path.exists(),
        "provenance": "learned_relative_depth" if normal_path.exists() else "none",
        "depth_preview_url": f"/api/depth/{project_id}/depth-preview" if preview_path.exists() else None,
        "depth_16bit_url": f"/api/depth/{project_id}/depth-16bit" if depth16_path.exists() else None,
        "normal_map_url": f"/api/depth/{project_id}/normal-map" if normal_path.exists() else None,
        "learned_glb_url": f"/api/depth/{project_id}/learned-glb" if learned_glb_path.exists() else None,
        "manifest": manifest_data
    }

@router.get("/{project_id}/depth-preview")
def get_depth_preview(project_id: str):
    path = settings.STORAGE_DIR / "projects" / project_id / "learned_depth_preview.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Learned depth preview not found")
    return FileResponse(path, media_type="image/png")

@router.get("/{project_id}/depth-16bit")
def get_depth_16bit(project_id: str):
    path = settings.STORAGE_DIR / "projects" / project_id / "learned_depth_16bit.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Lossless 16-bit depth map not found")
    return FileResponse(path, media_type="image/png")

@router.get("/{project_id}/normal-map")
def get_normal_map(project_id: str):
    path = settings.STORAGE_DIR / "projects" / project_id / "learned_normal_map.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Learned normal map not found")
    return FileResponse(path, media_type="image/png")

@router.get("/{project_id}/learned-glb")
def get_learned_glb(project_id: str):
    path = settings.GENERATED_DIR / project_id / "scene_learned_depth.glb"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Learned depth GLB scene not found")
    return FileResponse(path, media_type="model/gltf-binary", filename="scene_learned_depth.glb")
