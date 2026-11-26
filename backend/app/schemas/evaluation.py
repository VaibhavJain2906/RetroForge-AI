from pydantic import BaseModel
from typing import Dict, Any, Optional

class MetricValues(BaseModel):
    layout_iou: float
    ssim_texture_fidelity: float
    ciede2000_palette_distance: float
    polycount: int
    generation_time_seconds: float

class EvaluationResponse(BaseModel):
    id: str
    project_id: str
    job_id: Optional[str] = None
    metrics: MetricValues
    created_at: str
