import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { CheckCircle2, AlertTriangle, History, Loader2 } from 'lucide-react';

interface StatusBarProps {
  onOpenJobHistory: () => void;
}

export const StatusBar: React.FC<StatusBarProps> = ({ onOpenJobHistory }) => {
  const { activeProject, health, isGenerating, currentJob } = useStudio();
  const isHealthy = health?.status === 'healthy';
  const device = health?.hardware?.device ? health.hardware.device.toUpperCase() : null;

  return (
    <footer className="h-7 border-t border-[#323633] bg-[#232624] px-3 sm:px-4 flex items-center justify-between text-xs font-mono text-[#A8A49B] select-none z-20 flex-shrink-0 gap-3">
      {/* Left: Backend connection & current job */}
      <div className="flex items-center gap-3 sm:gap-4 min-w-0">
        <div className="flex items-center gap-1.5 flex-shrink-0">
          {isHealthy ? (
            <CheckCircle2 className="w-3.5 h-3.5 text-[#789580]" aria-hidden="true" />
          ) : (
            <AlertTriangle className="w-3.5 h-3.5 text-[#D9A05B]" aria-hidden="true" />
          )}
          <span className={isHealthy ? 'text-[#E9E6DF]' : 'text-[#D9A05B]'}>
            {isHealthy ? `Backend connected${device ? ` (${device})` : ''}` : 'Backend offline'}
          </span>
        </div>

        {isGenerating && (
          <div className="flex items-center gap-1.5 text-[#D6A76A] min-w-0">
            <Loader2 className="w-3 h-3 animate-spin flex-shrink-0" aria-hidden="true" />
            <span className="truncate">{currentJob?.stage || 'Generating terrain...'}</span>
          </div>
        )}
      </div>

      {/* Center: Active project */}
      <div className="hidden sm:flex items-center gap-1.5 min-w-0">
        <span className="text-[#848078]">Project:</span>
        <span className="text-[#E9E6DF] truncate max-w-[240px]">
          {activeProject ? activeProject.name : 'None'}
        </span>
      </div>

      {/* Right: Job history drawer trigger */}
      <button
        type="button"
        onClick={onOpenJobHistory}
        aria-label="Open job history"
        className="flex items-center gap-1.5 px-2 py-0.5 rounded hover:bg-[#2C302D] text-[#E9E6DF] transition-colors flex-shrink-0"
      >
        <History className="w-3.5 h-3.5 text-[#D6A76A]" aria-hidden="true" />
        <span>Job history</span>
      </button>
    </footer>
  );
};
