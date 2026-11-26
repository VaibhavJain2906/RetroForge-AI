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
  }
};
