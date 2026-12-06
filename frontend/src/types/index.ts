export type StudioView = 
  | 'dashboard' 
  | 'importer' 
  | 'studio' 
  | 'evaluation' 
  | 'export' 
  | 'settings';

export interface Project {
  id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  has_tileset: boolean;
  has_map: boolean;
  status: 'created' | 'ready' | 'processing' | 'completed' | 'error';
  metadata: Record<string, any>;
}

export interface TileInfo {
  index: number;
  x: number;
  y: number;
  width: number;
  height: number;
  is_empty: boolean;
  dominant_color?: string | null;
  hash: string;
  url: string;
}

export interface TilesetData {
  id: string;
  project_id: string;
  filename: string;
  width: number;
  height: number;
  tile_width: number;
  tile_height: number;
  total_tiles: number;
  unique_tiles: number;
  tiles: TileInfo[];
}

export interface LayerInfo {
  name: string;
  width: number;
  height: number;
  data: number[];
  visible: boolean;
  elevation: number;
}

export interface MapData {
  id: string;
  project_id: string;
  filename: string;
  format: string;
  width: number;
  height: number;
  tile_width: number;
  tile_height: number;
  layers: LayerInfo[];
}

export interface BaselineParams {
  extrusion_scale: number;
  generate_normals: boolean;
  relief_strength: number;
  greedy_meshing: boolean;
}

export interface GenAIJobBundleParams {
  style_prompt: string;
  negative_prompt?: string;
  base_model: string;
  controlnet_adapter: string;
  denoise_strength: number;
  guidance_scale: number;
  num_inference_steps: number;
  seed: number;
  generate_props: boolean;
}

export interface GenerationJob {
  id: string;
  project_id: string;
  mode: 'baseline' | 'genai';
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  stage: string;
  error_message?: string | null;
  glb_url?: string | null;
  stats?: {
    triangle_count: number;
    vertex_count: number;
    glb_size_bytes: number;
    blocks_count: number;
    has_texture: boolean;
    has_normals: boolean;
    optimization_enabled: boolean;
    duration_ms: number;
  };
  result?: Record<string, any>;
}

export interface MetricValues {
  layout_iou: number;
  ssim_texture_fidelity: number;
  ciede2000_palette_distance: number;
  polycount: number;
  generation_time_seconds: number;
}

export interface EvaluationRecord {
  id?: string | null;
  project_id: string;
  job_id?: string | null;
  evaluated: boolean;
  status: string;
  message?: string;
  provenance: string;
  metrics: MetricValues | null;
  created_at?: string | null;
}

export interface SystemHealth {
  status: string;
  service: string;
  version: string;
  hardware: {
    cuda_available: boolean;
    device: string;
    python_version: string;
  };
  timestamp: string;
}

export interface ToastMessage {
  id: string;
  type: 'info' | 'success' | 'warning' | 'error';
  title: string;
  message?: string;
  durationMs?: number;
}

export type PropCategory =
  | 'Tree'
  | 'Rock'
  | 'Barrel'
  | 'Treasure chest'
  | 'Pillar'
  | 'Furniture'
  | 'Other';

export interface PropMeshStats {
  vertex_count: number;
  triangle_count: number;
  connected_components: number;
  bbox_min: number[];
  bbox_max: number[];
  bbox_size: number[];
  material_count: number;
  texture_resolution?: number[] | null;
  file_size_bytes: number;
  is_watertight?: boolean | null;
  has_vertex_colors: boolean;
  has_uvs: boolean;
}

export interface PropRecord {
  id: string;
  project_id: string;
  name: string;
  category: PropCategory;
  source_type: 'uploaded_png' | 'tileset_crop' | 'diffusion_tileset_crop';
  source_image_url: string;
  source_image_sha256: string;
  preprocessing: Record<string, any>;
  model_id: string;
  job_id: string;
  mesh_url?: string | null;
  preview_url?: string | null;
  geometry_stats: PropMeshStats;
  provenance: 'procedural_prop' | 'ai_reconstructed_prop' | 'synthetic_test_fixture' | 'pending_reconstruction';
  availability_status: 'pending' | 'ready' | 'failed';
  created_at: string;
}

export interface PropInstanceRecord {
  id: string;
  project_id: string;
  prop_id: string;
  label: string;
  pos_x: number;
  pos_y: number;
  pos_z: number;
  rot_x: number;
  rot_y: number;
  rot_z: number;
  scale_x: number;
  scale_y: number;
  scale_z: number;
  grid_x?: number | null;
  grid_y?: number | null;
  ground_aligned: boolean;
  created_at: string;
}

export interface PropProviderAvailability {
  id: string;
  name: string;
  available: boolean;
  description: string;
  provenance: string;
  model_id: string;
  license: string;
  gpu_model?: string | null;
  reason?: string | null;
}
