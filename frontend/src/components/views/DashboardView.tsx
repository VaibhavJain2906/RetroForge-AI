import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { 
  FolderPlus, 
  Layers, 
  Box, 
  Calendar, 
  ArrowRight, 
  Trash2, 
  Cpu, 
  Activity, 
  FileCode2, 
  Sparkles,
  MapPin,
  ShieldAlert
} from 'lucide-react';

interface DashboardViewProps {
  onOpenCreateProject: () => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({ onOpenCreateProject }) => {
  const { projects, activeProject, setActiveProject, setView, deleteProject, health, isLoadingProjects } = useStudio();

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-7xl mx-auto w-full">
      {/* Hero Welcome & Quick Stats */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="text-2xl font-black tracking-tight text-white">
              Studio Dashboard
            </h1>
            <span className="text-xs px-2 py-0.5 rounded-full bg-sky-950 text-sky-400 border border-sky-800/80 font-mono">
              Stage 02
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Transform classic 2D retro tilesets and game layouts into stylized 3D environments.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <Button
            variant="primary"
            onClick={onOpenCreateProject}
            icon={<FolderPlus className="w-4 h-4" />}
          >
            Create New Project
          </Button>
        </div>
      </div>

      {/* Metrics Banner */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <span className="text-xs text-slate-400 font-medium">Total Workspaces</span>
            <div className="text-2xl font-black text-white font-mono mt-0.5">
              {projects.length}
            </div>
            <span className="text-[10px] text-slate-500">Persistent SQLite registry</span>
          </div>
          <div className="w-10 h-10 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
            <Layers className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <span className="text-xs text-slate-400 font-medium">Engine Mode</span>
            <div className="text-2xl font-black text-emerald-400 font-mono mt-0.5">
              {health?.hardware?.device ? health.hardware.device.toUpperCase() : 'CPU LOCAL'}
            </div>
            <span className="text-[10px] text-slate-500">Deterministic Procedural</span>
          </div>
          <div className="w-10 h-10 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
            <Cpu className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <span className="text-xs text-slate-400 font-medium">Export Standard</span>
            <div className="text-2xl font-black text-purple-400 font-mono mt-0.5">
              GLB 2.0
            </div>
            <span className="text-[10px] text-slate-500">PBR Materials Embedded</span>
          </div>
          <div className="w-10 h-10 rounded-lg bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
            <Box className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <span className="text-xs text-slate-400 font-medium">Backend Health</span>
            <div className="text-2xl font-black text-sky-400 font-mono mt-0.5">
              {health?.status === 'healthy' ? 'CONNECTED' : 'STANDBY'}
            </div>
            <span className="text-[10px] text-slate-500">FastAPI 0.143 + Python 3.14</span>
          </div>
          <div className="w-10 h-10 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
            <Activity className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Recent Projects Section */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-200 tracking-tight flex items-center space-x-2">
            <span>Recent Level Projects</span>
            <span className="text-xs text-slate-500 font-mono">({projects.length})</span>
          </h2>
        </div>

        {isLoadingProjects ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-40 rounded-xl bg-slate-900/50 border border-slate-800 animate-pulse p-4" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          /* Empty State */
          <div className="rounded-2xl border-2 border-dashed border-slate-800 bg-slate-950/40 p-12 text-center flex flex-col items-center justify-center space-y-4">
            <div className="w-14 h-14 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-500 shadow-inner">
              <Box className="w-7 h-7" />
            </div>
            <div className="max-w-sm space-y-1">
              <h3 className="text-sm font-semibold text-slate-200">No projects found in local registry</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Initialize your first retro level project to import a 2D tileset and generate stylized 3D voxel geometry.
              </p>
            </div>
            <Button variant="primary" onClick={onOpenCreateProject} icon={<FolderPlus className="w-4 h-4" />}>
              Create First Project
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map((proj) => {
              const isSelected = activeProject?.id === proj.id;
              return (
                <div
                  key={proj.id}
                  onClick={() => setActiveProject(proj)}
                  className={`group relative bg-slate-900/90 rounded-xl border p-5 transition-all cursor-pointer flex flex-col justify-between space-y-4 hover:shadow-lg ${
                    isSelected
                      ? 'border-sky-500/60 shadow-sky-500/10 ring-1 ring-sky-500/40'
                      : 'border-slate-800/80 hover:border-slate-700'
                  }`}
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Badge variant={proj.has_tileset ? 'healthy' : 'neutral'}>
                        {proj.has_tileset ? 'Tileset Sliced' : 'Needs Assets'}
                      </Badge>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          if (confirm(`Delete project "${proj.name}"?`)) {
                            deleteProject(proj.id);
                          }
                        }}
                        className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-rose-400 transition-all rounded hover:bg-slate-800"
                        title="Delete project"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    <h3 className="text-sm font-bold text-slate-100 group-hover:text-sky-300 transition-colors truncate">
                      {proj.name}
                    </h3>

                    <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                      {proj.description || 'No description provided. Click to open studio.'}
                    </p>
                  </div>

                  <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-500 font-mono">
                    <div className="flex items-center space-x-1.5">
                      <Calendar className="w-3 h-3 text-slate-600" />
                      <span>{new Date(proj.created_at).toLocaleDateString()}</span>
                    </div>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setActiveProject(proj);
                          setView('studio');
                        }}
                        className="text-sky-400 hover:text-sky-300 flex items-center space-x-1 font-semibold transition-colors"
                      >
                        <span>Open Studio</span>
                        <ArrowRight className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Quick Launch Template Cards */}
      <div className="space-y-4 pt-4 border-t border-slate-800">
        <h2 className="text-sm font-bold text-slate-200 tracking-tight">
          Preset Architecture Benchmarks
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-col justify-between space-y-3">
            <div className="space-y-1.5">
              <span className="text-[10px] font-mono font-bold text-sky-400 bg-sky-950/80 px-2 py-0.5 rounded border border-sky-800/80">
                16x16 GRID
              </span>
              <h3 className="text-xs font-bold text-slate-200">Dungeon Crawler Core</h3>
              <p className="text-[11px] text-slate-400 leading-snug">
                Optimized for stone masonry walls, flagstone floors, doors, and dungeon chests with 2.5D height extrusion.
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                onOpenCreateProject();
              }}
              icon={<ArrowRight className="w-3 h-3" />}
            >
              Start Archetype
            </Button>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-col justify-between space-y-3">
            <div className="space-y-1.5">
              <span className="text-[10px] font-mono font-bold text-purple-400 bg-purple-950/80 px-2 py-0.5 rounded border border-purple-800/80">
                32x32 GRID
              </span>
              <h3 className="text-xs font-bold text-slate-200">Overworld Terrain RPG</h3>
              <p className="text-[11px] text-slate-400 leading-snug">
                Multi-layer elevation parsing for grass, cliffs, water channels, trees, and village rooftops.
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                onOpenCreateProject();
              }}
              icon={<ArrowRight className="w-3 h-3" />}
            >
              Start Archetype
            </Button>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-col justify-between space-y-3">
            <div className="space-y-1.5">
              <span className="text-[10px] font-mono font-bold text-emerald-400 bg-emerald-950/80 px-2 py-0.5 rounded border border-emerald-800/80">
                RESEARCH
              </span>
              <h3 className="text-xs font-bold text-slate-200">Empirical Ground Truth</h3>
              <p className="text-[11px] text-slate-400 leading-snug">
                Comparative benchmark comparing deterministic CPU Sobel normal relief against deep learned models.
              </p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setView('evaluation')}
              icon={<ArrowRight className="w-3 h-3" />}
            >
              Open Evaluation
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
