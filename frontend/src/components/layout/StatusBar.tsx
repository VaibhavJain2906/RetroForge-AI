import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { Terminal, ShieldCheck, Box, HardDrive, Wifi } from 'lucide-react';

export const StatusBar: React.FC = () => {
  const { activeProject, health, isGenerating, currentJob } = useStudio();

  return (
    <footer className="h-7 border-t border-slate-800/80 bg-slate-950 px-4 flex items-center justify-between text-[11px] font-mono text-slate-400 select-none z-20">
      <div className="flex items-center space-x-4">
        <div className="flex items-center space-x-1.5">
          <span className="w-2 h-2 rounded-full bg-emerald-400" />
          <span className="text-slate-300">RetroForge Engine: Ready</span>
        </div>

        {isGenerating && (
          <div className="flex items-center space-x-1.5 text-amber-400 animate-pulse">
            <span className="w-2 h-2 rounded-full bg-amber-400" />
            <span>Job: {currentJob?.stage || 'Synthesizing Geometry...'}</span>
          </div>
        )}

        <div className="hidden md:flex items-center space-x-1 text-slate-500">
          <span>Active Project:</span>
          <span className="text-slate-300">{activeProject ? activeProject.name : 'None'}</span>
        </div>
      </div>

      <div className="flex items-center space-x-4 text-slate-500">
        <div className="hidden sm:flex items-center space-x-1">
          <Box className="w-3 h-3 text-sky-400" />
          <span>WebGL 2.0 (Three.js 0.187)</span>
        </div>

        <div className="flex items-center space-x-1">
          <ShieldCheck className="w-3 h-3 text-emerald-400" />
          <span>Deterministic Local Core</span>
        </div>
      </div>
    </footer>
  );
};
