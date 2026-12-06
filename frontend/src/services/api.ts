import { 
  Project, 
  TilesetData, 
  MapData, 
  BaselineParams, 
  GenerationJob, 
  EvaluationRecord, 
  SystemHealth 
} from '../types';

const API_BASE = '/api';

export const api = {
  async getHealth(): Promise<SystemHealth> {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error(`Health check failed (${res.status})`);
    return res.json();
  },

  async getProjects(): Promise<Project[]> {
    const res = await fetch(`${API_BASE}/projects`);
    if (!res.ok) throw new Error(`Failed to fetch projects (${res.status})`);
    return res.json();
  },

  async getProject(projectId: string): Promise<Project> {
    const res = await fetch(`${API_BASE}/projects/${projectId}`);
    if (!res.ok) throw new Error(`Project not found (${res.status})`);
    return res.json();
  },

  async createProject(name: string, description: string = ''): Promise<Project> {
    const res = await fetch(`${API_BASE}/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description }),
    });
    if (!res.ok) throw new Error(`Failed to create project (${res.status})`);
    return res.json();
  },

  async updateProject(
    projectId: string, 
    data: { name?: string; description?: string; metadata?: Record<string, any> }
  ): Promise<Project> {
    const res = await fetch(`${API_BASE}/projects/${projectId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error(`Failed to update project (${res.status})`);
    return res.json();
  },

  async deleteProject(projectId: string): Promise<void> {
    const res = await fetch(`${API_BASE}/projects/${projectId}`, {
      method: 'DELETE',
    });
    if (!res.ok && res.status !== 204) {
      throw new Error(`Failed to delete project (${res.status})`);
    }
  },

  async uploadTileset(
    projectId: string, 
    file: File, 
    tileWidth: number = 16, 
    tileHeight: number = 16,
    margin: number = 0,
    spacing: number = 0
  ): Promise<TilesetData> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('tile_width', tileWidth.toString());
    formData.append('tile_height', tileHeight.toString());
    formData.append('margin', margin.toString());
    formData.append('spacing', spacing.toString());

    const res = await fetch(`${API_BASE}/tilesets/${projectId}/upload`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Tileset upload failed (${res.status})`);
    }
    return res.json();
  },

  async getTileset(projectId: string): Promise<TilesetData> {
    const res = await fetch(`${API_BASE}/tilesets/${projectId}`);
    if (!res.ok) throw new Error(`Tileset not found (${res.status})`);
    return res.json();
  },

  getTilesetImageUrl(projectId: string): string {
    return `${API_BASE}/tilesets/${projectId}/image`;
  },

  async uploadMap(
    projectId: string, 
    file: File, 
    format: string = 'auto'
  ): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('format', format);

    const res = await fetch(`${API_BASE}/maps/${projectId}/upload`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Map upload failed (${res.status})`);
    }
    return res.json();
  },

  async getMap(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/maps/${projectId}`);
    if (!res.ok) throw new Error(`Map not found (${res.status})`);
    return res.json();
  },

  async triggerBaseline(
    projectId: string, 
    params: BaselineParams
  ): Promise<GenerationJob> {
    const res = await fetch(`${API_BASE}/generation/${projectId}/baseline`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) throw new Error(`Generation trigger failed (${res.status})`);
    return res.json();
  },

  async getJobStatus(projectId: string, jobId: string): Promise<GenerationJob> {
    const res = await fetch(`${API_BASE}/generation/${projectId}/jobs/${jobId}`);
    if (!res.ok) throw new Error(`Failed to query job status (${res.status})`);
    return res.json();
  },

  async getEvaluation(projectId: string): Promise<EvaluationRecord> {
    const res = await fetch(`${API_BASE}/evaluation/${projectId}`);
    if (!res.ok) throw new Error(`Failed to fetch evaluation metrics (${res.status})`);
    return res.json();
  },

  getGlbDownloadUrl(projectId: string): string {
    return `${API_BASE}/generation/${projectId}/glb`;
  },

  async getGenAiProviders(): Promise<any[]> {
    const res = await fetch(`${API_BASE}/genai/providers`);
    if (!res.ok) throw new Error(`Failed to fetch AI providers (${res.status})`);
    return res.json();
  },

  async exportJobBundle(
    projectId: string, 
    params: {
      style_prompt: string;
      negative_prompt: string;
      seed: number;
      denoising_strength: number;
      guidance_scale: number;
      num_inference_steps?: number;
      model_id?: string;
    }
  ): Promise<{ blob: Blob; filename: string }> {
    const res = await fetch(`${API_BASE}/genai/${projectId}/export-bundle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Job bundle export failed (${res.status})`);
    }
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match ? match[1] : `retroforge_job_${projectId}.rfjob.zip`;
    return { blob, filename };
  },

  async importResultBundle(projectId: string, file: File): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/genai/${projectId}/import-bundle`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Result bundle import failed (${res.status})`);
    }
    return res.json();
  },

  getAiGlbDownloadUrl(projectId: string): string {
    return `${API_BASE}/genai/${projectId}/ai-glb`;
  },

  getAiTextureUrl(projectId: string): string {
    return `${API_BASE}/genai/${projectId}/ai-texture`;
  },

  async getSceneComparison(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/genai/${projectId}/comparison`);
    if (!res.ok) throw new Error(`Failed to fetch scene comparison (${res.status})`);
    return res.json();
  },

  // STAGE 06A: Learned Depth & Normal Derivation API
  async getDepthProviders(): Promise<any[]> {
    const res = await fetch(`${API_BASE}/depth/providers`);
    if (!res.ok) throw new Error(`Failed to fetch depth providers (${res.status})`);
    return res.json();
  },

  async exportDepthBundle(
    projectId: string,
    params: {
      input_source: 'original_tileset' | 'ai_enhanced_tileset';
      model_id?: string;
      normal_strength?: number;
      normal_smoothing_radius?: number;
      target_inference_size?: number;
    }
  ): Promise<{ blob: Blob; filename: string }> {
    const res = await fetch(`${API_BASE}/depth/${projectId}/export-bundle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Depth bundle export failed (${res.status})`);
    }
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match ? match[1] : `${projectId}_depth_bundle.rfdjob.zip`;
    return { blob, filename };
  },

  async importDepthBundle(projectId: string, file: File): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/depth/${projectId}/import-bundle`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Depth bundle import failed (${res.status})`);
    }
    return res.json();
  },

  async getDepthStatus(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/depth/${projectId}/status`);
    if (!res.ok) throw new Error(`Failed to fetch depth status (${res.status})`);
    return res.json();
  },

  getDepthPreviewUrl(projectId: string): string {
    return `${API_BASE}/depth/${projectId}/depth-preview`;
  },

  getDepth16bitUrl(projectId: string): string {
    return `${API_BASE}/depth/${projectId}/depth-16bit`;
  },

  getDepthNormalMapUrl(projectId: string): string {
    return `${API_BASE}/depth/${projectId}/normal-map`;
  },

  getLearnedGlbUrl(projectId: string): string {
    return `${API_BASE}/depth/${projectId}/learned-glb`;
  },

  // STAGE 06B: Single-Image 3D Prop Reconstruction & Scene Composition API
  async getPropProviders(): Promise<any[]> {
    const res = await fetch(`${API_BASE}/props/providers`);
    if (!res.ok) throw new Error(`Failed to fetch prop providers (${res.status})`);
    return res.json();
  },

  async listProps(projectId: string): Promise<any[]> {
    const res = await fetch(`${API_BASE}/props/${projectId}`);
    if (!res.ok) throw new Error(`Failed to fetch props (${res.status})`);
    return res.json();
  },

  async uploadProp(projectId: string, formData: FormData): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/upload`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Prop upload failed (${res.status})`);
    }
    return res.json();
  },

  async cropPropFromTileset(projectId: string, payload: Record<string, any>): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/crop-from-tileset`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Prop crop failed (${res.status})`);
    }
    return res.json();
  },

  async renameProp(projectId: string, propId: string, name: string): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    if (!res.ok) throw new Error(`Rename prop failed (${res.status})`);
    return res.json();
  },

  async deleteProp(projectId: string, propId: string): Promise<void> {
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error(`Delete prop failed (${res.status})`);
  },

  async exportPropBundle(
    projectId: string,
    propId: string,
    params: Record<string, any>
  ): Promise<{ blob: Blob; filename: string }> {
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}/export-bundle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Prop bundle export failed (${res.status})`);
    }
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match ? match[1] : `${propId}.rfpjob.zip`;
    return { blob, filename };
  },

  async importPropBundle(projectId: string, propId: string, file: File): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}/import-bundle`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Prop bundle import failed (${res.status})`);
    }
    return res.json();
  },

  async getSuggestedPropPlacement(projectId: string): Promise<{ pos_x: number; pos_y: number; pos_z: number; grid_x: number; grid_y: number; walkable: boolean }> {
    const res = await fetch(`${API_BASE}/props/${projectId}/suggested-placement`);
    if (!res.ok) return { pos_x: 0.5, pos_y: 0.0, pos_z: 0.5, grid_x: 0, grid_y: 0, walkable: true };
    return res.json();
  },

  async listPropInstances(projectId: string): Promise<any[]> {
    const res = await fetch(`${API_BASE}/props/${projectId}/instances`);
    if (!res.ok) throw new Error(`Failed to fetch prop instances (${res.status})`);
    return res.json();
  },

  async createPropInstance(projectId: string, payload: Record<string, any>): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/instances`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to place prop instance (${res.status})`);
    }
    return res.json();
  },

  async updatePropInstance(projectId: string, instanceId: string, payload: Record<string, any>): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/instances/${instanceId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`Failed to update prop instance (${res.status})`);
    return res.json();
  },

  async deletePropInstance(projectId: string, instanceId: string): Promise<void> {
    const res = await fetch(`${API_BASE}/props/${projectId}/instances/${instanceId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error(`Failed to delete prop instance (${res.status})`);
  },

  getPropMeshUrl(projectId: string, propId: string): string {
    return `${API_BASE}/props/${projectId}/${propId}/mesh`;
  },

  getPropVariantMeshUrl(projectId: string, propId: string, variantName: string): string {
    return `${API_BASE}/props/${projectId}/${propId}/variants/${encodeURIComponent(variantName)}/mesh`;
  },

  getCompleteSceneGlbUrl(projectId: string, terrainMode: 'baseline' | 'ai_enhanced' | 'learned_depth'): string {
    return `${API_BASE}/props/${projectId}/complete-scene-glb?terrain_mode=${terrainMode}`;
  },

  // STAGE 07: Unified Workflow, Mesh Optimization, Scene Config, Collisions & Research Registry
  async getWorkflowStatus(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/workflow/${projectId}`);
    if (!res.ok) throw new Error(`Failed to fetch workflow status (${res.status})`);
    return res.json();
  },

  async listJobs(projectId: string): Promise<any[]> {
    const res = await fetch(`${API_BASE}/jobs/${projectId}`);
    if (!res.ok) throw new Error(`Failed to fetch jobs (${res.status})`);
    return res.json();
  },

  async getSceneConfig(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/scene-config/${projectId}`);
    if (!res.ok) throw new Error(`Failed to fetch scene config (${res.status})`);
    return res.json();
  },

  async updateSceneConfig(projectId: string, cfg: { base_color_source: string; normal_source: string; prop_variants: Record<string, string> }): Promise<any> {
    const res = await fetch(`${API_BASE}/scene-config/${projectId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(cfg),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to update scene config (${res.status})`);
    }
    return res.json();
  },

  getConfiguredCompleteSceneUrl(projectId: string): string {
    return `${API_BASE}/scene-config/${projectId}/export-glb`;
  },

  async listPropVariants(projectId: string, propId: string): Promise<any[]> {
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}/variants`);
    if (!res.ok) throw new Error(`Failed to fetch prop variants (${res.status})`);
    return res.json();
  },

  async optimizePropMesh(
    projectId: string,
    propId: string,
    variantName: string,
    targetTriangles: number,
    reductionPct?: number,
    preset?: string
  ): Promise<any> {
    const body: Record<string, any> = { variant_name: variantName, target_triangles: targetTriangles };
    if (reductionPct !== undefined) body.reduction_pct = reductionPct;
    if (preset) body.preset = preset;
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}/optimize`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Mesh optimization failed (${res.status})`);
    }
    return res.json();
  },

  async generatePropBaseline(
    projectId: string,
    propId: string,
    method: 'billboard' | 'extrusion',
    extrusionDepth = 0.25
  ): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/${propId}/generate-baseline`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ method, extrusion_depth: extrusionDepth }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Baseline generation failed (${res.status})`);
    }
    return res.json();
  },

  async retryJob(projectId: string, jobId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/jobs/${projectId}/${jobId}/retry`, { method: 'POST' });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Job retry failed (${res.status})`);
    }
    return res.json();
  },

  async importDemoProjects(): Promise<any> {
    const res = await fetch(`${API_BASE}/projects/demos/import`, { method: 'POST' });
    if (!res.ok) throw new Error(`Failed to import demo projects (${res.status})`);
    return res.json();
  },

  async getResearchSynthesis(): Promise<any> {
    const res = await fetch(`${API_BASE}/evaluation/research/synthesis`);
    if (!res.ok) throw new Error(`Failed to fetch research synthesis (${res.status})`);
    return res.json();
  },

  getResearchSynthesisExportUrl(format: 'csv' | 'json'): string {
    return `${API_BASE}/evaluation/research/export/${format}`;
  },

  async getResearchRegistry(): Promise<any> {
    const res = await fetch(`${API_BASE}/evaluation/research/registry`);
    if (!res.ok) throw new Error(`Failed to fetch research registry (${res.status})`);
    return res.json();
  },

  getResearchFigureUrl(filename: string): string {
    return `${API_BASE}/evaluation/research/figures/${encodeURIComponent(filename)}`;
  },

  getResearchTableUrl(filename: string): string {
    return `${API_BASE}/evaluation/research/tables/${encodeURIComponent(filename)}`;
  },

  async checkPropCollisions(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/props/${projectId}/collisions`);
    if (!res.ok) return { has_collision: false, terrain_collisions: [], prop_collisions: [] };
    return res.json();
  },

  async syncResearchExperiments(projectId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/research/experiments/sync/${projectId}`, { method: 'POST' });
    if (!res.ok) throw new Error(`Failed to sync experiments (${res.status})`);
    return res.json();
  },

  async listResearchExperiments(projectId?: string): Promise<any[]> {
    const q = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
    const res = await fetch(`${API_BASE}/research/experiments${q}`);
    if (!res.ok) throw new Error(`Failed to load experiments (${res.status})`);
    return res.json();
  },

  getResearchExportUrl(projectId: string | undefined, format: 'csv' | 'json'): string {
    const q = projectId ? `project_id=${encodeURIComponent(projectId)}&format=${format}` : `format=${format}`;
    return `${API_BASE}/research/experiments/export?${q}`;
  }
};
