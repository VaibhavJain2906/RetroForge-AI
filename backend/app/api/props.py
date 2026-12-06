import hashlib
import io
import json
import shutil
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image

from app.config import settings
from app.core.mesh_validator import GLBMeshValidator
from app.core.mesh_optimizer import derive_render_ready_glb, simplify_prop_glb
from app.core.collision import detect_scene_collisions
from app.core.storage_paths import resolve_storage_path, to_storage_relative
from app.core.prop_preprocessing import preprocess_prop_image
from app.core.providers.colab_prop_provider import ColabPropProvider, PropSecurityError
from app.core.scene_composer import compose_complete_scene_glb
from app.database import get_db
from app.schemas.props import (
    ExportPropBundleRequest,
    ImportPropBundleResponse,
    PropCategory,
    PropCropRequest,
    PropInstanceCreate,
    PropInstanceRecord,
    PropInstanceUpdate,
    PropMeshStats,
    PropPreprocessingConfig,
    PropProviderAvailability,
    PropRecord,
    PropRenameRequest,
)

router = APIRouter(prefix="/props", tags=["props"])
prop_provider = ColabPropProvider()

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_PROP_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


_VALID_CATEGORIES = {"Treasure chest", "Pillar", "Tree", "Torch", "Crate", "Barrel", "Other"}
_VALID_SOURCE_TYPES = {"uploaded_png", "tileset_crop", "diffusion_tileset_crop"}
_VALID_PROVENANCES = {"procedural_prop", "ai_reconstructed_prop", "synthetic_test_fixture", "pending_reconstruction"}


def _row_to_prop_record(row: Any) -> PropRecord:
    pid = row["project_id"]
    prop_id = row["id"]
    prep = PropPreprocessingConfig.model_validate(json.loads(row["preprocessing_json"] or "{}"))
    stats = PropMeshStats.model_validate(json.loads(row["geometry_stats_json"] or "{}"))
    mesh_exists = bool(row["mesh_path"]) and resolve_storage_path(row["mesh_path"]).exists()
    prev_exists = bool(row["preview_path"]) and resolve_storage_path(row["preview_path"]).exists()

    raw_cat = row["category"]
    cat = raw_cat if raw_cat in _VALID_CATEGORIES else "Other"
    raw_src = row["source_type"]
    src_type = raw_src if raw_src in _VALID_SOURCE_TYPES else "uploaded_png"
    raw_prov = row["provenance"]
    if raw_prov in _VALID_PROVENANCES:
        prov = raw_prov
    elif raw_prov in ("procedural_extrusion", "procedural_billboard"):
        prov = "procedural_prop"
    else:
        prov = "pending_reconstruction"

    return PropRecord(
        id=prop_id,
        project_id=pid,
        name=row["name"],
        category=cat,
        source_type=src_type,
        source_image_url=f"/api/props/{pid}/{prop_id}/source-image",
        source_image_sha256=row["source_image_sha256"],
        preprocessing=prep,
        model_id=row["model_id"] or "",
        job_id=row["job_id"] or "",
        mesh_url=f"/api/props/{pid}/{prop_id}/mesh" if mesh_exists else None,
        preview_url=f"/api/props/{pid}/{prop_id}/preview" if prev_exists else None,
        geometry_stats=stats,
        provenance=prov,
        availability_status=row["availability_status"],
        created_at=str(row["created_at"] or ""),
    )


def _row_to_instance_record(row: Any) -> PropInstanceRecord:
    return PropInstanceRecord(
        id=row["id"],
        project_id=row["project_id"],
        prop_id=row["prop_id"],
        label=row["label"] or "",
        pos_x=float(row["pos_x"]),
        pos_y=float(row["pos_y"]),
        pos_z=float(row["pos_z"]),
        rot_x=float(row["rot_x"]),
        rot_y=float(row["rot_y"]),
        rot_z=float(row["rot_z"]),
        scale_x=float(row["scale_x"]),
        scale_y=float(row["scale_y"]),
        scale_z=float(row["scale_z"]),
        grid_x=row["grid_x"],
        grid_y=row["grid_y"],
        ground_aligned=bool(row["ground_aligned"]),
        created_at=str(row["created_at"] or ""),
    )


