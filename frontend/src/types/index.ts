export interface Project {
  id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  has_tileset: boolean;
  has_map: boolean;
  status: string;
  metadata: Record<string, any>;
}

export interface TileInfo {
  index: number;
  x: number;
  y: number;
  width: number;
  height: number;
  is_empty: boolean;
  dominant_color?: string;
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

export interface MetricValues {
  layout_iou: number;
  ssim_texture_fidelity: number;
  ciede2000_palette_distance: number;
  polycount: number;
  generation_time_seconds: number;
}

export interface GenerationJob {
  id: string;
  project_id: string;
  mode: 'baseline' | 'genai';
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  stage: string;
  error_message?: string;
  glb_url?: string;
}
