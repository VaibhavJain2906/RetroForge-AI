import { Project, GenerationJob, MetricValues } from '../types';

const API_BASE = '/api';

export const api = {
  async getHealth() {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },

  async getProjects(): Promise<Project[]> {
    const res = await fetch(`${API_BASE}/projects`);
    return res.json();
  },

  async createProject(name: string, description: string): Promise<Project> {
    const res = await fetch(`${API_BASE}/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description }),
    });
    return res.json();
  },

  async triggerBaseline(projectId: string, params: { extrusion_scale: number; relief_strength: number }): Promise<GenerationJob> {
    const res = await fetch(`${API_BASE}/generation/${projectId}/baseline`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    return res.json();
  },

  async getJobStatus(projectId: string, jobId: string): Promise<GenerationJob> {
    const res = await fetch(`${API_BASE}/generation/${projectId}/jobs/${jobId}`);
    return res.json();
  },

  async getEvaluation(projectId: string): Promise<{ metrics: MetricValues }> {
    const res = await fetch(`${API_BASE}/evaluation/${projectId}`);
    return res.json();
  }
};
