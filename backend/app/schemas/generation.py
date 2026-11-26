from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class BaselineParams(BaseModel):
    extrusion_scale: float = Field(default=1.0, ge=0.1, le=5.0)
    generate_normals: bool = True
    relief_strength: float = Field(default=1.0, ge=0.0, le=3.0)
    greedy_meshing: bool = True
    normal_mode: str = Field(default="sobel", description="'sobel' or 'learned_depth'")

class GenAIParams(BaseModel):
    style_prompt: str = Field(default="16-bit retro stone, high detail, nostalgic aesthetic")
    provider: str = Field(default="cpu_mock", description="'local_cuda', 'colab_remote', or 'cpu_mock'")
    remote_worker_url: Optional[str] = None
    remote_worker_token: Optional[str] = None
    denoise_strength: float = Field(default=0.45, ge=0.1, le=0.9)
    generate_props: bool = True

class JobResponse(BaseModel):
    id: str
    project_id: str
    mode: str
    status: str
    progress: float
    stage: str
    error_message: Optional[str] = None
    glb_url: Optional[str] = None
    stats: Optional[Dict[str, Any]] = None
    result: Dict[str, Any] = {}
