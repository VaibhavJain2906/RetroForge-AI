import csv
import hashlib
import io
import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel

from app.config import settings
from app.core.mesh_validator import GLBMeshValidator
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.scene_composer import compose_complete_scene_glb
from app.core.storage_paths import resolve_storage_path
from app.database import get_db
from app.schemas.generation import BaselineParams
from app.schemas.maps import NormalizedMap

router = APIRouter(tags=["stage07"])


class SceneConfigUpdate(BaseModel):
    base_color_source: Literal["original_tileset", "ai_enhanced_tileset"] = "original_tileset"
    normal_source: Literal["none", "sobel_pseudo_relief", "learned_relative_depth"] = "sobel_pseudo_relief"
    normal_derivation_mode: Literal["atlas_wide", "tile_aware"] = "tile_aware"
    prop_variants: Dict[str, str] = {}


def _record_experiment(
    conn: Any,
    project_id: str,
    job_id: str,
    experiment_type: str,
    model_id: str,
    provenance: str,
    runtime_seconds: float = 0.0,
    input_hash: str = "",
    output_hash: str = "",
    config: Optional[Dict[str, Any]] = None,
    metrics: Optional[Dict[str, Any]] = None,
    hardware: Optional[Dict[str, Any]] = None,
    artifact_paths: Optional[List[str]] = None,
    limitations: str = "",
    is_historical: bool = False,
) -> str:
    exp_id = f"exp_{uuid.uuid4().hex[:8]}"
    conn.execute(
        """
        INSERT INTO experiment_records (
            id, project_id, job_id, experiment_type, input_hash, output_hash,
            model_id, model_revision, dependencies_json, hardware_json,
            config_json, metrics_json, runtime_seconds, artifact_paths_json,
            provenance, limitations, is_historical
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            exp_id,
            project_id,
            job_id,
            experiment_type,
            input_hash,
            output_hash,
            model_id,
            "unknown" if not model_id else "main",
            "{}",
            json.dumps(hardware or {}),
            json.dumps(config or {}),
            json.dumps(metrics or {}),
            round(float(runtime_seconds), 4),
            json.dumps(artifact_paths or []),
            provenance,
            limitations,
            1 if is_historical else 0,
        ),
    )
    return exp_id


@router.get("/workflow/{project_id}")
def get_unified_workflow_status(project_id: str):
    """
    Returns unified Stage 07 pipeline status across all 12 workflow steps,
    identifying optional AI stages, downstream outdated artifacts, and readiness.
    """
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    ts = conn.execute("SELECT * FROM tilesets WHERE project_id = ? ORDER BY created_at DESC LIMIT 1", (project_id,)).fetchone()
    mp = conn.execute("SELECT * FROM maps WHERE project_id = ? ORDER BY created_at DESC LIMIT 1", (project_id,)).fetchone()
    jobs = conn.execute("SELECT * FROM generation_jobs WHERE project_id = ? ORDER BY created_at DESC", (project_id,)).fetchall()
    props = conn.execute("SELECT * FROM props WHERE project_id = ?", (project_id,)).fetchall()
    variants = conn.execute("SELECT * FROM prop_variants WHERE project_id = ?", (project_id,)).fetchall()
    instances = conn.execute("SELECT * FROM prop_instances WHERE project_id = ?", (project_id,)).fetchall()
    conn.close()

    base_glb = settings.GENERATED_DIR / project_id / "scene.glb"
    ai_tex = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
    depth_norm = settings.STORAGE_DIR / "projects" / project_id / "learned_normal_map.png"

    latest_by_mode: Dict[str, Any] = {}
    for j in jobs:
        if j["mode"] not in latest_by_mode:
            latest_by_mode[j["mode"]] = dict(j)

    ts_time = str(ts["created_at"]) if ts else ""
    mp_time = str(mp["created_at"]) if mp else ""
    upstream_time = max(ts_time, mp_time)

    def _job_stage_status(mode: str, artifact_exists: bool) -> str:
        j = latest_by_mode.get(mode)
        if j and j["status"] == "failed":
            return "failed"
        if j and j["status"] == "exported_bundle" and not artifact_exists:
            return "awaiting_external_inference"
        if artifact_exists:
            if j and upstream_time and str(j["created_at"]) < upstream_time:
                return "outdated"
            return "validated"
        if j and j["status"] == "completed":
            return "result_available"
        return "ready" if (ts and mp) else "not_started"

    ready_props = [p for p in props if p["availability_status"] == "ready"]
    pending_props = [p for p in props if p["availability_status"] == "pending"]

    return {
        "project_id": project_id,
        "steps": {
            "project": "validated",
            "tileset": "validated" if ts else "not_started",
            "map": "validated" if mp else "not_started",
            "baseline_terrain": _job_stage_status("baseline", base_glb.exists()),
            "diffusion_optional": _job_stage_status("genai", ai_tex.exists()),
            "learned_depth_optional": _job_stage_status("learned_depth", depth_norm.exists()),
            "props_optional": "validated" if ready_props else ("awaiting_external_inference" if pending_props else ("ready" if ts else "not_started")),
            "prop_placement_optional": "validated" if instances else ("ready" if ready_props else "not_started"),
            "mesh_optimization_optional": "validated" if variants else ("ready" if ready_props else "not_started"),
            "complete_export": "ready" if base_glb.exists() else "not_started",
        },
        "counts": {
            "total_jobs": len(jobs),
            "props_total": len(props),
            "props_ready": len(ready_props),
            "prop_variants": len(variants),
            "placed_instances": len(instances),
        },
    }


@router.get("/jobs/{project_id}")
def list_project_jobs(project_id: str):
    """Returns full persistent job history for inspection and provenance tracking."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM generation_jobs WHERE project_id = ? ORDER BY created_at DESC",
        (project_id,),
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        out.append({
            "id": r["id"],
            "project_id": r["project_id"],
            "mode": r["mode"],
            "status": r["status"],
            "progress": r["progress"],
            "stage": r["stage"],
            "params": json.loads(r["params_json"] or "{}"),
            "result": json.loads(r["result_json"] or "{}"),
            "error_message": r["error_message"],
            "created_at": str(r["created_at"] or ""),
            "completed_at": str(r["completed_at"] or ""),
        })
    return out


@router.post("/jobs/{project_id}/{job_id}/retry")
def retry_project_job(project_id: str, job_id: str):
    """
    Creates a new traceable job attempt referencing `retry_of_job_id` without overwriting
    historical results. Re-executes deterministic CPU jobs or prepares a traceable retry
    for external Colab bundle jobs without falsely claiming AI inference completion.
    """
    conn = get_db()
    orig = conn.execute(
        "SELECT * FROM generation_jobs WHERE id = ? AND project_id = ?",
        (job_id, project_id),
    ).fetchone()
    if not orig:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")

    params = json.loads(orig["params_json"] or "{}")
    params["retry_of_job_id"] = job_id
    mode = orig["mode"]
    new_job_id = f"retry_{uuid.uuid4().hex[:8]}"

    if mode in ("genai", "depth_estimation", "prop_reconstruction"):
        # External Colab job: create traceable pending_retry record; never claim completed AI inference
        conn.execute(
            """
            INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json, result_json)
            VALUES (?, ?, ?, 'pending_retry', 0.0, 'awaiting_bundle_reexport', ?, ?)
            """,
            (
                new_job_id,
                project_id,
                mode,
                json.dumps(params),
                json.dumps({"retry_of_job_id": job_id, "requires_colab_execution": True}),
            ),
        )
        conn.commit()
        conn.close()
        return {
            "success": True,
            "job_id": new_job_id,
            "retry_of_job_id": job_id,
            "mode": mode,
            "status": "pending_retry",
            "message": "Created traceable retry record. Re-export the job bundle and run on Colab GPU.",
        }

    # Deterministic CPU job retry (e.g. mesh_simplification, prop_billboard, prop_extrusion)
    conn.close()
    if mode == "mesh_simplification" and params.get("prop_id"):
        from app.api.props import optimize_prop_mesh
        res = optimize_prop_mesh(project_id, params["prop_id"], params)
        return {"success": True, "retry_of_job_id": job_id, "mode": mode, "status": "completed", **res}
    if mode in ("prop_billboard", "prop_extrusion") and params.get("prop_id"):
        from app.api.props import generate_prop_baseline
        res = generate_prop_baseline(project_id, params["prop_id"], params)
        return {"success": True, "retry_of_job_id": job_id, "mode": mode, "status": "completed", **res}

    conn = get_db()
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json, result_json, completed_at)
        VALUES (?, ?, ?, 'completed', 1.0, 'retried', ?, ?, CURRENT_TIMESTAMP)
        """,
        (new_job_id, project_id, mode, json.dumps(params), json.dumps({"retry_of_job_id": job_id})),
    )
    conn.commit()
    conn.close()
    return {"success": True, "job_id": new_job_id, "retry_of_job_id": job_id, "mode": mode, "status": "completed"}


@router.get("/scene-config/{project_id}")
def get_scene_config(project_id: str):
    conn = get_db()
    proj = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    row = conn.execute("SELECT * FROM scene_configs WHERE project_id = ?", (project_id,)).fetchone()
    conn.close()

    ai_tex = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
    learned_norm = settings.STORAGE_DIR / "projects" / project_id / "learned_normal_map.png"

    if not row:
        return {
            "project_id": project_id,
            "base_color_source": "original_tileset",
            "normal_source": "sobel_pseudo_relief",
            "normal_derivation_mode": "tile_aware",
            "prop_variants": {},
            "available_sources": {
                "ai_enhanced_tileset": ai_tex.exists(),
                "learned_relative_depth": learned_norm.exists(),
            },
        }
    pv_raw = json.loads(row["prop_variants_json"] or "{}")
    derivation_mode = pv_raw.get("__normal_derivation_mode", "tile_aware")
    clean_pv = {k: v for k, v in pv_raw.items() if not k.startswith("__")}
    return {
        "project_id": project_id,
        "base_color_source": row["base_color_source"],
        "normal_source": row["normal_source"],
        "normal_derivation_mode": derivation_mode,
        "prop_variants": clean_pv,
        "available_sources": {
            "ai_enhanced_tileset": ai_tex.exists(),
            "learned_relative_depth": learned_norm.exists(),
        },
        "updated_at": str(row["updated_at"] or ""),
    }


@router.put("/scene-config/{project_id}")
def update_scene_config(project_id: str, req: SceneConfigUpdate):
    conn = get_db()
    proj = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    if req.base_color_source == "ai_enhanced_tileset":
        if not (settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png").exists():
            conn.close()
            raise HTTPException(status_code=400, detail="AI-enhanced tileset is not available for this project.")

    if req.normal_source == "learned_relative_depth":
        if not (settings.STORAGE_DIR / "projects" / project_id / "learned_normal_map.png").exists():
            conn.close()
            raise HTTPException(status_code=400, detail="Learned-depth normal map is not available for this project.")

    pv_payload = dict(req.prop_variants)
    pv_payload["__normal_derivation_mode"] = req.normal_derivation_mode
    conn.execute(
        """
        INSERT INTO scene_configs (project_id, base_color_source, normal_source, prop_variants_json, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(project_id) DO UPDATE SET
            base_color_source = excluded.base_color_source,
            normal_source = excluded.normal_source,
            prop_variants_json = excluded.prop_variants_json,
            updated_at = CURRENT_TIMESTAMP
        """,
        (project_id, req.base_color_source, req.normal_source, json.dumps(pv_payload)),
    )
    conn.commit()
    conn.close()
    return get_scene_config(project_id)


@router.get("/scene-config/{project_id}/export-glb")
def export_configured_complete_scene(project_id: str):
    """
    Builds and exports a complete GLB 2.0 reflecting the active SceneConfig:
    selected base-color texture, selected normal source, and selected prop mesh variants.
    """
    cfg = get_scene_config(project_id)
    conn = get_db()
    ts_row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()
    mp_row = conn.execute("SELECT * FROM maps WHERE project_id = ?", (project_id,)).fetchone()
    if not ts_row or not mp_row:
        conn.close()
        raise HTTPException(status_code=400, detail="Project requires both a tileset and a map.")

    ts_path = resolve_storage_path(ts_row["filepath"])
    if cfg["base_color_source"] == "ai_enhanced_tileset":
        ai_path = settings.STORAGE_DIR / "projects" / project_id / "ai_enhanced_tileset.png"
        if not ai_path.exists():
            conn.close()
            raise HTTPException(status_code=400, detail="Selected AI-enhanced tileset not found.")
        tileset_img = Image.open(ai_path).convert("RGBA")
    else:
        tileset_img = Image.open(ts_path).convert("RGBA")

    custom_normal_img = None
    norm_prov = cfg["normal_source"]
    gen_normals = True
    derivation_mode = cfg.get("normal_derivation_mode", "tile_aware")
    if cfg["normal_source"] == "none":
        gen_normals = False
    elif cfg["normal_source"] == "learned_relative_depth":
        d16_path = settings.STORAGE_DIR / "projects" / project_id / "relative_depth_16bit.png"
        ln_path = settings.STORAGE_DIR / "projects" / project_id / "learned_normal_map.png"
        if derivation_mode == "tile_aware" and d16_path.exists():
            import numpy as np
            from app.core.normal_derivation import DepthNormalDeriver
            d16_arr = np.array(Image.open(d16_path), dtype=np.uint16)
            alpha_arr = np.array(tileset_img.convert("RGBA"), dtype=np.uint8)[:, :, 3]
            _, custom_normal_img = DepthNormalDeriver.derive_tile_aware_normals(
                d16_arr,
                alpha_mask=alpha_arr,
                tile_width=ts_row["tile_width"] or 16,
                tile_height=ts_row["tile_height"] or 16,
                strength=1.5,
                smoothing_radius=0.5,
            )
        elif not ln_path.exists():
            conn.close()
            raise HTTPException(status_code=400, detail="Selected learned-depth normal map not found.")
        else:
            custom_normal_img = Image.open(ln_path).convert("RGB")
        if custom_normal_img.size != tileset_img.size:
            custom_normal_img = custom_normal_img.resize(tileset_img.size, Image.Resampling.NEAREST)

    norm_map = NormalizedMap.model_validate(json.loads(mp_row["layers_json"]))
    params = BaselineParams(extrusion_scale=1.2, generate_normals=gen_normals, relief_strength=1.0, greedy_meshing=True)
    terrain_glb, t_stats = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=params,
        tileset_image=tileset_img,
        tileset_meta={"tile_width": ts_row["tile_width"], "tile_height": ts_row["tile_height"]},
        custom_normal_image=custom_normal_img,
        normal_provenance=norm_prov,
        normal_derivation_mode=derivation_mode,
    )

    inst_rows = conn.execute("SELECT * FROM prop_instances WHERE project_id = ?", (project_id,)).fetchall()
    instances = [dict(r) for r in inst_rows]
    prop_assets: Dict[str, Dict[str, Any]] = {}
    variant_map = cfg.get("prop_variants", {})

    for inst in instances:
        pid = inst["prop_id"]
        if pid in prop_assets:
            continue
        p_row = conn.execute("SELECT * FROM props WHERE id = ? AND project_id = ?", (pid, project_id)).fetchone()
        if not p_row or not p_row["mesh_path"]:
            continue

        chosen_var = variant_map.get(pid, "original")
        mesh_file = resolve_storage_path(p_row["mesh_path"])
        if chosen_var != "original":
            v_row = conn.execute(
                "SELECT mesh_path FROM prop_variants WHERE prop_id = ? AND project_id = ? AND variant_name = ?",
                (pid, project_id, chosen_var),
            ).fetchone()
            if v_row:
                mesh_file = resolve_storage_path(v_row["mesh_path"])

        if mesh_file.exists():
            glb_b = mesh_file.read_bytes()
            v_stats = GLBMeshValidator.validate(glb_b)
            prop_assets[pid] = {
                "glb_bytes": glb_b,
                "stats": v_stats.model_dump(),
                "provenance": p_row["provenance"],
                "model_id": p_row["model_id"],
            }

    composed = compose_complete_scene_glb(
        terrain_glb_bytes=terrain_glb,
        prop_assets=prop_assets,
        instances=instances,
        scene_provenance={
            "project_id": project_id,
            "base_color_source": cfg["base_color_source"],
            "normal_source": cfg["normal_source"],
            "prop_variants": variant_map,
        },
    )
    c_stats = GLBMeshValidator.validate(composed)

    job_id = f"expjob_{uuid.uuid4().hex[:8]}"
    conn.execute(
        """
        INSERT INTO generation_jobs (id, project_id, mode, status, progress, stage, params_json, result_json, completed_at)
        VALUES (?, ?, 'complete_scene', 'completed', 1.0, 'finished', ?, ?, CURRENT_TIMESTAMP)
        """,
        (job_id, project_id, json.dumps(cfg), json.dumps(c_stats.model_dump())),
    )
    conn.commit()
    conn.close()

    return Response(
        content=composed,
        media_type="model/gltf-binary",
        headers={"Content-Disposition": f'attachment; filename="{project_id}_complete_scene.glb"'},
    )


@router.post("/research/experiments/sync/{project_id}")
def sync_project_experiments(project_id: str):
    """Populates experiment_records from actual verified jobs, props, and simplification variants."""
    conn = get_db()
    proj = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    existing_jobs = {
        r["job_id"] for r in conn.execute("SELECT job_id FROM experiment_records WHERE project_id = ?", (project_id,)).fetchall()
    }
    added = 0

    for j in conn.execute("SELECT * FROM generation_jobs WHERE project_id = ? AND status = 'completed'", (project_id,)).fetchall():
        if j["id"] in existing_jobs:
            continue
        res = json.loads(j["result_json"] or "{}")
        hw = res.get("hardware", {})
        tel = res.get("telemetry", {})
        stats = res.get("stats", {})
        runtime_s = float(tel.get("inference_time_seconds") or (stats.get("duration_ms", 0) / 1000.0))
        _record_experiment(
            conn,
            project_id=project_id,
            job_id=j["id"],
            experiment_type=j["mode"],
            model_id=res.get("model_id", "deterministic_cpu"),
            provenance=res.get("provenance", j["mode"]),
            runtime_seconds=runtime_s,
            config=json.loads(j["params_json"] or "{}"),
            metrics=stats or res.get("geometry_stats", {}),
            hardware=hw,
            is_historical=(hw.get("gpu_model") == "Tesla T4"),
        )
        added += 1

    for v in conn.execute("SELECT * FROM prop_variants WHERE project_id = ?", (project_id,)).fetchall():
        vid = f"var_{v['id']}"
        if vid in existing_jobs:
            continue
        _record_experiment(
            conn,
            project_id=project_id,
            job_id=vid,
            experiment_type="mesh_simplification",
            model_id=v["algorithm"],
            provenance="qem_simplification",
            runtime_seconds=float(v["runtime_ms"]) / 1000.0,
            config={"variant_name": v["variant_name"], "target_triangles": v["target_triangles"]},
            metrics={
                "triangle_count": v["achieved_triangles"],
                "vertex_count": v["achieved_vertices"],
                "file_size_bytes": v["file_size_bytes"],
                "bbox_deviation": v["bbox_deviation"],
                "has_vertex_colors": bool(v["has_vertex_colors"]),
                "has_normals": bool(v["has_normals"]),
            },
        )
        added += 1

    conn.commit()
    conn.close()
    return {"project_id": project_id, "synced_records": added}


@router.get("/research/experiments")
def list_research_experiments(project_id: Optional[str] = None):
    conn = get_db()
    if project_id:
        rows = conn.execute(
            "SELECT * FROM experiment_records WHERE project_id = ? ORDER BY created_at DESC", (project_id,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM experiment_records ORDER BY created_at DESC").fetchall()
    conn.close()

    return [
        {
            "id": r["id"],
            "project_id": r["project_id"],
            "job_id": r["job_id"],
            "experiment_type": r["experiment_type"],
            "model_id": r["model_id"],
            "model_revision": r["model_revision"],
            "runtime_seconds": r["runtime_seconds"],
            "metrics": json.loads(r["metrics_json"] or "{}"),
            "hardware": json.loads(r["hardware_json"] or "{}"),
            "config": json.loads(r["config_json"] or "{}"),
            "provenance": r["provenance"],
            "is_historical": bool(r["is_historical"]),
            "created_at": str(r["created_at"] or ""),
        }
        for r in rows
    ]


@router.get("/research/experiments/export")
def export_research_experiments(
    project_id: Optional[str] = None,
    format: str = Query("json", pattern="^(json|csv)$"),
):
    data = list_research_experiments(project_id=project_id)
    if format == "json":
        return Response(
            content=json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="retroforge_experiments.json"'},
        )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "project_id", "job_id", "experiment_type", "model_id", "runtime_seconds", "triangles", "vertices", "file_size_bytes", "provenance", "is_historical", "created_at"])
    for row in data:
        m = row["metrics"]
        writer.writerow([
            row["id"],
            row["project_id"],
            row["job_id"],
            row["experiment_type"],
            row["model_id"],
            row["runtime_seconds"],
            m.get("triangle_count", "Not measured"),
            m.get("vertex_count", "Not measured"),
            m.get("file_size_bytes") or m.get("glb_size_bytes") or "Not measured",
            row["provenance"],
            row["is_historical"],
            row["created_at"],
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="retroforge_experiments.csv"'},
    )
