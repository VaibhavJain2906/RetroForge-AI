import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { Project, StudioView, SystemHealth, TilesetData, MapData, GenerationJob, PropRecord, PropInstanceRecord, PropProviderAvailability } from '../types';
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
  activeMap: MapData | null;
  setActiveMap: (map: MapData | null) => void;
  selectedEntity: 'terrain' | 'prop' | null;
  setSelectedEntity: (entity: 'terrain' | 'prop' | null) => void;
  selectedPropId: string | null;
  setSelectedPropId: (id: string | null) => void;
  normalDerivationMode: 'tile_aware' | 'atlas_wide';
  setNormalDerivationMode: (mode: 'tile_aware' | 'atlas_wide') => void;
  showDemoRig: boolean;
  setShowDemoRig: (show: boolean) => void;
  currentJob: GenerationJob | null;
  isGenerating: boolean;
  sceneStats: {
    triangles: number;
    vertices: number;
    terrainTriangles?: number;
    terrainVertices?: number;
    propTriangles?: number;
    propVertices?: number;
    uniquePropCount?: number;
    instantiatedPropCount?: number;
    blocks?: number;
  } | null;
  setSceneStats: (stats: {
    triangles: number;
    vertices: number;
    terrainTriangles?: number;
    terrainVertices?: number;
    propTriangles?: number;
    propVertices?: number;
    uniquePropCount?: number;
    instantiatedPropCount?: number;
    blocks?: number;
  } | null) => void;
  activeSceneMode: 'baseline' | 'ai_enhanced' | 'learned_depth';
  setActiveSceneMode: (mode: 'baseline' | 'ai_enhanced' | 'learned_depth') => void;
  aiJob: any | null;
  isExportingBundle: boolean;
  isImportingBundle: boolean;
  hasAiScene: boolean;
  depthStatus: any | null;
  isExportingDepthBundle: boolean;
  isImportingDepthBundle: boolean;
  activeNormalMode: 'sobel' | 'learned_depth';
  depthStrength: number;
  setActiveNormalMode: (mode: 'sobel' | 'learned_depth') => void;
  setDepthStrength: (strength: number) => void;
  propsList: PropRecord[];
  propInstances: PropInstanceRecord[];
  propProviders: PropProviderAvailability[];
  previewPropId: string | null;
  setPreviewPropId: (id: string | null) => void;
  previewPropVariant: string;
  setPreviewPropVariant: (variant: string) => void;
  selectedInstanceId: string | null;
  setSelectedInstanceId: (id: string | null) => void;
  refreshProps: () => Promise<void>;
  exportDepthBundle: (params: {
    input_source: 'original_tileset' | 'ai_enhanced_tileset';
    model_id?: string;
    normal_strength?: number;
    normal_smoothing_radius?: number;
    target_inference_size?: number;
  }) => Promise<void>;
  importDepthBundle: (file: File) => Promise<any>;
  refreshDepthStatus: () => Promise<void>;
  exportJobBundle: (params: {
    stylePrompt: string;
    negativePrompt: string;
    seed: number;
    denoiseStrength: number;
    guidanceScale: number;
  }) => Promise<void>;
  importResultBundle: (file: File) => Promise<any>;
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
  const [activeMap, setActiveMap] = useState<MapData | null>(null);
  const [selectedEntity, setSelectedEntity] = useState<'terrain' | 'prop' | null>('terrain');
  const [selectedPropId, setSelectedPropId] = useState<string | null>(null);
  const [normalDerivationMode, setNormalDerivationMode] = useState<'tile_aware' | 'atlas_wide'>('tile_aware');
  const [showDemoRig, setShowDemoRig] = useState<boolean>(false);
  const [currentJob, setCurrentJob] = useState<GenerationJob | null>(null);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [sceneStats, setSceneStats] = useState<{
    triangles: number;
    vertices: number;
    terrainTriangles?: number;
    terrainVertices?: number;
    propTriangles?: number;
    propVertices?: number;
    uniquePropCount?: number;
    instantiatedPropCount?: number;
    blocks?: number;
  } | null>(null);
  const [activeSceneMode, setActiveSceneMode] = useState<'baseline' | 'ai_enhanced' | 'learned_depth'>('baseline');
  const [aiJob, setAiJob] = useState<any | null>(null);
  const [isExportingBundle, setIsExportingBundle] = useState<boolean>(false);
  const [isImportingBundle, setIsImportingBundle] = useState<boolean>(false);
  const [hasAiScene, setHasAiScene] = useState<boolean>(false);
  const [depthStatus, setDepthStatus] = useState<any | null>(null);
  const [isExportingDepthBundle, setIsExportingDepthBundle] = useState<boolean>(false);
  const [isImportingDepthBundle, setIsImportingDepthBundle] = useState<boolean>(false);
  const [activeNormalMode, setActiveNormalMode] = useState<'sobel' | 'learned_depth'>('sobel');
  const [depthStrength, setDepthStrength] = useState<number>(1.5);
  const [propsList, setPropsList] = useState<PropRecord[]>([]);
  const [propInstances, setPropInstances] = useState<PropInstanceRecord[]>([]);
  const [propProviders, setPropProviders] = useState<PropProviderAvailability[]>([]);
  const [previewPropId, setPreviewPropId] = useState<string | null>(null);
  const [previewPropVariant, setPreviewPropVariant] = useState<string>('original');
  const [selectedInstanceId, setSelectedInstanceId] = useState<string | null>(null);
  const { addToast } = useToast();

  // Synchronous ref tracking the currently active project ID to prevent stale async races
  const activeProjectIdRef = useRef<string | null>(null);
  const genPollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  activeProjectIdRef.current = activeProject?.id ?? null;

  const refreshProps = useCallback(async () => {
    const targetId = activeProject?.id;
    if (!targetId) {
      setPropsList([]);
      setPropInstances([]);
      return;
    }
    try {
      const [pList, iList] = await Promise.all([
        api.listProps(targetId),
        api.listPropInstances(targetId),
      ]);
      if (activeProjectIdRef.current !== targetId) return;
      setPropsList(pList);
      setPropInstances(iList);
    } catch {
      // Non-fatal
    }
  }, [activeProject?.id]);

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
    api.getPropProviders().then(setPropProviders).catch(() => {});
    refreshProjects();
  }, [addToast, refreshProjects]);

  // Immediately isolate & reset project-scoped state whenever activeProject?.id changes
  useEffect(() => {
    if (genPollRef.current) {
      clearInterval(genPollRef.current);
      genPollRef.current = null;
    }
    setIsGenerating(false);
    setSceneStats(null);
    setCurrentJob(null);
    setHasAiScene(false);
    setAiJob(null);
    setDepthStatus(null);
    setActiveSceneMode('baseline');
    setActiveNormalMode('sobel');
    setSelectedEntity('terrain');
    setSelectedPropId(null);
    setPropsList([]);
    setPropInstances([]);
    setPreviewPropId(null);
    setPreviewPropVariant('original');
    setSelectedInstanceId(null);
    refreshProps();
  }, [activeProject?.id, refreshProps]);

  // Load project tileset and map automatically when active project changes
  useEffect(() => {
    let cancelled = false;
    setShowDemoRig(false);
    const targetId = activeProject?.id;
    if (!activeProject || !targetId) {
      setActiveTileset(null);
      setActiveMap(null);
      return;
    }
    if (activeProject.has_tileset) {
      api.getTileset(targetId)
        .then((ts) => {
          if (!cancelled && activeProjectIdRef.current === targetId) setActiveTileset(ts);
        })
        .catch(() => {
          if (!cancelled && activeProjectIdRef.current === targetId) setActiveTileset(null);
        });
    } else {
      setActiveTileset(null);
    }
    if (activeProject.has_map) {
      api.getMap(targetId)
        .then((mp) => {
          if (cancelled || activeProjectIdRef.current !== targetId) return;
          const normalizedLayers = mp?.layers || mp?.normalized_map?.layers || [];
          setActiveMap({ ...mp, layers: normalizedLayers });
        })
        .catch(() => {
          if (!cancelled && activeProjectIdRef.current === targetId) setActiveMap(null);
        });
    } else {
      setActiveMap(null);
    }
    return () => {
      cancelled = true;
    };
  }, [activeProject?.id, activeProject?.has_tileset, activeProject?.has_map]);

  // Check AI enhanced scene & baseline job existence when active project changes
  useEffect(() => {
    let cancelled = false;
    const targetId = activeProject?.id;
    if (!targetId) {
      setCurrentJob(null);
      setHasAiScene(false);
      setAiJob(null);
      return;
    }
    api.getSceneComparison(targetId)
      .then((comp) => {
        if (cancelled || activeProjectIdRef.current !== targetId) return;
        if (comp && comp.has_baseline) {
          setCurrentJob({
            id: `hydrated_base_${targetId}`,
            project_id: targetId,
            mode: 'baseline',
            status: 'completed',
            progress: 1.0,
            stage: 'finished',
            glb_url: comp.baseline?.glb_url,
            stats: {
              triangle_count: comp.baseline?.triangle_count || 0,
              vertex_count: 0,
              glb_size_bytes: 0,
              blocks_count: 0,
              has_texture: true,
              has_normals: true,
              optimization_enabled: true,
              duration_ms: comp.baseline?.generation_time_ms || 0,
            },
          });
        } else {
          setCurrentJob(null);
        }
        if (comp && comp.has_ai_enhanced) {
          setHasAiScene(true);
          if (comp.ai_enhanced) {
            setAiJob(comp.ai_enhanced);
          }
        } else {
          setHasAiScene(false);
          setAiJob(null);
        }
      })
      .catch(() => {
        if (cancelled || activeProjectIdRef.current !== targetId) return;
        setCurrentJob(null);
        setHasAiScene(false);
        setAiJob(null);
      });
    return () => {
      cancelled = true;
    };
  }, [activeProject?.id]);

  // Check learned depth status when active project changes
  const refreshDepthStatus = useCallback(async () => {
    const targetId = activeProject?.id;
    if (!targetId) {
      setDepthStatus(null);
      return;
    }
    try {
      const status = await api.getDepthStatus(targetId);
      if (activeProjectIdRef.current !== targetId) return;
      setDepthStatus(status);
      if (status.has_learned_normal) {
        setActiveNormalMode('learned_depth');
      }
    } catch {
      if (activeProjectIdRef.current !== targetId) return;
      setDepthStatus(null);
    }
  }, [activeProject?.id]);

  useEffect(() => {
    refreshDepthStatus();
  }, [refreshDepthStatus]);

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

    const targetId = proj.id;
    try {
      const job = await api.triggerBaseline(targetId, {
        extrusion_scale: params.extrusionScale,
        relief_strength: params.reliefStrength,
        generate_normals: params.generateNormals ?? true,
        greedy_meshing: params.greedyMeshing ?? true,
        normal_derivation_mode: normalDerivationMode,
      } as any);
      if (activeProjectIdRef.current !== targetId) return;
      setCurrentJob(job);

      // Poll until finished (guarded against project switch)
      if (genPollRef.current) clearInterval(genPollRef.current);
      const interval = setInterval(async () => {
        if (activeProjectIdRef.current !== targetId) {
          clearInterval(interval);
          if (genPollRef.current === interval) genPollRef.current = null;
          return;
        }
        try {
          const status = await api.getJobStatus(targetId, job.id);
          if (activeProjectIdRef.current !== targetId) {
            clearInterval(interval);
            if (genPollRef.current === interval) genPollRef.current = null;
            return;
          }
          setCurrentJob(status);
          if (status.status === 'completed') {
            clearInterval(interval);
            if (genPollRef.current === interval) genPollRef.current = null;
            setIsGenerating(false);
            addToast({
              type: 'success',
              title: 'Generation Complete',
              message: '3D Binary GLB level synthesized successfully.',
            });
          } else if (status.status === 'failed') {
            clearInterval(interval);
            if (genPollRef.current === interval) genPollRef.current = null;
            setIsGenerating(false);
            addToast({
              type: 'error',
              title: 'Generation Error',
              message: status.error_message || 'Procedural synthesis encountered an error.',
            });
          }
        } catch {
          clearInterval(interval);
          if (genPollRef.current === interval) genPollRef.current = null;
          if (activeProjectIdRef.current === targetId) setIsGenerating(false);
        }
      }, 500);
      genPollRef.current = interval;
    } catch (err: any) {
      if (activeProjectIdRef.current === targetId) {
        setIsGenerating(false);
        addToast({
          type: 'error',
          title: 'Launch Failed',
          message: err.message,
        });
      }
    }
  };

  const exportJobBundle = async (params: {
    stylePrompt: string;
    negativePrompt: string;
    seed: number;
    denoiseStrength: number;
    guidanceScale: number;
  }) => {
    if (!activeProject) {
      addToast({ type: 'warning', title: 'No Project', message: 'Please select a project first.' });
      return;
    }
    if (!activeProject.has_tileset) {
      addToast({ type: 'warning', title: 'Missing Tileset', message: 'Upload a tileset before exporting an AI job bundle.' });
      return;
    }

    try {
      setIsExportingBundle(true);
      const { blob, filename } = await api.exportJobBundle(activeProject.id, {
        style_prompt: params.stylePrompt,
        negative_prompt: params.negativePrompt,
        seed: params.seed,
        denoising_strength: params.denoiseStrength,
        guidance_scale: params.guidanceScale,
      });

      // Download file to client
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      addToast({
        type: 'success',
        title: 'Job Bundle Exported',
        message: `Saved "${filename}" for Google Colab/Kaggle execution.`,
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Export Failed',
        message: err.message || 'Could not package job bundle.',
      });
    } finally {
      setIsExportingBundle(false);
    }
  };

  const importResultBundle = async (file: File) => {
    if (!activeProject) {
      addToast({ type: 'warning', title: 'No Project', message: 'Please select a project first.' });
      return;
    }

    try {
      setIsImportingBundle(true);
      const result = await api.importResultBundle(activeProject.id, file);
      setAiJob(result);
      setHasAiScene(true);
      setActiveSceneMode('ai_enhanced');
      addToast({
        type: 'success',
        title: 'AI Results Imported',
        message: `Successfully assembled AI-enhanced scene (${result.polycount} tris).`,
      });
      return result;
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Import Failed',
        message: err.message || 'Result bundle validation failed.',
      });
      throw err;
    } finally {
      setIsImportingBundle(false);
    }
  };

  const exportDepthBundle = async (params: {
    input_source: 'original_tileset' | 'ai_enhanced_tileset';
    model_id?: string;
    normal_strength?: number;
    normal_smoothing_radius?: number;
    target_inference_size?: number;
  }) => {
    if (!activeProject) {
      addToast({ type: 'warning', title: 'No Project', message: 'Please select a project first.' });
      return;
    }

    try {
      setIsExportingDepthBundle(true);
      const { blob, filename } = await api.exportDepthBundle(activeProject.id, params);

      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      addToast({
        type: 'success',
        title: 'Depth Bundle Exported',
        message: `Saved "${filename}" for Depth Anything V2 Small Colab worker.`,
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Depth Export Failed',
        message: err.message || 'Could not export depth job bundle.',
      });
    } finally {
      setIsExportingDepthBundle(false);
    }
  };

  const importDepthBundle = async (file: File) => {
    if (!activeProject) {
      addToast({ type: 'warning', title: 'No Project', message: 'Please select a project first.' });
      return;
    }

    try {
      setIsImportingDepthBundle(true);
      const result = await api.importDepthBundle(activeProject.id, file);
      await refreshDepthStatus();
      setActiveNormalMode('learned_depth');
      setActiveSceneMode('learned_depth');
      addToast({
        type: 'success',
        title: 'Learned Depth & Normals Imported',
        message: `Successfully loaded Depth Anything V2 normals & relative depth map.`,
      });
      return result;
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Depth Import Failed',
        message: err.message || 'Depth result bundle verification failed.',
      });
      throw err;
    } finally {
      setIsImportingDepthBundle(false);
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
        activeMap,
        setActiveMap,
        selectedEntity,
        setSelectedEntity,
        selectedPropId,
        setSelectedPropId,
        normalDerivationMode,
        setNormalDerivationMode,
        showDemoRig,
        setShowDemoRig,
        currentJob,
        isGenerating,
        sceneStats,
        setSceneStats,
        activeSceneMode,
        setActiveSceneMode,
        aiJob,
        isExportingBundle,
        isImportingBundle,
        hasAiScene,
        depthStatus,
        isExportingDepthBundle,
        isImportingDepthBundle,
        activeNormalMode,
        depthStrength,
        setActiveNormalMode,
        setDepthStrength,
        propsList,
        propInstances,
        propProviders,
        previewPropId,
        setPreviewPropId,
        previewPropVariant,
        setPreviewPropVariant,
        selectedInstanceId,
        setSelectedInstanceId,
        refreshProps,
        exportDepthBundle,
        importDepthBundle,
        refreshDepthStatus,
        exportJobBundle,
        importResultBundle,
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
