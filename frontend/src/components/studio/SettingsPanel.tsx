import React, { useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { Slider } from '../common/Slider';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { 
  Play, 
  Cpu, 
  Sparkles, 
  DownloadCloud, 
  UploadCloud, 
  Layers, 
  ShieldCheck, 
  FileCode,
  Sliders,
  Package
} from 'lucide-react';

export const SettingsPanel: React.FC = () => {
  const { runBaselineGeneration, isGenerating, activeProject } = useStudio();
  const { addToast } = useToast();

  const [mode, setMode] = useState<'baseline' | 'genai'>('baseline');
  const [extrusionScale, setExtrusionScale] = useState<number>(1.2);
  const [reliefStrength, setReliefStrength] = useState<number>(1.0);
  const [greedyMeshing, setGreedyMeshing] = useState<boolean>(true);
  const [generateNormals, setGenerateNormals] = useState<boolean>(true);

  // GenAI Job Bundle parameters
  const [stylePrompt, setStylePrompt] = useState<string>('16-bit retro stone, mossy catacomb, warm torch lighting');
  const [negativePrompt, setNegativePrompt] = useState<string>('blurry, smooth photorealistic, chromatic aberration');
  const [seed, setSeed] = useState<number>(42);
  const [denoiseStrength, setDenoiseStrength] = useState<number>(0.45);
  const [guidanceScale, setGuidanceScale] = useState<number>(7.5);

  const handleExportJobBundle = () => {
    addToast({
      type: 'info',
      title: 'Job Bundle Exported',
      message: `Created "rfjob_${Date.now()}_dungeon.zip" for Google Colab/Kaggle worker.`,
    });
  };

  const handleImportResultBundle = () => {
    addToast({
      type: 'info',
      title: 'Import Result Bundle',
      message: 'Select a completed result_bundle.zip to validate SHA-256 and unpack.',
    });
  };

  return (
    <div className="w-80 h-full bg-slate-900 border-r border-slate-800 flex flex-col z-10 select-none overflow-hidden">
      {/* Mode Switcher Tabs */}
      <div className="p-3 border-b border-slate-800 flex items-center space-x-1.5 bg-slate-950/60">
        <button
          onClick={() => setMode('baseline')}
          className={`flex-1 py-1.5 rounded-lg text-xs font-semibold flex items-center justify-center space-x-1.5 transition-all ${
            mode === 'baseline'
              ? 'bg-sky-600/20 text-sky-400 border border-sky-500/40 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          <span>CPU Baseline</span>
        </button>

        <button
          onClick={() => setMode('genai')}
          className={`flex-1 py-1.5 rounded-lg text-xs font-semibold flex items-center justify-center space-x-1.5 transition-all ${
            mode === 'genai'
              ? 'bg-purple-600/20 text-purple-400 border border-purple-500/40 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>Job Bundle (AI)</span>
        </button>
      </div>

      {/* Settings Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-5">
        {mode === 'baseline' ? (
          /* Deterministic Procedural Baseline */
          <div className="space-y-4">
            <div className="p-3 rounded-xl bg-emerald-950/30 border border-emerald-800/40 space-y-1">
              <div className="flex items-center space-x-1.5 text-emerald-400 text-xs font-bold">
                <ShieldCheck className="w-4 h-4 flex-shrink-0" />
                <span>Deterministic Local Core</span>
              </div>
              <p className="text-[10px] text-slate-300 leading-snug">
                Zero GPU or cloud required. Generates heightfield voxel meshes with Sobel gradient normals in &lt; 1s.
              </p>
            </div>

            <Slider
              label="Extrusion Height Scale"
              value={extrusionScale}
              min={0.5}
              max={3.0}
              step={0.1}
              unit="x"
              onChange={setExtrusionScale}
              description="Vertical voxel scale multiplier for wall & obstacle tiles."
            />

            <Slider
              label="Normal Micro-Relief Strength"
              value={reliefStrength}
              min={0.2}
              max={2.5}
              step={0.1}
              onChange={setReliefStrength}
              description="Sobel luminance gradient intensity for tangent-space surface relief."
            />

            <div className="pt-2 border-t border-slate-800 space-y-2.5">
              <label className="flex items-center justify-between text-xs text-slate-300 cursor-pointer">
                <span>Internal Hidden-Face Culling</span>
                <input
                  type="checkbox"
                  checked={greedyMeshing}
                  onChange={(e) => setGreedyMeshing(e.target.checked)}
                  className="rounded bg-slate-950 border-slate-700 text-sky-500 focus:ring-0 w-4 h-4"
                />
              </label>

              <label className="flex items-center justify-between text-xs text-slate-300 cursor-pointer">
                <span>Tangent-Space Normal Map</span>
                <input
                  type="checkbox"
                  checked={generateNormals}
                  onChange={(e) => setGenerateNormals(e.target.checked)}
                  className="rounded bg-slate-950 border-slate-700 text-sky-500 focus:ring-0 w-4 h-4"
                />
              </label>
            </div>

            <Button
              variant="primary"
              onClick={() => runBaselineGeneration({ extrusionScale, reliefStrength, generateNormals, greedyMeshing })}
              isLoading={isGenerating}
              className="w-full mt-4"
              icon={<Play className="w-4 h-4 fill-current" />}
            >
              {isGenerating ? 'Synthesizing Geometry...' : 'Generate 3D Baseline'}
            </Button>
          </div>
        ) : (
          /* Portable GenAI Job Bundle Mode */
          <div className="space-y-4">
            <div className="p-3 rounded-xl bg-purple-950/30 border border-purple-800/40 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-purple-400 text-xs font-bold flex items-center space-x-1.5">
                  <Package className="w-4 h-4" />
                  <span>Portable Job Bundle</span>
                </span>
                <Badge variant="planned">Phase 3</Badge>
              </div>
              <p className="text-[10px] text-slate-300 leading-snug">
                Export an authenticated inference bundle for Google Colab/Kaggle. Eliminates fragile reverse tunnels.
              </p>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Style Prompt (ControlNet Tile):
              </label>
              <textarea
                rows={2}
                value={stylePrompt}
                onChange={(e) => setStylePrompt(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none focus:border-purple-500 resize-none font-mono text-[11px]"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Negative Prompt:
              </label>
              <textarea
                rows={1}
                value={negativePrompt}
                onChange={(e) => setNegativePrompt(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-slate-400 focus:outline-none focus:border-purple-500 resize-none font-mono text-[11px]"
              />
            </div>

            <Slider
              label="Denoise Strength"
              value={denoiseStrength}
              min={0.1}
              max={0.8}
              step={0.05}
              onChange={setDenoiseStrength}
              description="Low values preserve original pixel art; high values inject continuous detail."
            />

            <Slider
              label="Guidance Scale (CFG)"
              value={guidanceScale}
              min={3.0}
              max={15.0}
              step={0.5}
              onChange={setGuidanceScale}
            />

            <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
              <span>RNG Seed:</span>
              <input
                type="number"
                value={seed}
                onChange={(e) => setSeed(parseInt(e.target.value) || 0)}
                className="w-20 bg-slate-950 border border-slate-800 rounded px-2 py-1 text-right font-mono text-purple-400 focus:outline-none"
              />
            </div>

            <div className="pt-2 border-t border-slate-800 space-y-2">
              <Button
                variant="accent"
                onClick={handleExportJobBundle}
                className="w-full"
                icon={<DownloadCloud className="w-4 h-4" />}
              >
                Export .rfjob.zip Bundle
              </Button>

              <Button
                variant="secondary"
                onClick={handleImportResultBundle}
                className="w-full"
                icon={<UploadCloud className="w-4 h-4" />}
              >
                Import Result Bundle
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* Footer Info */}
      <div className="p-3 border-t border-slate-800 bg-slate-950/60 text-[10px] text-slate-500 font-mono flex justify-between">
        <span>Target: {activeProject?.name || 'No Project'}</span>
        <span>Format: GLTF 2.0</span>
      </div>
    </div>
  );
};
