from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class JobBundleManifest(BaseModel):
    manifest_version: str = "1.0.0"
    job_id: str
    project_id: str
    created_at: str
    style_prompt: str
    negative_prompt: str
    seed: int = 42
    denoising_strength: float = 0.40
    guidance_scale: float = 7.5
    num_inference_steps: int = 30
    model_id: str = "runwayml/stable-diffusion-v1-5"
    provider: str = "colab_bundle"
    input_asset_filename: str
    input_asset_sha256: str
    input_width: int
    input_height: int
    tile_width: int = 16
    tile_height: int = 16
    margin: int = 0
    spacing: int = 0
    downsampling_method: str = "nearest"

class OutputAssetItem(BaseModel):
    filename: str
    role: str = "ai_enhanced_tileset"
    width: int
    height: int
    sha256: str

class ResultBundleManifest(BaseModel):
    manifest_version: str = "1.0.0"
    job_id: str
    project_id: str
    status: str = "completed"
    model_id: str
    model_revision: Optional[str] = "main"
    hardware: Dict[str, Any] = {}
    parameters: Dict[str, Any] = {}
    telemetry: Dict[str, Any] = {}
    output_assets: List[OutputAssetItem] = []
    target_project_id: Optional[str] = None
    reassociated: bool = False
    reassociation_audit: Optional[Dict[str, Any]] = None

class ExportJobBundleRequest(BaseModel):
    style_prompt: str = Field(default="16-bit retro stone catacomb, mossy brickwork, warm lighting")
    negative_prompt: str = Field(default="blurry, photorealistic, chromatic aberration, low quality, noise")
    seed: int = Field(default=42, ge=0, le=2147483647)
    denoising_strength: float = Field(default=0.40, ge=0.05, le=0.95)
    guidance_scale: float = Field(default=7.5, ge=1.0, le=20.0)
    num_inference_steps: int = Field(default=30, ge=10, le=100)
    model_id: str = Field(default="runwayml/stable-diffusion-v1-5")

class ProviderAvailability(BaseModel):
    id: str
    name: str
    available: bool
    description: str
    reason: Optional[str] = None
    vram_detected_gb: Optional[float] = None

class ImportBundleResponse(BaseModel):
    success: bool
    job_id: str
    project_id: str
    model_id: str
    inference_time_seconds: float
    hardware: Dict[str, Any]
    output_texture_url: str
    ai_glb_url: str
    polycount: int
    provenance: str
    source_project_id: Optional[str] = None
    target_project_id: Optional[str] = None
    reassociated: bool = False
    source_job_id: Optional[str] = None
