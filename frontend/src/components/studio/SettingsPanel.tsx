import React, { useState, useRef, useEffect } from 'react';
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
  Package,
  CheckCircle2,
  AlertTriangle,
  Info,
  Compass,
  Box
} from 'lucide-react';
import { PropsPanel } from './PropsPanel';

export const SettingsPanel: React.FC = () => {
  const { 
    runBaselineGeneration, 
    isGenerating, 
    activeProject,
    exportJobBundle,
    importResultBundle,
    isExportingBundle,
    isImportingBundle,
    aiJob,
    activeSceneMode,
    setActiveSceneMode,
    hasAiScene,
    depthStatus,
    isExportingDepthBundle,
    isImportingDepthBundle,
    activeNormalMode,
    setActiveNormalMode,
    exportDepthBundle,
    importDepthBundle
  } = useStudio();
  const { addToast } = useToast();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const depthFileInputRef = useRef<HTMLInputElement | null>(null);

  const [mode, setMode] = useState<'baseline' | 'genai' | 'depth' | 'props'>('baseline');
  const [extrusionScale, setExtrusionScale] = useState<number>(1.2);
  const [reliefStrength, setReliefStrength] = useState<number>(1.0);
  const [greedyMeshing, setGreedyMeshing] = useState<boolean>(true);
  const [generateNormals, setGenerateNormals] = useState<boolean>(true);

  // GenAI Job Bundle parameters
  const [stylePrompt, setStylePrompt] = useState<string>('16-bit retro stone, mossy catacomb, warm torch lighting');
  const [negativePrompt, setNegativePrompt] = useState<string>('blurry, smooth photorealistic, chromatic aberration, noise');
  const [seed, setSeed] = useState<number>(42);
  const [denoiseStrength, setDenoiseStrength] = useState<number>(0.40);
  const [guidanceScale, setGuidanceScale] = useState<number>(7.5);

  // Depth & Normal Derivation parameters
  const [depthInputSource, setDepthInputSource] = useState<'original_tileset' | 'ai_enhanced_tileset'>('original_tileset');
  const [depthNormalStrength, setDepthNormalStrength] = useState<number>(1.5);
  const [depthSmoothingRadius, setDepthSmoothingRadius] = useState<number>(0.5);

  const handleExport = async () => {
    await exportJobBundle({
      stylePrompt,
      negativePrompt,
      seed,
      denoiseStrength,
      guidanceScale,
    });
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await importResultBundle(file);
    } catch {
      // Toast already shown
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleExportDepth = async () => {
    await exportDepthBundle({
      input_source: depthInputSource,
      normal_strength: depthNormalStrength,
      normal_smoothing_radius: depthSmoothingRadius,
      target_inference_size: 518
    });
  };

  const handleDepthFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await importDepthBundle(file);
    } catch {
      // Toast already shown
    } finally {
      if (depthFileInputRef.current) depthFileInputRef.current.value = '';
    }
  };

  return (
    <div className="w-80 h-full bg-slate-900 border-r border-slate-800 flex flex-col z-10 select-none overflow-hidden">
      {/* Mode Switcher Tabs */}
      <div className="p-2 border-b border-slate-800 flex items-center space-x-1 bg-slate-950/60">
        <button
          onClick={() => setMode('baseline')}
          className={`flex-1 py-1.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-1 transition-all ${
            mode === 'baseline'
              ? 'bg-sky-600/20 text-sky-400 border border-sky-500/40 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Cpu className="w-3 h-3" />
          <span>Baseline</span>
        </button>

        <button
          onClick={() => setMode('genai')}
          className={`flex-1 py-1.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-1 transition-all ${
            mode === 'genai'
              ? 'bg-purple-600/20 text-purple-400 border border-purple-500/40 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Sparkles className="w-3 h-3" />
          <span>Diffusion</span>
        </button>

        <button
          onClick={() => setMode('depth')}
          className={`flex-1 py-1.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-1 transition-all ${
            mode === 'depth'
              ? 'bg-amber-600/20 text-amber-400 border border-amber-500/40 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Compass className="w-3 h-3" />
          <span>Depth</span>
        </button>

        <button
          onClick={() => setMode('props')}
          className={`flex-1 py-1.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-1 transition-all ${
            mode === 'props'
              ? 'bg-cyan-600/20 text-cyan-400 border border-cyan-500/40 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Box className="w-3 h-3" />
          <span>Props</span>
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
        ) : mode === 'genai' ? (
          /* Portable GenAI Job Bundle Mode */
          <div className="space-y-4">
            <div className="p-3 rounded-xl bg-purple-950/30 border border-purple-800/40 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-purple-400 text-xs font-bold flex items-center space-x-1.5">
                  <Package className="w-4 h-4" />
                  <span>Portable Job Bundle</span>
                </span>
                <Badge variant="implemented">Stage 05</Badge>
              </div>
              <p className="text-[10px] text-slate-300 leading-snug">
                Export a self-contained inference bundle for Google Colab/Kaggle GPU. Zero tunnels or paid APIs.
              </p>

              {/* Hardware Provider Status */}
              <div className="pt-1.5 space-y-1 border-t border-purple-900/40 text-[10px]">
                <div className="flex items-center justify-between text-slate-300">
                  <span className="flex items-center space-x-1">
                    <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                    <span>Colab T4 Worker:</span>
                  </span>
                  <span className="text-emerald-400 font-semibold">Available</span>
                </div>
                <div className="flex items-center justify-between text-slate-400">
                  <span className="flex items-center space-x-1">
                    <AlertTriangle className="w-3 h-3 text-amber-400" />
                    <span>Local CUDA GPU:</span>
                  </span>
                  <span className="text-amber-400/80">Unavailable (CPU host)</span>
                </div>
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Style Prompt (Stable Diffusion v1.5):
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
              description="Low values (<=0.40) preserve original tile boundaries; high values hallucinate continuous details."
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

            {hasAiScene && (
              <div className="p-2.5 rounded-lg bg-purple-950/40 border border-purple-700/50 space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-purple-300 font-semibold flex items-center space-x-1">
                    <Sparkles className="w-3.5 h-3.5 text-purple-400" />
                    <span>AI Texture Loaded</span>
                  </span>
                  <Badge variant="implemented">GLTF Ready</Badge>
                </div>
                <div className="text-[10px] text-slate-400 space-y-0.5 font-mono">
                  <div>Model: {aiJob?.model_id || 'runwayml/stable-diffusion-v1-5'}</div>
                  {aiJob?.inference_time_seconds && (
                    <div>Inference: {aiJob.inference_time_seconds}s</div>
                  )}
                </div>
                <button
                  onClick={() => setActiveSceneMode(activeSceneMode === 'baseline' ? 'ai_enhanced' : 'baseline')}
                  className="w-full mt-1.5 py-1 text-xs rounded bg-purple-600/30 hover:bg-purple-600/50 text-purple-200 border border-purple-500/40 font-medium transition-colors"
                >
                  Viewing: {activeSceneMode === 'ai_enhanced' ? 'AI-Enhanced Scene' : 'Procedural Baseline'} (Click to Toggle)
                </button>
              </div>
            )}

            <div className="pt-2 border-t border-slate-800 space-y-2">
              <Button
                variant="accent"
                onClick={handleExport}
                isLoading={isExportingBundle}
                className="w-full"
                icon={<DownloadCloud className="w-4 h-4" />}
              >
                {isExportingBundle ? 'Exporting Bundle...' : 'Export .rfjob.zip Bundle'}
              </Button>

              <input
                type="file"
                ref={fileInputRef}
                accept=".zip"
                onChange={handleFileChange}
                className="hidden"
              />

              <Button
                variant="secondary"
                onClick={() => fileInputRef.current?.click()}
                isLoading={isImportingBundle}
                className="w-full"
                icon={<UploadCloud className="w-4 h-4" />}
              >
                {isImportingBundle ? 'Validating & Importing...' : 'Import Result Bundle (.zip)'}
              </Button>
            </div>
          </div>
        ) : mode === 'depth' ? (
          /* Learned Relative Depth & Tangent Normals */
          <div className="space-y-4">
            <div className="p-3 rounded-xl bg-amber-950/30 border border-amber-800/40 space-y-1">
              <div className="flex items-center space-x-1.5 text-amber-400 text-xs font-bold">
                <Compass className="w-4 h-4 flex-shrink-0" />
                <span>Depth Anything V2 Small</span>
              </div>
              <p className="text-[10px] text-slate-300 leading-snug">
                Pretrained relative-depth estimation &amp; central finite difference tangent normal maps (glTF 2.0 PBR standard).
              </p>
            </div>

            {/* Input Texture Source Selection */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300 block">Input Texture Source</label>
              <div className="grid grid-cols-2 gap-1.5 bg-slate-950 p-1 rounded-lg border border-slate-800">
                <button
                  type="button"
                  onClick={() => setDepthInputSource('original_tileset')}
                  className={`py-1 text-center rounded text-[11px] font-medium transition-colors ${
                    depthInputSource === 'original_tileset'
                      ? 'bg-amber-600/30 text-amber-300 border border-amber-500/40'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Original Tileset
                </button>
                <button
                  type="button"
                  onClick={() => hasAiScene && setDepthInputSource('ai_enhanced_tileset')}
                  disabled={!hasAiScene}
                  className={`py-1 text-center rounded text-[11px] font-medium transition-colors ${
                    depthInputSource === 'ai_enhanced_tileset'
                      ? 'bg-purple-600/30 text-purple-300 border border-purple-500/40'
                      : hasAiScene
                      ? 'text-slate-400 hover:text-white'
                      : 'text-slate-600 cursor-not-allowed opacity-60'
                  }`}
                  title={hasAiScene ? 'Use AI-enhanced diffusion texture' : 'No AI texture imported yet'}
                >
                  AI Diffusion Texture
                </button>
              </div>
            </div>

            {/* Normal Derivation Controls */}
            <Slider
              label="Normal Map Strength"
              value={depthNormalStrength}
              min={0.2}
              max={4.0}
              step={0.1}
              unit="x"
              onChange={setDepthNormalStrength}
            />

            <Slider
              label="Smoothing Radius (Sigma)"
              value={depthSmoothingRadius}
              min={0.0}
              max={2.0}
              step={0.1}
              unit="px"
              onChange={setDepthSmoothingRadius}
            />

            {/* Surface Normal Mode Toggle */}
            <div className="space-y-1.5 pt-2 border-t border-slate-800">
              <label className="text-xs font-semibold text-slate-300 block">Active Viewport Normal Mode</label>
              <div className="grid grid-cols-2 gap-1.5 bg-slate-950 p-1 rounded-lg border border-slate-800">
                <button
                  type="button"
                  onClick={() => {
                    setActiveNormalMode('sobel');
                    setActiveSceneMode('baseline');
                  }}
                  className={`py-1 text-center rounded text-[11px] font-medium transition-colors ${
                    activeNormalMode === 'sobel' && activeSceneMode !== 'learned_depth'
                      ? 'bg-sky-600/30 text-sky-300 border border-sky-500/40'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Sobel Pseudo
                </button>
                <button
                  type="button"
                  onClick={() => {
                    if (depthStatus?.has_learned_glb) {
                      setActiveNormalMode('learned_depth');
                      setActiveSceneMode('learned_depth');
                    }
                  }}
                  disabled={!depthStatus?.has_learned_glb}
                  className={`py-1 text-center rounded text-[11px] font-medium transition-colors ${
                    activeSceneMode === 'learned_depth'
                      ? 'bg-amber-600/30 text-amber-300 border border-amber-500/40'
                      : depthStatus?.has_learned_glb
                      ? 'text-slate-400 hover:text-white'
                      : 'text-slate-600 cursor-not-allowed opacity-60'
                  }`}
                  title={depthStatus?.has_learned_glb ? 'View Learned Depth 3D Scene' : 'Import depth results first'}
                >
                  Learned Depth
                </button>
              </div>
            </div>

            {/* Depth Provenance Card */}
            {depthStatus?.has_learned_depth && (
              <div className="p-2.5 rounded-lg bg-amber-950/20 border border-amber-800/40 space-y-1">
                <div className="flex items-center justify-between text-[11px] font-semibold text-amber-300">
                  <span className="flex items-center space-x-1">
                    <CheckCircle2 className="w-3.5 h-3.5 text-amber-400" />
                    <span>Learned Depth Active</span>
                  </span>
                  <Badge variant="healthy">Verified</Badge>
                </div>
                <div className="text-[10px] text-slate-400 space-y-0.5 font-mono">
                  <div>Model: {depthStatus.manifest?.model_id || 'depth-anything/Depth-Anything-V2-Small-hf'}</div>
                  {depthStatus.manifest?.telemetry?.inference_time_seconds && (
                    <div>Inference: {depthStatus.manifest.telemetry.inference_time_seconds}s</div>
                  )}
                  <div>Format: 16-bit Lossless + Tangent RGB</div>
                </div>
              </div>
            )}

            {/* Export and Import Actions */}
            <div className="pt-2 border-t border-slate-800 space-y-2">
              <Button
                variant="accent"
                onClick={handleExportDepth}
                isLoading={isExportingDepthBundle}
                className="w-full"
                icon={<DownloadCloud className="w-4 h-4" />}
              >
                {isExportingDepthBundle ? 'Exporting Depth Bundle...' : 'Export Depth Bundle (.rfdjob.zip)'}
              </Button>

              <input
                type="file"
                ref={depthFileInputRef}
                accept=".zip"
                onChange={handleDepthFileChange}
                className="hidden"
              />

              <Button
                variant="secondary"
                onClick={() => depthFileInputRef.current?.click()}
                isLoading={isImportingDepthBundle}
                className="w-full"
                icon={<UploadCloud className="w-4 h-4" />}
              >
                {isImportingDepthBundle ? 'Validating Depth Bundle...' : 'Import Depth Results (.zip)'}
              </Button>
            </div>
          </div>
        ) : (
          <PropsPanel />
        )}
      </div>

      {/* Footer Info */}
      <div className="px-3 py-2 border-t border-slate-800 bg-slate-950/60 text-[10px] text-slate-400 font-mono flex items-center justify-between gap-3">
        <span className="truncate">Target: {activeProject?.name || 'No Project'}</span>
        <span className="flex-shrink-0">Format: GLTF 2.0</span>
      </div>
    </div>
  );
};
