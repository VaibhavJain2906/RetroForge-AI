import { useState } from 'react';
import { Play, Sparkles, Cpu, ShieldCheck, Cloud } from 'lucide-react';

interface PipelineControlProps {
  onRunBaseline: (params: { extrusionScale: number; reliefStrength: number }) => void;
  isGenerating: boolean;
}

export const PipelineControl: React.FC<PipelineControlProps> = ({ onRunBaseline, isGenerating }) => {
  const [activeTab, setActiveTab] = useState<'baseline' | 'genai'>('baseline');
  const [extrusionScale, setExtrusionScale] = useState(1.0);
  const [reliefStrength, setReliefStrength] = useState(1.2);
  const [prompt, setPrompt] = useState('16-bit retro stone, mossy dungeon, nostalgic lighting');

  return (
    <div className="w-80 bg-slate-900 rounded-xl border border-slate-800 p-4 flex flex-col space-y-4">
      <div className="flex border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab('baseline')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-lg flex items-center justify-center space-x-1.5 transition-all ${
            activeTab === 'baseline'
              ? 'bg-sky-500/20 text-sky-400 border border-sky-500/30'
              : 'text-slate-400 hover:text-white'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          <span>CPU Baseline</span>
        </button>

        <button
          onClick={() => setActiveTab('genai')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-lg flex items-center justify-center space-x-1.5 transition-all ${
            activeTab === 'genai'
              ? 'bg-purple-500/20 text-purple-400 border border-purple-500/30'
              : 'text-slate-400 hover:text-white'
          }`}
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>GenAI (Hybrid)</span>
        </button>
      </div>

      {activeTab === 'baseline' ? (
        <div className="space-y-4 text-xs">
          <div className="flex items-center space-x-1.5 text-emerald-400 bg-emerald-950/40 p-2 rounded-lg border border-emerald-900/50">
            <ShieldCheck className="w-4 h-4 flex-shrink-0" />
            <span>100% Deterministic & Local. Zero GPU required.</span>
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-slate-300">
              <span>Extrusion Scale:</span>
              <span className="font-mono text-sky-400">{extrusionScale.toFixed(1)}x</span>
            </div>
            <input
              type="range"
              min="0.5"
              max="3.0"
              step="0.1"
              value={extrusionScale}
              onChange={(e) => setExtrusionScale(parseFloat(e.target.value))}
              className="w-full accent-sky-500 bg-slate-800 h-1.5 rounded-lg appearance-none cursor-pointer"
            />
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-slate-300">
              <span>Normal Relief Strength:</span>
              <span className="font-mono text-sky-400">{reliefStrength.toFixed(1)}</span>
            </div>
            <input
              type="range"
              min="0.2"
              max="2.5"
              step="0.1"
              value={reliefStrength}
              onChange={(e) => setReliefStrength(parseFloat(e.target.value))}
              className="w-full accent-sky-500 bg-slate-800 h-1.5 rounded-lg appearance-none cursor-pointer"
            />
          </div>

          <button
            onClick={() => onRunBaseline({ extrusionScale, reliefStrength })}
            disabled={isGenerating}
            className="w-full py-2.5 bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white rounded-lg font-semibold flex items-center justify-center space-x-2 transition-all shadow-lg shadow-sky-600/20"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{isGenerating ? 'Generating...' : 'Generate 3D Baseline'}</span>
          </button>
        </div>
      ) : (
        <div className="space-y-4 text-xs">
          <div className="flex items-center space-x-1.5 text-purple-300 bg-purple-950/40 p-2 rounded-lg border border-purple-900/50">
            <Cloud className="w-4 h-4 flex-shrink-0 text-purple-400" />
            <span>Connects to Colab/Kaggle or local CUDA worker.</span>
          </div>

          <div className="space-y-1">
            <label className="text-slate-300 font-medium">Style Prompt (SD + ControlNet):</label>
            <textarea
              rows={3}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-slate-200 focus:outline-none focus:border-purple-500 resize-none font-mono text-[11px]"
            />
          </div>

          <div className="bg-slate-950/70 p-2.5 rounded-lg border border-slate-800/80 text-slate-400 space-y-1">
            <div className="flex justify-between">
              <span>Worker:</span>
              <span className="text-purple-400 font-mono">Colab REST Bridge</span>
            </div>
            <div className="flex justify-between">
              <span>Prop Generator:</span>
              <span className="text-slate-200 font-mono">TripoSR / SF3D</span>
            </div>
          </div>

          <button
            disabled={true}
            className="w-full py-2.5 bg-purple-800/50 text-purple-300 rounded-lg font-semibold flex items-center justify-center space-x-2 cursor-not-allowed border border-purple-700/50"
          >
            <Sparkles className="w-4 h-4" />
            <span>Colab Worker Bridge (Phase 3)</span>
          </button>
        </div>
      )}
    </div>
  );
};
