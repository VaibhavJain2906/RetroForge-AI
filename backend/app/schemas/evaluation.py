from pydantic import BaseModel
from typing import Dict, Any, Optional

class MetricValues(BaseModel):
    layout_iou: float
    ssim_texture_fidelity: float
    ciede2000_palette_distance: float
    polycount: int
    generation_time_seconds: float

class EvaluationResponse(BaseModel):
    id: Optional[str] = None
    project_id: str
    job_id: Optional[str] = None
    evaluated: bool = False
    status: str = "Not evaluated"
    message: str = "No empirical evaluation has been performed for this project. Benchmarks run in Phase 4."
    provenance: str = "none" # "none" | "empirical_run" | "demonstration"
    metrics: Optional[MetricValues] = None
    created_at: Optional[str] = None
