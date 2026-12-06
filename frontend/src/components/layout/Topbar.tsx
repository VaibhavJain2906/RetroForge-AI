import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { StudioView } from '../../types';
import { RetroForgeMark } from '../common/RetroForgeMark';
import { Button } from '../common/Button';
import {
  FolderPlus,
  Settings,
  Download,
  Upload,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';

interface TopbarProps {
  onOpenCreateProject: () => void;
  onOpenSettings: () => void;
}

export const Topbar: React.FC<TopbarProps> = ({ onOpenCreateProject, onOpenSettings }) => {
  const { view, setView, projects, activeProject, setActiveProject, health } = useStudio();

  const primaryNav: { id: StudioView; label: string; isActive: boolean }[] = [
    { id: 'dashboard', label: 'Projects', isActive: view === 'dashboard' },
    { id: 'studio', label: 'Studio', isActive: view === 'studio' || view === 'importer' || view === 'export' },
    { id: 'evaluation', label: 'Research', isActive: view === 'evaluation' },
  ];

  const isHealthy = health?.status === 'healthy';

  return (
    <header className="h-12 border-b border-[#323633] bg-[#232624] px-3 sm:px-4 flex items-center justify-between gap-2 z-20 select-none flex-shrink-0">
      {/* Left: Brand mark + Primary navigation */}
      <div className="flex items-center gap-3 sm:gap-5 min-w-0">
        <button
          type="button"
          onClick={() => setView('dashboard')}
          className="flex items-center gap-2 text-left rounded px-1 py-0.5 hover:bg-[#2C302D] transition-colors flex-shrink-0"
          aria-label="RetroForge AI Projects"
        >
          <RetroForgeMark size={20} />
          <span className="text-[14px] font-semibold tracking-tight text-[#E9E6DF] hidden sm:inline">
            RetroForge AI
          </span>
        </button>

        <nav aria-label="Primary navigation" className="flex items-center gap-1">
          {primaryNav.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setView(item.id)}
              aria-current={item.isActive ? 'page' : undefined}
              className={`px-2.5 py-1.5 rounded text-[13px] font-medium transition-colors min-h-[32px] ${
                item.isActive
                  ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D]/60 border border-transparent'
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Right: Active project + contextual actions + backend status + settings */}
      <div className="flex items-center gap-1.5 sm:gap-2 min-w-0">
        <div className="hidden md:flex items-center bg-[#171918] border border-[#323633] rounded px-2 h-8 max-w-[200px]">
          <label htmlFor="topbar-project-select" className="sr-only">
            Active project
          </label>
          <select
            id="topbar-project-select"
            aria-label="Active project"
            value={activeProject?.id || ''}
            onChange={(e) => {
              const selected = projects.find((p) => p.id === e.target.value);
              if (selected) setActiveProject(selected);
            }}
            className="bg-transparent text-xs text-[#E9E6DF] font-medium focus:outline-none cursor-pointer w-full truncate"
          >
            {projects.length === 0 ? (
              <option value="" className="bg-[#232624]">No projects</option>
            ) : (
              projects.map((p) => (
                <option key={p.id} value={p.id} className="bg-[#232624] text-[#E9E6DF]">
                  {p.name}
                </option>
              ))
            )}
          </select>
        </div>

        {(view === 'studio' || view === 'importer' || view === 'export') && (
          <div className="hidden sm:flex items-center gap-1">
            <Button
              variant={view === 'importer' ? 'primary' : 'secondary'}
              size="sm"
              onClick={() => setView('importer')}
              icon={<Upload className="w-3.5 h-3.5" />}
            >
              <span className="hidden lg:inline">Import</span>
            </Button>
            <Button
              variant={view === 'export' ? 'primary' : 'secondary'}
              size="sm"
              onClick={() => setView('export')}
              icon={<Download className="w-3.5 h-3.5" />}
            >
              <span className="hidden lg:inline">Export GLB</span>
            </Button>
          </div>
        )}

        {view !== 'dashboard' && (
          <Button
            variant="secondary"
            size="sm"
            onClick={onOpenCreateProject}
            icon={<FolderPlus className="w-3.5 h-3.5 text-[#D6A76A]" />}
            aria-label="New project"
          >
            <span className="hidden lg:inline">New project</span>
          </Button>
        )}

        <div
          className="hidden xl:flex items-center gap-1.5 px-2 h-8 rounded border border-[#323633] bg-[#171918] text-xs font-mono"
          title={isHealthy ? 'Backend healthy' : 'Backend offline'}
        >
          {isHealthy ? (
            <CheckCircle2 className="w-3.5 h-3.5 text-[#789580]" aria-hidden="true" />
          ) : (
            <AlertTriangle className="w-3.5 h-3.5 text-[#D9A05B]" aria-hidden="true" />
          )}
          <span className={isHealthy ? 'text-[#98B4A0]' : 'text-[#D9A05B]'}>
            {isHealthy ? 'Connected' : 'Offline'}
          </span>
        </div>

        <button
          type="button"
          onClick={onOpenSettings}
          aria-label="Application settings"
          title="Settings"
          className="p-1.5 min-w-[32px] min-h-[32px] rounded border border-[#323633] bg-[#171918] text-[#A8A49B] hover:text-[#E9E6DF] hover:border-[#4A504C] flex items-center justify-center transition-colors"
        >
          <Settings className="w-4 h-4" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
};