@router.get("/providers", response_model=List[PropProviderAvailability])
def list_prop_providers():
    """Returns available single-image 3D prop reconstruction providers."""
    return [
        PropProviderAvailability(**prop_provider.availability()),
        PropProviderAvailability(
            id="local_triposr",
            name="Local TripoSR GPU Inference",
            available=False,
            description="Requires local NVIDIA CUDA GPU (>= 6 GB VRAM) and TripoSR weights.",
            provenance="ai_reconstructed_prop",
            model_id="stabilityai/TripoSR",
            license="MIT",
            gpu_model=None,
            reason="No local CUDA GPU or TripoSR checkpoint installed. Use Google Colab .rfpjob.zip workflow.",
        ),
    ]


@router.post("/{project_id}/upload", response_model=PropRecord)
async def upload_prop_image(
    project_id: str,
    file: UploadFile = File(...),
    name: str = Form("Unnamed Prop"),
    category: PropCategory = Form("Other"),
    preserve_transparency: bool = Form(True),
    center_object: bool = Form(True),
    padding_px: int = Form(8),
    preserve_aspect_ratio: bool = Form(True),
    upscale_factor: int = Form(4),
    remove_background: bool = Form(False),
):
    conn = get_db()
    proj = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    raw = await file.read()
    if not raw or len(raw) > MAX_PROP_UPLOAD_BYTES:
        conn.close()
        raise HTTPException(status_code=400, detail="Empty or oversized prop image (max 10 MB).")
    if not raw.startswith(PNG_MAGIC):
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid PNG signature: only PNG files are accepted.")

    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
        img = Image.open(io.BytesIO(raw))
        if img.width < 4 or img.height < 4 or img.width > 2048 or img.height > 2048:
            raise ValueError("Prop image dimensions must be between 4x4 and 2048x2048.")
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Corrupt or unsupported PNG image: {e}")

    cfg = PropPreprocessingConfig(
        preserve_transparency=preserve_transparency,
        center_object=center_object,
        padding_px=max(0, min(128, padding_px)),
        preserve_aspect_ratio=preserve_aspect_ratio,
        upscale_factor=max(1, min(16, upscale_factor)),
        remove_background=remove_background,
    )
    processed_img, updated_cfg = preprocess_prop_image(img, cfg)

    prop_id = f"prop_{uuid.uuid4().hex[:8]}"
    prop_dir = settings.STORAGE_DIR / "projects" / project_id / "props" / prop_id
    prop_dir.mkdir(parents=True, exist_ok=True)
    src_path = prop_dir / "source_preprocessed.png"

    buf = io.BytesIO()
    processed_img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    src_path.write_bytes(png_bytes)
    sha256_hex = hashlib.sha256(png_bytes).hexdigest()

    conn.execute(
        """
        INSERT INTO props (
            id, project_id, name, category, source_type, source_image_path,
            source_image_sha256, preprocessing_json, provenance, availability_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            prop_id,
            project_id,
            name.strip() or "Unnamed Prop",
            category,
            "uploaded_png",
            str(src_path),
            sha256_hex,
            updated_cfg.model_dump_json(),
            "pending_reconstruction",
            "pending",
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM props WHERE id = ?", (prop_id,)).fetchone()
    conn.close()
    return _row_to_prop_record(row)


@router.post("/{project_id}/crop-from-tileset", response_model=PropRecord)
def crop_prop_from_tileset(project_id: str, req: PropCropRequest):
    conn = get_db()
    proj = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    if req.source_kind == "ai_enhanced_tileset":
        src_file = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
        source_type = "diffusion_tileset_crop"
    else:
        ts_row = conn.execute("SELECT filepath FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()
        if not ts_row or not Path(ts_row["filepath"]).exists():
            conn.close()
            raise HTTPException(status_code=400, detail="Project has no uploaded tileset.")
        src_file = Path(ts_row["filepath"])
        source_type = "tileset_crop"

    if not src_file.exists():
        conn.close()
        raise HTTPException(status_code=400, detail=f"Source texture '{req.source_kind}' not found.")

    base_img = Image.open(src_file).convert("RGBA")
    if req.x + req.width > base_img.width or req.y + req.height > base_img.height:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Crop box ({req.x},{req.y},{req.width},{req.height}) exceeds image bounds ({base_img.width}x{base_img.height}).",
        )

    cropped = base_img.crop((req.x, req.y, req.x + req.width, req.y + req.height))
    cfg = PropPreprocessingConfig(
        preserve_transparency=req.preserve_transparency,
        center_object=req.center_object,
        padding_px=req.padding_px,
        preserve_aspect_ratio=req.preserve_aspect_ratio,
        upscale_factor=req.upscale_factor,
        remove_background=req.remove_background,
    )
    processed_img, updated_cfg = preprocess_prop_image(cropped, cfg)
    updated_cfg.operations_applied.insert(0, f"tileset_crop({req.source_kind}:{req.x},{req.y},{req.width}x{req.height})")

    prop_id = f"prop_{uuid.uuid4().hex[:8]}"
    prop_dir = settings.STORAGE_DIR / "projects" / project_id / "props" / prop_id
    prop_dir.mkdir(parents=True, exist_ok=True)
    src_path = prop_dir / "source_preprocessed.png"

    buf = io.BytesIO()
    processed_img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    src_path.write_bytes(png_bytes)
    sha256_hex = hashlib.sha256(png_bytes).hexdigest()

    conn.execute(
        """
        INSERT INTO props (
            id, project_id, name, category, source_type, source_image_path,
            source_image_sha256, preprocessing_json, provenance, availability_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            prop_id,
            project_id,
            req.name.strip() or "Cropped Prop",
            req.category,
            source_type,
            str(src_path),
            sha256_hex,
            updated_cfg.model_dump_json(),
            "pending_reconstruction",
            "pending",
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM props WHERE id = ?", (prop_id,)).fetchone()
    conn.close()
    return _row_to_prop_record(row)


@router.get("/{project_id}", response_model=List[PropRecord])
def list_project_props(project_id: str):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM props WHERE project_id = ? ORDER BY created_at DESC", (project_id,)
    ).fetchall()
    conn.close()
    return [_row_to_prop_record(r) for r in rows]


@router.get("/{project_id}/{prop_id}/source-image")
def get_prop_source_image(project_id: str, prop_id: str):
    conn = get_db()
    row = conn.execute(
        "SELECT source_image_path FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    conn.close()
    if not row or not row["source_image_path"]:
        raise HTTPException(status_code=404, detail="Prop source image not found")
    img_path = resolve_storage_path(row["source_image_path"])
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Prop source image not found")
    return FileResponse(img_path, media_type="image/png")


@router.get("/{project_id}/{prop_id}/mesh")
def get_prop_mesh(project_id: str, prop_id: str):
    conn = get_db()
    row = conn.execute(
        "SELECT mesh_path FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    conn.close()
    if not row or not row["mesh_path"]:
        raise HTTPException(status_code=404, detail="Reconstructed prop mesh not found")
    mesh_file = resolve_storage_path(row["mesh_path"])
    if not mesh_file.exists():
        raise HTTPException(status_code=404, detail="Reconstructed prop mesh not found")
    return FileResponse(
        mesh_file,
        media_type="model/gltf-binary",
        filename=f"{prop_id}.glb",
    )


@router.get("/{project_id}/{prop_id}/preview")
def get_prop_preview(project_id: str, prop_id: str):
    conn = get_db()
    row = conn.execute(
        "SELECT preview_path FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    conn.close()
    if not row or not row["preview_path"]:
        raise HTTPException(status_code=404, detail="Prop preview not found")
    prev_file = resolve_storage_path(row["preview_path"])
    if not prev_file.exists():
        raise HTTPException(status_code=404, detail="Prop preview not found")
    return FileResponse(prev_file, media_type="image/png")


@router.patch("/{project_id}/{prop_id}", response_model=PropRecord)
def rename_prop(project_id: str, prop_id: str, req: PropRenameRequest):
    conn = get_db()
    cur = conn.execute(
        "UPDATE props SET name = ? WHERE id = ? AND project_id = ?",
        (req.name.strip(), prop_id, project_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop not found")
    row = conn.execute("SELECT * FROM props WHERE id = ?", (prop_id,)).fetchone()
    conn.close()
    return _row_to_prop_record(row)


@router.delete("/{project_id}/{prop_id}")
def delete_prop(project_id: str, prop_id: str):
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop not found")
    conn.execute("DELETE FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id))
    conn.commit()
    conn.close()

    prop_dir = settings.STORAGE_DIR / "projects" / project_id / "props" / prop_id
    if prop_dir.exists():
        shutil.rmtree(prop_dir, ignore_errors=True)
    return {"deleted": True, "prop_id": prop_id}


@router.post("/{project_id}/{prop_id}/export-bundle")
def export_prop_bundle(project_id: str, prop_id: str, req: ExportPropBundleRequest):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    if not row or not Path(row["source_image_path"]).exists():
        conn.close()
        raise HTTPException(status_code=404, detail="Prop asset or source image not found")

    if not prop_provider.validate_request(req.model_dump()):
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid reconstruction parameters")

    img = Image.open(row["source_image_path"])
    img.load()
    prep_cfg = json.loads(row["preprocessing_json"] or "{}")
    if hasattr(req, "preprocessing_mode") and getattr(req, "preprocessing_mode"):
        prep_cfg["preprocessing_mode"] = getattr(req, "preprocessing_mode")
    elif "preprocessing_mode" not in prep_cfg:
        prep_cfg["preprocessing_mode"] = "B_nearest_4x"
    prep_cfg["input_dimensions"] = [img.width, img.height]
    prep_cfg["input_sha256"] = row["source_image_sha256"]
    prep_cfg.setdefault("foreground_ratio", 0.85)
    prep_cfg["model_id"] = req.model_id

    job_id, zip_bytes = prop_provider.prepare_job(
        project_id=project_id,
        prop_id=prop_id,
        params=req.model_dump(),
        prop_img=img,
        prop_filename=f"{prop_id}_input.png",
        source_type=row["source_type"],
        preprocessing_cfg=prep_cfg,
    )

    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (job_id, project_id, "prop_reconstruction", "exported_bundle", 0.5, "awaiting_colab_prop_worker", req.model_dump_json()),
    )
    conn.commit()
    conn.close()

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{job_id}.rfpjob.zip"',
            "X-Prop-Job-Id": job_id,
        },
    )


@router.post("/{project_id}/{prop_id}/import-bundle", response_model=ImportPropBundleResponse)
async def import_prop_bundle(
    project_id: str,
    prop_id: str,
    file: UploadFile = File(...),
    expected_job_id: Optional[str] = Form(None),
):
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop not found")

    bundle_bytes = await file.read()
    try:
        res = prop_provider.import_results(
            project_id=project_id,
            prop_id=prop_id,
            bundle_bytes=bundle_bytes,
            expected_job_id=expected_job_id,
        )
    except PropSecurityError as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to import prop bundle: {e}")

    stats: PropMeshStats = res["geometry_stats"]
    conn.execute(
        """
        UPDATE props SET
            model_id = ?,
            job_id = ?,
            mesh_path = ?,
            preview_path = ?,
            geometry_stats_json = ?,
            provenance = ?,
            availability_status = 'ready'
        WHERE id = ? AND project_id = ?
        """,
        (
            res["model_id"],
            res["job_id"],
            res["mesh_path"],
            res["preview_path"],
            stats.model_dump_json(),
            res["provenance"],
            prop_id,
            project_id,
        ),
    )

    conn.execute(
        """
        INSERT OR REPLACE INTO generation_jobs (id, project_id, mode, status, progress, stage, result_json)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            res["job_id"],
            project_id,
            "prop_reconstruction",
            "completed",
            1.0,
            "completed",
            json.dumps({
                "prop_id": prop_id,
                "model_id": res["model_id"],
                "provenance": res["provenance"],
                "geometry_stats": stats.model_dump(),
                "inference_time_seconds": res["inference_time_seconds"],
                "hardware": res["hardware"],
            }),
        ),
    )
    conn.commit()
    conn.close()

    return ImportPropBundleResponse(
        success=True,
        job_id=res["job_id"],
        project_id=project_id,
        prop_id=prop_id,
        model_id=res["model_id"],
        provenance=res["provenance"],
        mesh_url=f"/api/props/{project_id}/{prop_id}/mesh",
        preview_url=f"/api/props/{project_id}/{prop_id}/preview" if res["preview_path"] else None,
        geometry_stats=stats,
        inference_time_seconds=res["inference_time_seconds"],
        hardware=res["hardware"],
    )


# --- Scene Prop Instances & Complete Scene Export ---

@router.get("/{project_id}/collisions")
def check_project_collisions(project_id: str):
    """Detects AABB intersections between placed props and elevated terrain or other props."""
    conn = get_db()
    map_row = conn.execute(
        "SELECT layers_json FROM maps WHERE project_id = ? ORDER BY created_at DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    inst_rows = conn.execute("SELECT * FROM prop_instances WHERE project_id = ?", (project_id,)).fetchall()
    prop_rows = conn.execute("SELECT * FROM props WHERE project_id = ?", (project_id,)).fetchall()
    conn.close()

    props_by_id = {r["id"]: dict(r) for r in prop_rows}
    instances = [dict(r) for r in inst_rows]
    res = detect_scene_collisions(map_row["layers_json"] if map_row else "", instances, props_by_id)
    if res["has_collision"]:
        res["suggested_placement"] = get_suggested_placement(project_id)
    return res


@router.get("/{project_id}/{prop_id}/variants")
def list_prop_variants(project_id: str, prop_id: str):
    conn = get_db()
    prop = conn.execute("SELECT * FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)).fetchone()
    if not prop:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop not found")
    rows = conn.execute(
        "SELECT * FROM prop_variants WHERE prop_id = ? AND project_id = ? ORDER BY achieved_triangles DESC",
        (prop_id, project_id),
    ).fetchall()
    conn.close()

    orig_stats = json.loads(prop["geometry_stats_json"] or "{}")
    variants = [{
        "id": "original",
        "variant_name": "original",
        "target_triangles": orig_stats.get("triangle_count", 0),
        "achieved_triangles": orig_stats.get("triangle_count", 0),
        "achieved_vertices": orig_stats.get("vertex_count", 0),
        "file_size_bytes": orig_stats.get("file_size_bytes", 0),
        "runtime_ms": 0.0,
        "algorithm": "original_immutable",
        "has_vertex_colors": orig_stats.get("has_vertex_colors", False),
        "has_normals": False,
        "bbox_deviation": 0.0,
        "mesh_url": f"/api/props/{project_id}/{prop_id}/mesh",
    }]
    for r in rows:
        variants.append({
            "id": r["id"],
            "variant_name": r["variant_name"],
            "target_triangles": r["target_triangles"],
            "achieved_triangles": r["achieved_triangles"],
            "achieved_vertices": r["achieved_vertices"],
            "file_size_bytes": r["file_size_bytes"],
            "runtime_ms": r["runtime_ms"],
            "algorithm": r["algorithm"],
            "has_vertex_colors": bool(r["has_vertex_colors"]),
            "has_normals": bool(r["has_normals"]),
            "bbox_deviation": r["bbox_deviation"],
            "mesh_url": f"/api/props/{project_id}/{prop_id}/variants/{r['variant_name']}/mesh",
        })
    return variants


@router.post("/{project_id}/{prop_id}/generate-baseline")
def generate_prop_baseline(project_id: str, prop_id: str, payload: Dict[str, Any]):
    """
    Synchronously generates a deterministic procedural prop mesh (`billboard` or `extrusion`)
    on CPU without requiring Colab GPU inference. Clearly records procedural provenance.
    """
    from app.core.prop_baselines import build_billboard_prop_glb, build_extrusion_prop_glb

    method = str(payload.get("method", "extrusion")).lower()
    if method not in ("billboard", "extrusion"):
        raise HTTPException(status_code=400, detail="Unsupported baseline method. Use 'billboard' or 'extrusion'.")
    extrusion_depth = float(payload.get("extrusion_depth", 0.25))
    if not (0.02 <= extrusion_depth <= 2.0):
        raise HTTPException(status_code=400, detail="extrusion_depth must be between 0.02 and 2.0.")

    conn = get_db()
    row = conn.execute(
        "SELECT * FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)
    ).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop asset not found")

    src_path = resolve_storage_path(row["source_image_path"])
    if not src_path.exists():
        conn.close()
        raise HTTPException(status_code=404, detail="Prop source image missing on disk")

    with Image.open(src_path) as im:
        rgba = im.convert("RGBA")

    if method == "billboard":
        glb_bytes, bstats = build_billboard_prop_glb(rgba)
    else:
        glb_bytes, bstats = build_extrusion_prop_glb(rgba, extrusion_depth=extrusion_depth)

    mesh_stats = GLBMeshValidator.validate(glb_bytes)
    prop_dir = settings.STORAGE_DIR / "projects" / project_id / "props" / prop_id
    prop_dir.mkdir(parents=True, exist_ok=True)
    mesh_path = prop_dir / "prop.glb"
    mesh_path.write_bytes(glb_bytes)

    job_id = f"baseprop_{uuid.uuid4().hex[:8]}"
    provenance = bstats["provenance"]
    stats_payload = {
        "triangles": mesh_stats.triangle_count,
        "vertices": mesh_stats.vertex_count,
        "file_size_bytes": mesh_stats.file_size_bytes,
        "has_vertex_colors": mesh_stats.has_vertex_colors,
        "runtime_s": bstats["runtime_s"],
        "method": method,
        "provenance": provenance,
    }
    conn.execute(
        """
        UPDATE props
        SET model_id = ?, job_id = ?, mesh_path = ?, geometry_stats_json = ?,
            provenance = ?, availability_status = 'completed'
        WHERE id = ? AND project_id = ?
        """,
        (
            f"procedural_{method}",
            job_id,
            to_storage_relative(mesh_path),
            json.dumps(stats_payload),
            provenance,
            prop_id,
            project_id,
        ),
    )
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json, result_json, completed_at)
        VALUES (?, ?, ?, 'completed', 1.0, 'finished', ?, ?, CURRENT_TIMESTAMP)
        """,
        (
            job_id,
            project_id,
            f"prop_{method}",
            json.dumps({"prop_id": prop_id, "method": method, "extrusion_depth": extrusion_depth}),
            json.dumps(stats_payload),
        ),
    )
    conn.commit()
    conn.close()

    return {
        "success": True,
        "prop_id": prop_id,
        "job_id": job_id,
        "method": method,
        "provenance": provenance,
        "mesh_url": f"/api/props/{project_id}/{prop_id}/mesh",
        **stats_payload,
    }


@router.post("/{project_id}/{prop_id}/optimize")
def optimize_prop_mesh(project_id: str, prop_id: str, payload: Dict[str, Any]):
    """
    Generates a derived render-ready (with vertex normals) or QEM-simplified variant
    without modifying the immutable original prop.glb. Supports both fixed triangle budgets
    and relative reduction percentages (`reduction_pct`: 50, 75, 90, 95).
    """
    variant_name = str(payload.get("variant_name", "lod_5000"))
    reduction_pct = payload.get("reduction_pct")
    preset = payload.get("preset")  # optional: high_detail, balanced, lightweight

    conn = get_db()
    prop = conn.execute("SELECT * FROM props WHERE id = ? AND project_id = ?", (prop_id, project_id)).fetchone()
    if not prop or not prop["mesh_path"]:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop or reconstructed mesh not found")

    orig_path = resolve_storage_path(prop["mesh_path"])
    if not orig_path.exists():
        conn.close()
        raise HTTPException(status_code=404, detail="Original prop GLB file missing on disk")

    orig_bytes = orig_path.read_bytes()
    orig_stats = GLBMeshValidator.validate(orig_bytes)
    if reduction_pct is not None:
        pct = float(reduction_pct)
        if not (1.0 <= pct <= 99.0):
            conn.close()
            raise HTTPException(status_code=400, detail="reduction_pct must be between 1 and 99.")
        target_triangles = max(12, int(round(orig_stats.triangle_count * (1.0 - pct / 100.0))))
        if variant_name == "lod_5000":
            variant_name = f"pct_{int(round(pct))}"
    else:
        target_triangles = int(payload.get("target_triangles", 5000))

    if variant_name == "render_ready":
        out_bytes, meta = derive_render_ready_glb(orig_bytes)
    else:
        out_bytes, meta = simplify_prop_glb(orig_bytes, target_triangles)
        meta["topology_warning"] = (
            "QEM simplification may alter connected components or break watertightness on thin/concave features. "
            "Presets are empirical heuristics derived from Stage 08E (3 sample props), not universal guarantees."
        )
    if preset:
        meta["heuristic_preset"] = str(preset)
    if reduction_pct is not None:
        meta["requested_reduction_pct"] = float(reduction_pct)

    var_dir = settings.STORAGE_DIR / "projects" / project_id / "props" / prop_id / "variants"
    var_dir.mkdir(parents=True, exist_ok=True)
    var_path = var_dir / f"{variant_name}.glb"
    var_path.write_bytes(out_bytes)

    var_id = f"var_{uuid.uuid4().hex[:8]}"
    conn.execute("DELETE FROM prop_variants WHERE prop_id = ? AND project_id = ? AND variant_name = ?", (prop_id, project_id, variant_name))
    conn.execute(
        """
        INSERT INTO prop_variants (
            id, project_id, prop_id, variant_name, target_triangles, achieved_triangles,
            achieved_vertices, file_size_bytes, runtime_ms, algorithm,
            has_vertex_colors, has_normals, bbox_deviation, mesh_path
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            var_id, project_id, prop_id, variant_name, meta["target_triangles"],
            meta["achieved_triangles"], meta["achieved_vertices"], meta["file_size_bytes"],
            meta["runtime_ms"], meta["algorithm"],
            1 if meta["has_vertex_colors"] else 0, 1 if meta["has_normals"] else 0,
            meta["bbox_deviation"], to_storage_relative(var_path),
        ),
    )

    job_id = f"opt_{uuid.uuid4().hex[:8]}"
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json, result_json, completed_at)
        VALUES (?, ?, 'mesh_simplification', 'completed', 1.0, 'finished', ?, ?, CURRENT_TIMESTAMP)
        """,
        (job_id, project_id, json.dumps({"prop_id": prop_id, "variant_name": variant_name, "target_triangles": target_triangles}), json.dumps(meta)),
    )
    conn.commit()
    conn.close()

    return {
        "id": var_id,
        "variant_name": variant_name,
        "mesh_url": f"/api/props/{project_id}/{prop_id}/variants/{variant_name}/mesh",
        **meta,
    }


@router.get("/{project_id}/{prop_id}/variants/{variant_name}/mesh")
def get_prop_variant_mesh(project_id: str, prop_id: str, variant_name: str):
    conn = get_db()
    row = conn.execute(
        "SELECT mesh_path FROM prop_variants WHERE prop_id = ? AND project_id = ? AND variant_name = ?",
        (prop_id, project_id, variant_name),
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Prop variant not found")
    p = resolve_storage_path(row["mesh_path"])
    if not p.exists():
        raise HTTPException(status_code=404, detail="Prop variant file missing")
    return FileResponse(p, media_type="model/gltf-binary", filename=f"{prop_id}_{variant_name}.glb")


@router.get("/{project_id}/suggested-placement")
def get_suggested_placement(project_id: str):
    """
    Finds a valid walkable floor cell from the project's normalized map occupancy
    so default prop placement avoids walls and elevated obstacles.
    """
    conn = get_db()
    map_row = conn.execute(
        "SELECT layers_json FROM maps WHERE project_id = ? ORDER BY created_at DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    inst_rows = conn.execute(
        "SELECT grid_x, grid_y, pos_x, pos_z FROM prop_instances WHERE project_id = ?",
        (project_id,),
    ).fetchall()
    conn.close()

    if not map_row:
        return {"pos_x": 0.5, "pos_y": 0.0, "pos_z": 0.5, "grid_x": 0, "grid_y": 0, "walkable": True}

    nm = json.loads(map_row["layers_json"])
    w = int(nm.get("map_width", 1))
    h = int(nm.get("map_height", 1))
    blocked = set()
    for layer in nm.get("layers", []):
        if float(layer.get("elevation", 0.0)) > 0.0:
            for t in layer.get("tiles", []):
                if not t.get("is_empty", False):
                    blocked.add((int(t["x"]), int(t["y"])))

    occupied = {(int(r["pos_x"]), int(r["pos_z"])) for r in inst_rows}
    walkable = [(x, z) for z in range(h) for x in range(w) if (x, z) not in blocked]
    free_walkable = [(x, z) for (x, z) in walkable if (x, z) not in occupied]
    candidates = free_walkable or walkable
    if not candidates:
        return {"pos_x": 0.5, "pos_y": 0.0, "pos_z": 0.5, "grid_x": 0, "grid_y": 0, "walkable": False}

    # Prefer a walkable cell near the center of the map
    cx, cz = w / 2.0, h / 2.0
    best_x, best_z = min(candidates, key=lambda c: (c[0] + 0.5 - cx) ** 2 + (c[1] + 0.5 - cz) ** 2)
    return {
        "pos_x": round(best_x + 0.5, 2),
        "pos_y": 0.0,
        "pos_z": round(best_z + 0.5, 2),
        "grid_x": best_x,
        "grid_y": best_z,
        "walkable": True,
    }


@router.get("/{project_id}/instances", response_model=List[PropInstanceRecord])
def list_prop_instances(project_id: str):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM prop_instances WHERE project_id = ? ORDER BY created_at ASC", (project_id,)
    ).fetchall()
    conn.close()
    return [_row_to_instance_record(r) for r in rows]


@router.post("/{project_id}/instances", response_model=PropInstanceRecord)
def create_prop_instance(project_id: str, req: PropInstanceCreate):
    conn = get_db()
    prop_row = conn.execute(
        "SELECT id, name, availability_status FROM props WHERE id = ? AND project_id = ?",
        (req.prop_id, project_id),
    ).fetchone()
    if not prop_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop asset not found in project")
    if prop_row["availability_status"] != "ready":
        conn.close()
        raise HTTPException(status_code=400, detail="Prop has no validated 3D mesh yet.")

    inst_id = f"inst_{uuid.uuid4().hex[:8]}"
    conn.execute(
        """
        INSERT INTO prop_instances (
            id, project_id, prop_id, label, pos_x, pos_y, pos_z,
            rot_x, rot_y, rot_z, scale_x, scale_y, scale_z, grid_x, grid_y, ground_aligned
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            inst_id,
            project_id,
            req.prop_id,
            req.label or prop_row["name"],
            req.pos_x,
            req.pos_y,
            req.pos_z,
            req.rot_x,
            req.rot_y,
            req.rot_z,
            req.scale_x,
            req.scale_y,
            req.scale_z,
            req.grid_x,
            req.grid_y,
            1 if req.ground_aligned else 0,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM prop_instances WHERE id = ?", (inst_id,)).fetchone()
    conn.close()
    return _row_to_instance_record(row)


@router.patch("/{project_id}/instances/{instance_id}", response_model=PropInstanceRecord)
def update_prop_instance(project_id: str, instance_id: str, req: PropInstanceUpdate):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM prop_instances WHERE id = ? AND project_id = ?", (instance_id, project_id)
    ).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Prop instance not found")

    updates = req.model_dump(exclude_unset=True)
    if updates:
        cols = []
        vals = []
        for k, v in updates.items():
            cols.append(f"{k} = ?")
            vals.append((1 if v else 0) if k == "ground_aligned" else v)
        vals.extend([instance_id, project_id])
        conn.execute(
            f"UPDATE prop_instances SET {', '.join(cols)} WHERE id = ? AND project_id = ?",
            vals,
        )
        conn.commit()

    updated = conn.execute("SELECT * FROM prop_instances WHERE id = ?", (instance_id,)).fetchone()
    conn.close()
    return _row_to_instance_record(updated)


@router.delete("/{project_id}/instances/{instance_id}")
def delete_prop_instance(project_id: str, instance_id: str):
    conn = get_db()
    cur = conn.execute(
        "DELETE FROM prop_instances WHERE id = ? AND project_id = ?", (instance_id, project_id)
    )
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Prop instance not found")
    return {"deleted": True, "instance_id": instance_id}


@router.get("/{project_id}/complete-scene-glb")
def export_complete_scene_glb(
    project_id: str,
    terrain_mode: str = Query("baseline", pattern="^(baseline|ai_enhanced|learned_depth)$"),
):
    """
    Composes and exports a complete self-contained GLB 2.0 scene combining the
    project's terrain GLB (baseline, AI-enhanced, or learned-depth) with all
    placed prop instances and their user-defined transforms.
    """
    gen_dir = settings.GENERATED_DIR / project_id
    terrain_map = {
        "baseline": gen_dir / "scene.glb",
        "ai_enhanced": gen_dir / "scene_ai_enhanced.glb",
        "learned_depth": gen_dir / "scene_learned_depth.glb",
    }
    terrain_path = terrain_map[terrain_mode]
    if not terrain_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Terrain GLB for mode '{terrain_mode}' not found. Generate the terrain scene first.",
        )

    conn = get_db()
    inst_rows = conn.execute(
        "SELECT * FROM prop_instances WHERE project_id = ? ORDER BY created_at ASC", (project_id,)
    ).fetchall()

    prop_assets: Dict[str, Dict[str, Any]] = {}
    instances = [dict(r) for r in inst_rows]
    for inst in instances:
        pid = inst["prop_id"]
        if pid not in prop_assets:
            p_row = conn.execute(
                "SELECT * FROM props WHERE id = ? AND project_id = ?", (pid, project_id)
            ).fetchone()
            if p_row and p_row["mesh_path"] and Path(p_row["mesh_path"]).exists():
                prop_assets[pid] = {
                    "glb_bytes": Path(p_row["mesh_path"]).read_bytes(),
                    "stats": json.loads(p_row["geometry_stats_json"] or "{}"),
                    "provenance": p_row["provenance"],
                    "model_id": p_row["model_id"],
                }
    conn.close()

    composed_bytes = compose_complete_scene_glb(
        terrain_glb_bytes=terrain_path.read_bytes(),
        prop_assets=prop_assets,
        instances=instances,
        scene_provenance={
            "project_id": project_id,
            "terrain_mode": terrain_mode,
            "prop_instance_count": len(instances),
            "unique_prop_count": len(prop_assets),
        },
    )

    # Validate composed GLB before returning
    GLBMeshValidator.validate(composed_bytes)

    return Response(
        content=composed_bytes,
        media_type="model/gltf-binary",
        headers={
            "Content-Disposition": f'attachment; filename="{project_id}_complete_scene.glb"'
        },
    )
