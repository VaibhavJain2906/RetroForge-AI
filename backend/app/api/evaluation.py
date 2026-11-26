import uuid
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from app.database import get_db
from app.schemas.evaluation import EvaluationResponse, MetricValues

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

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
