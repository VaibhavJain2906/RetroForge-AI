from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal

PropCategory = Literal["Tree", "Rock", "Barrel", "Treasure chest", "Pillar", "Furniture", "Other"]
PropSourceType = Literal["uploaded_png", "tileset_crop", "diffusion_tileset_crop"]
PropProvenance = Literal["procedural_prop", "ai_reconstructed_prop", "synthetic_test_fixture", "pending_reconstruction"]


class PropPreprocessingConfig(BaseModel):
    preserve_transparency: bool = True
    center_object: bool = True
    padding_px: int = Field(default=8, ge=0, le=128)
    preserve_aspect_ratio: bool = True
    upscale_factor: int = Field(default=4, ge=1, le=16)
    remove_background: bool = False
    operations_applied: List[str] = []


class PropReconstructionParams(BaseModel):
    model_id: str = "stabilityai/TripoSR"
    checkpoint_revision: str = "main"
    mc_resolution: int = Field(default=192, ge=64, le=320)
    chunk_size: int = Field(default=8192, ge=1024, le=32768)
    seed: Optional[int] = 42
    preprocessing_mode: Literal["A_native", "B_nearest_4x", "C_bicubic_4x"] = "B_nearest_4x"
    output_format: Literal["glb"] = "glb"


class PropJobBundleManifest(BaseModel):
    manifest_version: str = "1.0.0"
    job_id: str
    project_id: str
    prop_id: str
    created_at: str
    input_asset_filename: str
    input_asset_sha256: str
    original_width: int
    original_height: int
    source_type: PropSourceType
    model_id: str = "stabilityai/TripoSR"
    checkpoint_revision: str = "main"
    preprocessing: PropPreprocessingConfig
    reconstruction_params: PropReconstructionParams
    seed: Optional[int] = 42
    provider: str = "colab_prop_bundle"


class PropResultBundleManifest(BaseModel):
    manifest_version: str = "1.0.0"
    job_id: str
    project_id: str
    prop_id: str
    status: str = "completed"
    model_id: str = "stabilityai/TripoSR"
    model_revision: str = "main"
    provenance: PropProvenance = "ai_reconstructed_prop"
    material_type: Literal["vertex_colors", "uv_textured", "untextured"] = "vertex_colors"
    mesh_filename: str
    mesh_sha256: str
    preview_filename: Optional[str] = None
    preview_sha256: Optional[str] = None
    hardware: Dict[str, Any] = {}
    parameters: Dict[str, Any] = {}
    telemetry: Dict[str, Any] = {}


class PropMeshStats(BaseModel):
    vertex_count: int = 0
    triangle_count: int = 0
    connected_components: int = 0
    bbox_min: List[float] = [0.0, 0.0, 0.0]
    bbox_max: List[float] = [0.0, 0.0, 0.0]
    bbox_size: List[float] = [0.0, 0.0, 0.0]
    material_count: int = 0
    texture_resolution: Optional[List[int]] = None
    file_size_bytes: int = 0
    is_watertight: Optional[bool] = None
    has_vertex_colors: bool = False
    has_uvs: bool = False


class PropRecord(BaseModel):
    id: str
    project_id: str
    name: str
    category: PropCategory = "Other"
    source_type: PropSourceType = "uploaded_png"
    source_image_url: str
    source_image_sha256: str
    preprocessing: PropPreprocessingConfig
    model_id: str = ""
    job_id: str = ""
    mesh_url: Optional[str] = None
    preview_url: Optional[str] = None
    geometry_stats: PropMeshStats = PropMeshStats()
    provenance: PropProvenance = "pending_reconstruction"
    availability_status: str = "pending"
    created_at: str = ""


class PropRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)


class PropCropRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category: PropCategory = "Other"
    source_kind: Literal["original_tileset", "ai_enhanced_tileset"] = "original_tileset"
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)
    width: int = Field(..., ge=1, le=2048)
    height: int = Field(..., ge=1, le=2048)
    preserve_transparency: bool = True
    center_object: bool = True
    padding_px: int = Field(default=8, ge=0, le=128)
    preserve_aspect_ratio: bool = True
    upscale_factor: int = Field(default=4, ge=1, le=16)
    remove_background: bool = False


class ExportPropBundleRequest(BaseModel):
    model_id: str = "stabilityai/TripoSR"
    checkpoint_revision: str = "main"
    mc_resolution: int = Field(default=192, ge=64, le=320)
    chunk_size: int = Field(default=8192, ge=1024, le=32768)
    seed: Optional[int] = 42
    preprocessing_mode: Literal["A_native", "B_nearest_4x", "C_bicubic_4x"] = "B_nearest_4x"


class ImportPropBundleResponse(BaseModel):
    success: bool
    job_id: str
    project_id: str
    prop_id: str
    model_id: str
    provenance: PropProvenance
    mesh_url: str
    preview_url: Optional[str] = None
    geometry_stats: PropMeshStats
    inference_time_seconds: float = 0.0
    hardware: Dict[str, Any] = {}


class PropProviderAvailability(BaseModel):
    id: str
    name: str
    available: bool
    description: str
    provenance: str
    model_id: str
    license: str
    gpu_model: Optional[str] = None
    reason: Optional[str] = None


class PropInstanceCreate(BaseModel):
    prop_id: str
    label: str = ""
    pos_x: float = 0.0
    pos_y: float = 0.0
    pos_z: float = 0.0
    rot_x: float = 0.0
    rot_y: float = 0.0
    rot_z: float = 0.0
    scale_x: float = Field(default=1.0, gt=0.01, le=20.0)
    scale_y: float = Field(default=1.0, gt=0.01, le=20.0)
    scale_z: float = Field(default=1.0, gt=0.01, le=20.0)
    grid_x: Optional[int] = None
    grid_y: Optional[int] = None
    ground_aligned: bool = True


class PropInstanceUpdate(BaseModel):
    label: Optional[str] = None
    pos_x: Optional[float] = None
    pos_y: Optional[float] = None
    pos_z: Optional[float] = None
    rot_x: Optional[float] = None
    rot_y: Optional[float] = None
    rot_z: Optional[float] = None
    scale_x: Optional[float] = Field(default=None, gt=0.01, le=20.0)
    scale_y: Optional[float] = Field(default=None, gt=0.01, le=20.0)
    scale_z: Optional[float] = Field(default=None, gt=0.01, le=20.0)
    grid_x: Optional[int] = None
    grid_y: Optional[int] = None
    ground_aligned: Optional[bool] = None


class PropInstanceRecord(BaseModel):
    id: str
    project_id: str
    prop_id: str
    label: str = ""
    pos_x: float
    pos_y: float
    pos_z: float
    rot_x: float
    rot_y: float
    rot_z: float
    scale_x: float
    scale_y: float
    scale_z: float
    grid_x: Optional[int] = None
    grid_y: Optional[int] = None
    ground_aligned: bool = True
    created_at: str = ""
