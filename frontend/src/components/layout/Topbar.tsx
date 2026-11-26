import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { Badge } from '../common/Badge';
import { Button } from '../common/Button';
import { 
  FolderPlus, 
  Activity, 
  Cpu, 
  ChevronRight, 
  Layers, 
  Database,
  ExternalLink
} from 'lucide-react';

interface TopbarProps {
  onOpenCreateProject: () => void;
}

export const Topbar: React.FC<TopbarProps> = ({ onOpenCreateProject }) => {
  const { view, projects, activeProject, setActiveProject, health } = useStudio();

  const viewTitles: Record<string, string> = {
    dashboard: 'Projects & Telemetry Overview',
    importer: '2D Pixel Art & Map Ingestion',
    studio: '3D Generation & Asset Studio',
    evaluation: 'Scientific Fidelity & Comparative Benchmark',
    export: 'Multi-Engine GLB Export Manager',
    settings: 'Environment & Tool Configuration',
  };

  return (
    <header className="h-14 border-b border-slate-800 bg-slate-900/90 backdrop-blur px-6 flex items-center justify-between z-20 select-none">
      {/* Left: Breadcrumbs & View Name */}
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-1.5 text-xs text-slate-400">
          <span className="font-semibold text-slate-200">RetroForge</span>
          <ChevronRight className="w-3.5 h-3.5 text-slate-600" />
          <span className="text-sky-400 font-medium capitalize">{view}</span>
        </div>
        <div className="hidden lg:block w-px h-4 bg-slate-800" />
        <h2 className="hidden lg:block text-xs font-medium text-slate-400">
          {viewTitles[view]}
        </h2>
      </div>

      {/* Center/Right: Project Switcher & Status Badges */}
      <div className="flex items-center space-x-3">
        {/* Project Selector */}
        <div className="flex items-center space-x-2 bg-slate-950 px-2.5 py-1 rounded-lg border border-slate-800">
          <Layers className="w-3.5 h-3.5 text-sky-400" />
          <select
            value={activeProject?.id || ''}
            onChange={(e) => {
              const selected = projects.find((p) => p.id === e.target.value);
              if (selected) setActiveProject(selected);
            }}
            className="bg-transparent text-xs text-slate-200 font-medium focus:outline-none cursor-pointer max-w-[140px] truncate"
          >
            {projects.length === 0 ? (
              <option value="">No Active Project</option>
            ) : (
              projects.map((p) => (
                <option key={p.id} value={p.id} className="bg-slate-900 text-slate-200">
                  {p.name}
                </option>
              ))
            )}
          </select>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={onOpenCreateProject}
          icon={<FolderPlus className="w-3.5 h-3.5 text-sky-400" />}
        >
          New Project
        </Button>

        {/* Backend health status badge */}
        <div className="hidden sm:flex items-center space-x-1.5 bg-slate-950 px-2.5 py-1 rounded-lg border border-slate-800">
          <Activity className={`w-3.5 h-3.5 ${health?.status === 'healthy' ? 'text-emerald-400' : 'text-amber-400'}`} />
          <span className="text-[11px] text-slate-400 font-mono">Backend:</span>
          <span className={`text-[11px] font-mono font-bold ${health?.status === 'healthy' ? 'text-emerald-400' : 'text-amber-400'}`}>
            {health?.status ? health.status.toUpperCase() : 'OFFLINE'}
          </span>
        </div>

        {/* Hardware Mode pill */}
        <div className="hidden md:flex items-center space-x-1.5 bg-slate-950 px-2.5 py-1 rounded-lg border border-slate-800">
          <Cpu className="w-3.5 h-3.5 text-sky-400" />
          <span className="text-[11px] text-slate-400 font-mono">Device:</span>
          <span className="text-[11px] font-mono font-bold text-sky-400">
            {health?.hardware?.device ? health.hardware.device.toUpperCase() : 'CPU'}
          </span>
        </div>
      </div>
    </header>
  );
};
