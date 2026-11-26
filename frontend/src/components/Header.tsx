import { Box, Cpu, Activity } from 'lucide-react';

interface HeaderProps {
  systemStatus: {
    status: string;
    version: string;
    hardware?: {
      device: string;
      cuda_available: boolean;
      python_version: string;
    };
  } | null;
}

export const Header: React.FC<HeaderProps> = ({ systemStatus }) => {
  return (
    <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur px-6 py-4 flex items-center justify-between sticky top-0 z-50">
      <div className="flex items-center space-x-3">
        <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sky-500 via-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-sky-500/20">
          <Box className="w-6 h-6 text-white" />
        </div>
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-sky-400 to-purple-400 bg-clip-text text-transparent">
              RetroForge AI
            </h1>
            <span className="text-xs px-2 py-0.5 rounded-full bg-sky-950 text-sky-400 border border-sky-800 font-mono">
              v1.0-foundation
            </span>
          </div>
          <p className="text-xs text-slate-400">
            GenAI-Driven 3D Asset Generation for Retro Game Environments
          </p>
        </div>
      </div>

      <div className="flex items-center space-x-4">
        <div className="flex items-center space-x-2 text-xs bg-slate-800/80 px-3 py-1.5 rounded-md border border-slate-700/60 font-mono">
          <Activity className="w-3.5 h-3.5 text-emerald-400" />
          <span className="text-slate-300">Backend:</span>
          <span className="text-emerald-400 font-semibold">
            {systemStatus ? systemStatus.status.toUpperCase() : 'CONNECTING...'}
          </span>
        </div>

        <div className="flex items-center space-x-2 text-xs bg-slate-800/80 px-3 py-1.5 rounded-md border border-slate-700/60 font-mono">
          <Cpu className="w-3.5 h-3.5 text-sky-400" />
          <span className="text-slate-300">Device:</span>
          <span className="text-sky-400 font-semibold">
            {systemStatus?.hardware?.device.toUpperCase() ?? 'CPU (BASELINE)'}
          </span>
        </div>

        <div className="text-xs text-slate-500 hidden md:block">
          Dr. Pranshu Mandal / Vaibhav Jain (500123594)
        </div>
      </div>
    </header>
  );
};
