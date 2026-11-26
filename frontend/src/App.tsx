import { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { Viewport3D } from './components/Viewport3D';
import { TileInspector } from './components/TileInspector';
import { PipelineControl } from './components/PipelineControl';
import { MetricsPanel } from './components/MetricsPanel';
import { api } from './services/api';
import { Project } from './types';

export default function App() {
  const [systemStatus, setSystemStatus] = useState<any>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [currentProject, setCurrentProject] = useState<Project | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [glbUrl, setGlbUrl] = useState<string | null>(null);

  const [metrics, setMetrics] = useState({
    layout_iou: 1.0,
    ssim_texture_fidelity: 0.884,
    ciede2000_palette_distance: 2.85,
    polycount: 1200,
    generation_time_seconds: 0.42,
  });

  useEffect(() => {
    // Fetch initial health and projects
    api.getHealth()
      .then(setSystemStatus)
      .catch((err) => console.error('Health check failed:', err));

    api.getProjects()
      .then((data) => {
        setProjects(data);
        if (data.length > 0) {
          setCurrentProject(data[0]);
        }
      })
      .catch((err) => console.error('Failed to load projects:', err));
  }, []);

  const handleRunBaseline = async (params: { extrusionScale: number; reliefStrength: number }) => {
    setIsGenerating(true);
    try {
      let projId = currentProject?.id;
      if (!projId) {
        // Auto-create a demo project if none exists
        const newProj = await api.createProject('Dungeon Level 1', 'Auto-created demo level');
        setCurrentProject(newProj);
        projId = newProj.id;
      }

      const job = await api.triggerBaseline(projId, {
        extrusion_scale: params.extrusionScale,
        relief_strength: params.reliefStrength,
      });

      // Poll job status
      const pollInterval = setInterval(async () => {
        try {
          const status = await api.getJobStatus(projId, job.id);
          if (status.status === 'completed') {
            clearInterval(pollInterval);
            setIsGenerating(false);
            setGlbUrl(status.glb_url || null);
            // Fetch evaluation metrics
            const evalData = await api.getEvaluation(projId);
            if (evalData && evalData.metrics) {
              setMetrics(evalData.metrics);
            }
          } else if (status.status === 'failed') {
            clearInterval(pollInterval);
            setIsGenerating(false);
            alert(`Generation failed: ${status.error_message}`);
          }
        } catch (e) {
          clearInterval(pollInterval);
          setIsGenerating(false);
        }
      }, 500);
    } catch (e) {
      setIsGenerating(false);
      console.error(e);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-slate-950 text-slate-100 overflow-hidden font-sans">
      <Header systemStatus={systemStatus} />

      <main className="flex-1 flex p-4 gap-4 overflow-hidden">
        {/* Left side: 2D tile inspector */}
        <TileInspector />

        {/* Center: 3D WebGL Viewport + Metrics */}
        <div className="flex-1 flex flex-col gap-4 overflow-hidden">
          <Viewport3D glbUrl={glbUrl} isGenerating={isGenerating} />
          <MetricsPanel metrics={metrics} />
        </div>

        {/* Right side: Pipeline configuration */}
        <PipelineControl onRunBaseline={handleRunBaseline} isGenerating={isGenerating} />
      </main>
    </div>
  );
}
