from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal

class DepthOutputAssetItem(BaseModel):
    filename: str
    role: Literal[
        "relative_depth_16bit",
        "relative_depth_float32",
        "relative_depth_preview",
        "derived_normal_map"
    ]
    width: int
    height: int
    sha256: str
    format: str

class DepthJobBundleManifest(BaseModel):
    manifest_version: str = "1.0.0"
    job_id: str
    project_id: str
    created_at: str
    model_id: str = "depth-anything/Depth-Anything-V2-Small-hf"
    provider: str = "colab_depth_bundle"
    input_asset_filename: str
    input_asset_sha256: str
    input_source: Literal["original_tileset", "ai_enhanced_tileset"] = "original_tileset"
    input_width: int
    input_height: int
    tile_width: int = 16
    tile_height: int = 16
    margin: int = 0
    spacing: int = 0
    target_inference_size: int = 518
    normal_strength: float = 1.5
    normal_smoothing_radius: float = 0.5
    depth_format: str = "uint16"
    provenance: str = "learned_relative_depth"

class DepthResultBundleManifest(BaseModel):
    manifest_version: str = "1.0.0"
    job_id: str
    project_id: str
    status: str = "completed"
    model_id: str = "depth-anything/Depth-Anything-V2-Small-hf"
    model_revision: Optional[str] = "main"
    provenance: Literal["learned_relative_depth", "sobel_pseudo_relief"] = "learned_relative_depth"
    depth_convention: str = "higher_is_nearer"
    normalization_method: str = "min_max_affine_invariant"
    depth_strength: float = 1.5
    hardware: Dict[str, Any] = {}
    parameters: Dict[str, Any] = {}
    telemetry: Dict[str, Any] = {}
    output_assets: List[DepthOutputAssetItem] = []
    target_project_id: Optional[str] = None
    reassociated: bool = False
    reassociation_audit: Optional[Dict[str, Any]] = None

class ExportDepthBundleRequest(BaseModel):
    input_source: Literal["original_tileset", "ai_enhanced_tileset"] = "original_tileset"
    model_id: str = Field(default="depth-anything/Depth-Anything-V2-Small-hf")
    normal_strength: float = Field(default=1.5, ge=0.1, le=10.0)
    normal_smoothing_radius: float = Field(default=0.5, ge=0.0, le=5.0)
    target_inference_size: int = Field(default=518, ge=256, le=1024)

class DepthProviderAvailability(BaseModel):
    id: str
    name: str
    available: bool
    description: str
    provenance: str
    gpu_model: Optional[str] = None
    vram_detected_gb: Optional[float] = None
    reason: Optional[str] = None

class ImportDepthBundleResponse(BaseModel):
    success: bool
    job_id: str
    project_id: str
    model_id: str
    provenance: str
    depth_preview_url: str
    depth_16bit_url: Optional[str] = None
    normal_map_url: str
    inference_time_seconds: float
    hardware: Dict[str, Any]
    target_project_id: Optional[str] = None
    reassociated: bool = False
