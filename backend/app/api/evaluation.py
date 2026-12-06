import uuid
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from app.config import settings
from app.database import get_db
from app.schemas.evaluation import EvaluationResponse, MetricValues

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("/research/synthesis")
def get_stage08f_research_synthesis():
    """Serves the consolidated Stage 08F RQ1-RQ5 synthesis package from actual raw files."""
    repo_root = settings.BASE_DIR.parent
    syn_dir = repo_root / "research" / "synthesis"
    if not syn_dir.exists():
        raise HTTPException(status_code=404, detail="Stage 08F synthesis package not found.")

    master_rows = json.loads((syn_dir / "MASTER_RESULTS.json").read_text(encoding="utf-8"))
    s08a = json.loads((repo_root / "research" / "results" / "stage08a" / "procedural_geometry_benchmark_summary.json").read_text(encoding="utf-8"))["results"]
    s08b = json.loads((repo_root / "research" / "results" / "stage08b" / "stage08b_diffusion_metrics_summary.json").read_text(encoding="utf-8"))
    s08bp = json.loads((repo_root / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_metrics_summary.json").read_text(encoding="utf-8"))
    s08c = json.loads((repo_root / "research" / "results" / "stage08c" / "stage08c_depth_metrics_summary.json").read_text(encoding="utf-8"))
    s08cb = json.loads((repo_root / "research" / "results" / "stage08c" / "stage08c_boundary_and_norm_audit.json").read_text(encoding="utf-8"))
    s08d = json.loads((repo_root / "research" / "results" / "stage08d" / "stage08d_prop_metrics_raw.json").read_text(encoding="utf-8"))
    s08e = json.loads((repo_root / "research" / "results" / "stage08e" / "stage08e_configs_summary.json").read_text(encoding="utf-8"))
    s08ev = json.loads((repo_root / "research" / "results" / "stage08e" / "stage08e_visual_summary.json").read_text(encoding="utf-8"))
    s08es = json.loads((repo_root / "research" / "results" / "stage08e" / "stage08e_scene_exports.json").read_text(encoding="utf-8"))
    limitations_md = (syn_dir / "RESEARCH_LIMITATIONS.md").read_text(encoding="utf-8")

    return {
        "consolidated_record_count": len(master_rows),
        "sample_note": "140 consolidated records across Stages 08A-08E (not 140 independent samples).",
        "rq1_procedural": s08a,
        "rq2_diffusion_original": {"audit": s08b["audit"], "by_strength": s08b["overall_visual_by_strength"], "by_asset": s08b["asset_totals"]},
        "rq2_diffusion_pilot": {"audit": s08bp["audit"], "by_config_counts": s08bp["by_config_counts"]},
        "rq3_depth": {"grouped_summary": s08c["grouped_summary"], "boundary_summary": s08cb["boundary_summary"]},
        "rq4_reconstruction": s08d,
        "rq5_optimization": {"grouped_by_variant": s08e["grouped_by_variant"], "visual_by_variant": s08ev["grouped_by_variant"], "scene_exports": s08es},
        "limitations_markdown": limitations_md,
        "export_urls": {
            "csv": "/api/evaluation/research/export/csv",
            "json": "/api/evaluation/research/export/json",
        },
    }


@router.get("/research/export/{fmt}")
def export_stage08f_master_results(fmt: str):
    syn_dir = settings.BASE_DIR.parent / "research" / "synthesis"
    if fmt == "csv":
        p = syn_dir / "MASTER_RESULTS.csv"
        return Response(content=p.read_bytes(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="MASTER_RESULTS.csv"'})
    if fmt == "json":
        p = syn_dir / "MASTER_RESULTS.json"
        return Response(content=p.read_bytes(), media_type="application/json", headers={"Content-Disposition": 'attachment; filename="MASTER_RESULTS.json"'})
    raise HTTPException(status_code=400, detail="Unsupported format. Use 'csv' or 'json'.")

@router.get("/{project_id}", response_model=EvaluationResponse)
def get_evaluation_metrics(project_id: str):
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    # Check for actual recorded evaluation in database
    eval_row = conn.execute(
        "SELECT * FROM evaluations WHERE project_id = ? ORDER BY created_at DESC LIMIT 1", 
        (project_id,)
    ).fetchone()
    conn.close()

    if eval_row:
        raw_metrics = json.loads(eval_row["metrics_json"])
        metrics = MetricValues(**raw_metrics)
        return EvaluationResponse(
            id=eval_row["id"],
            project_id=project_id,
            job_id=eval_row["job_id"],
            evaluated=True,
            status="Evaluated",
            message="Empirical research metrics computed from generated 3D scene and 2D layout.",
            provenance="empirical_run",
            metrics=metrics,
            created_at=eval_row["created_at"]
        )

    # Return honest un-evaluated state if no real evaluation has been conducted
    return EvaluationResponse(
        id=None,
        project_id=project_id,
        job_id=None,
        evaluated=False,
        status="Not evaluated",
        message="No empirical evaluation run has been conducted for this project. Benchmarks execute in Phase 4.",
        provenance="none",
        metrics=None,
        created_at=None
    )
