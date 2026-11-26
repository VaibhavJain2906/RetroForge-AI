import React, { useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { 
  Settings as SettingsIcon, 
  Server, 
  Sliders, 
  Keyboard, 
  GraduationCap, 
  Check, 
  ExternalLink 
} from 'lucide-react';

export const SettingsView: React.FC = () => {
  const { health, refreshProjects } = useStudio();
  const { addToast } = useToast();

  const [apiUrl, setApiUrl] = useState<string>('http://127.0.0.1:8000');
  const [renderQuality, setRenderQuality] = useState<'high' | 'medium' | 'low'>('high');
  const [targetFps, setTargetFps] = useState<number>(60);

  const handleTestConnection = async () => {
    try {
      await refreshProjects();
      addToast({
        type: 'success',
        title: 'Backend Reached',
        message: 'FastAPI server responded with healthy status.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Connection Failed',
        message: 'Could not connect to FastAPI endpoint.',
      });
    }
  };

  const shortcuts = [
    { key: 'O', action: 'Toggle Viewport Orbit Rotation' },
    { key: 'W', action: 'Toggle Wireframe Shader' },
    { key: 'G', action: 'Toggle Ground Coordinate Grid' },
    { key: '1', action: 'Switch to Isometric Camera' },
    { key: '2', action: 'Switch to Top-down Orthographic Camera' },
    { key: 'Space', action: 'Trigger Baseline 3D Synthesis' },
    { key: 'Esc', action: 'Close Modal or Cancel Dialog' },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-5xl mx-auto w-full">
      {/* Header */}
      <div className="pb-4 border-b border-slate-800">
        <h1 className="text-xl font-black text-white tracking-tight">
          Application &amp; Studio Settings
        </h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Configure backend API bindings, 3D viewport rendering parameters, and keyboard controls.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Backend & Hardware Telemetry */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center space-x-2 border-b border-slate-800 pb-3">
            <Server className="w-4 h-4 text-sky-400" />
            <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
              Backend Service Binding
            </h2>
          </div>

          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                FastAPI Host Endpoint:
              </label>
              <div className="flex space-x-2">
                <input
                  type="text"
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                  className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-sky-500"
                />
                <Button variant="secondary" size="sm" onClick={handleTestConnection}>
                  Test Probe
                </Button>
              </div>
            </div>

            <div className="bg-slate-950 p-3 rounded-xl border border-slate-800 text-[11px] font-mono space-y-1.5 text-slate-400">
              <div className="flex justify-between">
                <span>FastAPI Status:</span>
                <span className={health?.status === 'healthy' ? 'text-emerald-400 font-bold' : 'text-rose-400'}>
                  {health?.status ? health.status.toUpperCase() : 'OFFLINE'}
                </span>
              </div>
              <div className="flex justify-between">
                <span>Host Python:</span>
                <span className="text-slate-200">{health?.hardware?.python_version || '3.14.7'}</span>
              </div>
              <div className="flex justify-between">
                <span>Acceleration Device:</span>
                <span className="text-sky-400 font-bold">{health?.hardware?.device.toUpperCase() || 'CPU'}</span>
              </div>
            </div>
          </div>
        </div>

        {/* 3D Graphics Preferences */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center space-x-2 border-b border-slate-800 pb-3">
            <Sliders className="w-4 h-4 text-purple-400" />
            <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
              3D Viewport Performance
            </h2>
          </div>

          <div className="space-y-4 text-xs">
            <div>
              <label className="block text-slate-300 font-medium mb-1.5">
                Shader &amp; Shadow Fidelity:
              </label>
              <div className="grid grid-cols-3 gap-2">
                {(['high', 'medium', 'low'] as const).map((q) => (
                  <button
                    key={q}
                    onClick={() => setRenderQuality(q)}
                    className={`py-1.5 rounded-lg border font-mono text-xs capitalize transition-all ${
                      renderQuality === q
                        ? 'bg-purple-600/20 border-purple-500/50 text-purple-300 font-bold'
                        : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
                    }`}
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-slate-300 font-medium mb-1.5">
                Target Frame Rate Cap:
              </label>
              <div className="flex items-center space-x-2">
                {[30, 60, 120].map((fps) => (
                  <button
                    key={fps}
                    onClick={() => setTargetFps(fps)}
                    className={`px-3 py-1 rounded-lg border font-mono text-xs transition-all ${
                      targetFps === fps
                        ? 'bg-sky-600/20 border-sky-500/50 text-sky-300 font-bold'
                        : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
                    }`}
                  >
                    {fps} FPS
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Keyboard Navigation Shortcuts */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
        <div className="flex items-center space-x-2 border-b border-slate-800 pb-3">
          <Keyboard className="w-4 h-4 text-sky-400" />
          <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
            Studio Keyboard Shortcuts
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {shortcuts.map((s) => (
            <div
              key={s.key}
              className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 flex items-center justify-between text-xs"
            >
              <span className="text-slate-400 text-[11px]">{s.action}</span>
              <kbd className="px-2 py-0.5 rounded bg-slate-900 border border-slate-700 font-mono text-[10px] text-sky-400 font-bold">
                {s.key}
              </kbd>
            </div>
          ))}
        </div>
      </div>

      {/* Academic Citation & Project Context */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 space-y-3">
        <div className="flex items-center space-x-2 text-slate-400 text-xs font-bold uppercase tracking-wider">
          <GraduationCap className="w-4 h-4 text-purple-400" />
          <span>Academic Project Metadata</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs text-slate-400 pt-2 border-t border-slate-800">
          <div>
            <span className="block text-slate-500 font-mono text-[10px]">CANDIDATE:</span>
            <span className="font-bold text-slate-200">Vaibhav Jain (SAP ID: 500123594)</span>
            <span className="block text-slate-400">B.Tech CSE - Data Science, Batch 5</span>
          </div>

          <div>
            <span className="block text-slate-500 font-mono text-[10px]">PROJECT GUIDE &amp; COURSE:</span>
            <span className="font-bold text-slate-200">Dr. Pranshu Mandal</span>
            <span className="block text-slate-400">CSDS4004P - Generative Artificial Intelligence (2026–2027)</span>
          </div>
        </div>
      </div>
    </div>
  );
};
