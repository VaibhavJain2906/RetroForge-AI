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
