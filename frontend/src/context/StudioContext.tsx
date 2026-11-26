import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { Project, StudioView, SystemHealth, TilesetData, GenerationJob } from '../types';
import { api } from '../services/api';
import { useToast } from './ToastContext';

interface StudioContextType {
  view: StudioView;
  setView: (view: StudioView) => void;
  projects: Project[];
  activeProject: Project | null;
  setActiveProject: (project: Project | null) => void;
  health: SystemHealth | null;
  isLoadingProjects: boolean;
  activeTileset: TilesetData | null;
  setActiveTileset: (tileset: TilesetData | null) => void;
  currentJob: GenerationJob | null;
  isGenerating: boolean;
  sceneStats: { triangles: number; vertices: number; blocks?: number } | null;
  setSceneStats: (stats: { triangles: number; vertices: number; blocks?: number } | null) => void;
  refreshProjects: () => Promise<void>;
  refreshActiveProject: () => Promise<void>;
  createProject: (name: string, description: string) => Promise<Project>;
  deleteProject: (id: string) => Promise<void>;
  runBaselineGeneration: (params: { 
    extrusionScale: number; 
    reliefStrength: number;
    generateNormals?: boolean;
    greedyMeshing?: boolean;
  }) => Promise<void>;
}

const StudioContext = createContext<StudioContextType | undefined>(undefined);

export const StudioProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [view, setView] = useState<StudioView>('dashboard');
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProject, setActiveProject] = useState<Project | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [isLoadingProjects, setIsLoadingProjects] = useState<boolean>(true);
  const [activeTileset, setActiveTileset] = useState<TilesetData | null>(null);
  const [currentJob, setCurrentJob] = useState<GenerationJob | null>(null);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [sceneStats, setSceneStats] = useState<{ triangles: number; vertices: number; blocks?: number } | null>(null);
  const { addToast } = useToast();

  const refreshProjects = useCallback(async () => {
    try {
      setIsLoadingProjects(true);
      const data = await api.getProjects();
      setProjects(data);
      if (data.length > 0 && !activeProject) {
        setActiveProject(data[0]);
      }
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Connection Warning',
        message: err.message || 'Failed to load projects from backend API.',
      });
    } finally {
      setIsLoadingProjects(false);
    }
  }, [activeProject, addToast]);

  useEffect(() => {
    api.getHealth()
      .then(setHealth)
      .catch((err) => {
        addToast({
          type: 'warning',
          title: 'Backend Offline',
          message: 'Could not connect to FastAPI server at http://127.0.0.1:8000',
        });
      });
    refreshProjects();
  }, [addToast, refreshProjects]);

  // Load project tileset automatically when active project changes
  useEffect(() => {
    if (!activeProject) {
      setActiveTileset(null);
      return;
    }
    if (activeProject.has_tileset) {
      api.getTileset(activeProject.id)
        .then((ts) => setActiveTileset(ts))
        .catch(() => setActiveTileset(null));
    } else {
      setActiveTileset(null);
    }
  }, [activeProject?.id, activeProject?.has_tileset]);

  const refreshActiveProject = useCallback(async () => {
    if (!activeProject) return;
    try {
      const updated = await api.getProject(activeProject.id);
      setActiveProject(updated);
      setProjects((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
    } catch {
      // Silent error
    }
  }, [activeProject]);

  const createProject = async (name: string, description: string) => {
    const newProj = await api.createProject(name, description);
    setProjects((prev) => [newProj, ...prev]);
    setActiveProject(newProj);
    addToast({
      type: 'success',
      title: 'Project Created',
      message: `"${name}" ready for tile import.`,
    });
    return newProj;
  };

  const deleteProject = async (id: string) => {
    await api.deleteProject(id);
    setProjects((prev) => prev.filter((p) => p.id !== id));
    if (activeProject?.id === id) {
      setActiveProject(projects.find((p) => p.id !== id) || null);
    }
    addToast({
      type: 'info',
      title: 'Project Removed',
      message: 'Workspace files and manifest deleted.',
    });
  };

  const runBaselineGeneration = async (params: { 
    extrusionScale: number; 
    reliefStrength: number;
    generateNormals?: boolean;
    greedyMeshing?: boolean;
  }) => {
    let proj = activeProject;
    if (!proj) {
      proj = await createProject('Default Dungeon Level', 'Auto-created baseline sandbox');
    }

    setIsGenerating(true);
    addToast({
      type: 'info',
      title: 'Generation Dispatched',
      message: 'Executing CPU heightfield & normal synthesis...',
    });

    try {
      const job = await api.triggerBaseline(proj.id, {
        extrusion_scale: params.extrusionScale,
        relief_strength: params.reliefStrength,
        generate_normals: params.generateNormals ?? true,
        greedy_meshing: params.greedyMeshing ?? true,
      });
      setCurrentJob(job);

      // Poll until finished
      const interval = setInterval(async () => {
        try {
          const status = await api.getJobStatus(proj!.id, job.id);
          setCurrentJob(status);
          if (status.status === 'completed') {
            clearInterval(interval);
            setIsGenerating(false);
            addToast({
              type: 'success',
              title: 'Generation Complete',
              message: '3D Binary GLB level synthesized successfully.',
            });
          } else if (status.status === 'failed') {
            clearInterval(interval);
            setIsGenerating(false);
            addToast({
              type: 'error',
              title: 'Generation Error',
              message: status.error_message || 'Procedural synthesis encountered an error.',
            });
          }
        } catch {
          clearInterval(interval);
          setIsGenerating(false);
        }
      }, 500);
    } catch (err: any) {
      setIsGenerating(false);
      addToast({
        type: 'error',
        title: 'Launch Failed',
        message: err.message,
      });
    }
  };

  return (
    <StudioContext.Provider
      value={{
        view,
        setView,
        projects,
        activeProject,
        setActiveProject,
        health,
        isLoadingProjects,
        activeTileset,
        setActiveTileset,
        currentJob,
        isGenerating,
        sceneStats,
        setSceneStats,
        refreshProjects,
        refreshActiveProject,
        createProject,
        deleteProject,
        runBaselineGeneration,
      }}
    >
      {children}
    </StudioContext.Provider>
  );
};

export const useStudio = () => {
  const context = useContext(StudioContext);
  if (!context) {
    throw new Error('useStudio must be used within a StudioProvider');
  }
  return context;
};
