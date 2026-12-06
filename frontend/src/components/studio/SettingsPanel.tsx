import React, { useState, useRef } from 'react';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import { Slider } from '../common/Slider';
import { Button } from '../common/Button';
import { StatusIndicator, StatusTone } from '../common/StatusIndicator';
import { AssetsPanel } from './AssetsPanel';
import { PropsPanel } from './PropsPanel';
import { OptimizePanel } from './OptimizePanel';
import { Play, DownloadCloud, UploadCloud, Info } from 'lucide-react';

type StudioTab = 'assets' | 'terrain' | 'enhance' | 'relief' | 'props' | 'optimize';

export const SettingsPanel: React.FC = () => {
  const {
    runBaselineGeneration,
    isGenerating,
    activeProject,
    activeTileset,
    activeMap,
    currentJob,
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
    normalDerivationMode,
    setNormalDerivationMode,
    exportDepthBundle,
    importDepthBundle,
    propsList,
  } = useStudio();

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const depthFileInputRef = useRef<HTMLInputElement | null>(null);

  const [tab, setTab] = useState<StudioTab>('terrain');
  const [extrusionScale, setExtrusionScale] = useState<number>(1.2);
  const [reliefStrength, setReliefStrength] = useState<number>(1.0);
  const [greedyMeshing, setGreedyMeshing] = useState<boolean>(true);
  const [generateNormals, setGenerateNormals] = useState<boolean>(true);

  // Texture Enhancement (Stable Diffusion Colab) parameters
  const [stylePrompt, setStylePrompt] = useState<string>('16-bit retro stone, mossy catacomb, warm torch lighting');
  const [negativePrompt, setNegativePrompt] = useState<string>('blurry, smooth photorealistic, chromatic aberration, noise');
  const [seed, setSeed] = useState<number>(42);
  const [denoiseStrength, setDenoiseStrength] = useState<number>(0.4);
  const [guidanceScale, setGuidanceScale] = useState<number>(7.5);
  const [exportedAiBundle, setExportedAiBundle] = useState<boolean>(false);

  // Surface Relief (Depth Anything V2 / Sobel) parameters
  const [depthInputSource, setDepthInputSource] = useState<'original_tileset' | 'ai_enhanced_tileset'>('original_tileset');
  const [depthNormalStrength, setDepthNormalStrength] = useState<number>(1.5);
  const [depthSmoothingRadius, setDepthSmoothingRadius] = useState<number>(0.5);
  const [exportedDepthBundle, setExportedDepthBundle] = useState<boolean>(false);

  const handleExportAi = async () => {
    await exportJobBundle({ stylePrompt, negativePrompt, seed, denoiseStrength, guidanceScale });
    setExportedAiBundle(true);
  };

  const handleAiFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await importResultBundle(file);
      setExportedAiBundle(false);
    } catch {
      // Toast handled in StudioContext
    } finally {
      e.target.value = '';
    }
  };

  const handleExportDepth = async () => {
    await exportDepthBundle({
      input_source: depthInputSource,
      normal_strength: depthNormalStrength,
      normal_smoothing_radius: depthSmoothingRadius,
      target_inference_size: 518,
    });
    setExportedDepthBundle(true);
  };

  const handleDepthFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await importDepthBundle(file);
      setExportedDepthBundle(false);
    } catch {
      // Toast handled in StudioContext
    } finally {
      e.target.value = '';
    }
  };

  // Derive stage status from actual project data
  const terrainStatus: { tone: StatusTone; label: string } = isGenerating
    ? { tone: 'processing', label: 'Running' }
    : currentJob?.status === 'failed'
    ? { tone: 'error', label: 'Failed' }
    : currentJob?.status === 'completed'
    ? { tone: 'success', label: 'Completed' }
    : activeTileset && activeMap
    ? { tone: 'neutral', label: 'Ready' }
    : { tone: 'neutral', label: 'Not configured' };

  const enhanceStatus: { tone: StatusTone; label: string } = hasAiScene
    ? { tone: 'success', label: 'Completed' }
    : aiJob?.safety_filter_triggered
    ? { tone: 'warning', label: 'Safety-filtered' }
    : exportedAiBundle
    ? { tone: 'warning', label: 'Awaiting external result' }
    : { tone: 'neutral', label: 'Not configured' };

  const reliefStatus: { tone: StatusTone; label: string } = depthStatus?.has_learned_depth
    ? { tone: 'success', label: 'Completed' }
    : exportedDepthBundle
    ? { tone: 'warning', label: 'Awaiting external result' }
    : generateNormals
    ? { tone: 'neutral', label: 'Sobel Ready' }
    : { tone: 'neutral', label: 'No normal map' };

  const tabs: { id: StudioTab; label: string }[] = [
    { id: 'assets', label: 'Assets' },
    { id: 'terrain', label: 'Terrain' },
    { id: 'enhance', label: 'Enhance' },
    { id: 'relief', label: 'Relief' },
    { id: 'props', label: 'Props' },
    { id: 'optimize', label: 'Optimize' },
  ];

  return (
    <div className="w-full h-full bg-[#232624] flex flex-col z-10 select-none overflow-hidden">
      {/* 6-Tab Pipeline Switcher */}
      <div
        role="tablist"
        aria-label="Studio workspace tools"
        className="px-2 pt-1.5 border-b border-[#323633] grid grid-cols-3 gap-1 bg-[#171918]/60 pb-1.5"
      >
        {tabs.map((item) => {
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              role="tab"
              type="button"
              aria-selected={active}
              onClick={() => setTab(item.id)}
              className={`py-1 px-1.5 rounded text-[11px] font-medium transition-colors truncate ${
                active
                  ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D]/50 border border-transparent'
              }`}
            >
              {item.label}
              {item.id === 'props' && propsList.length > 0 ? ` (${propsList.length})` : ''}
            </button>
          );
        })}
      </div>

      {/* Panel Body */}
      <div className="flex-1 overflow-y-auto p-3.5 space-y-4">
        {tab === 'assets' && <AssetsPanel />}

        {tab === 'terrain' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
                Procedural Terrain
              </h3>
              <StatusIndicator tone={terrainStatus.tone} label={terrainStatus.label} compact />
            </div>

            {/* Source Map & Tileset Summary */}
            <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] text-[11px] font-mono space-y-1">
              <div className="flex justify-between gap-2">
                <dt className="text-[#A8A49B]">Tileset</dt>
                <dd className="text-[#E9E6DF] truncate">
                  {activeTileset ? `${activeTileset.filename} (${activeTileset.tile_width}×${activeTileset.tile_height}px)` : 'Not uploaded'}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-[#A8A49B]">Map layout</dt>
                <dd className="text-[#E9E6DF] truncate">
                  {activeMap ? `${activeMap.width}×${activeMap.height} tiles` : 'Default fallback (10×10)'}
                </dd>
              </div>
            </dl>

            <Slider
              label="Extrusion height"
              value={extrusionScale}
              min={0.5}
              max={3.0}
              step={0.1}
              unit="x"
              onChange={setExtrusionScale}
              description="Vertical scale multiplier for wall and obstacle tiles."
            />

            <Slider
              label="Surface normal strength"
              value={reliefStrength}
              min={0.2}
              max={2.5}
              step={0.1}
              onChange={setReliefStrength}
              disabled={!generateNormals}
              description="Luminance gradient intensity for tangent-space Sobel normals."
            />

            <div className="pt-2 border-t border-[#323633] space-y-2">
              <label className="flex items-center justify-between text-xs text-[#E9E6DF] cursor-pointer">
                <span>Hidden-face culling</span>
                <input
                  type="checkbox"
                  checked={greedyMeshing}
                  onChange={(e) => setGreedyMeshing(e.target.checked)}
                  className="rounded-sm bg-[#171918] border-[#4A504C] accent-[#D6A76A] w-4 h-4"
                />
              </label>
              <label className="flex items-center justify-between text-xs text-[#E9E6DF] cursor-pointer">
                <span>Generate Sobel normal map</span>
                <input
                  type="checkbox"
                  checked={generateNormals}
                  onChange={(e) => setGenerateNormals(e.target.checked)}
                  className="rounded-sm bg-[#171918] border-[#4A504C] accent-[#D6A76A] w-4 h-4"
                />
              </label>
            </div>

            <Button
              variant="primary"
              onClick={() => runBaselineGeneration({ extrusionScale, reliefStrength, generateNormals, greedyMeshing })}
              isLoading={isGenerating}
              className="w-full"
              icon={<Play className="w-3.5 h-3.5 fill-current" />}
            >
              {isGenerating ? 'Generating terrain...' : 'Generate terrain'}
            </Button>

            {currentJob?.status === 'completed' && currentJob.project_id === activeProject?.id && currentJob.stats && (
              <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] text-[11px] font-mono space-y-1">
                <div className="flex justify-between">
                  <dt className="text-[#A8A49B]">Measured triangles</dt>
                  <dd className="text-[#E9E6DF]">{(currentJob.stats.triangle_count || 0).toLocaleString()}</dd>
                </div>
                {currentJob.stats.duration_ms > 0 && (
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">Measured time</dt>
                    <dd className="text-[#789580]">{currentJob.stats.duration_ms} ms</dd>
                  </div>
                )}
              </dl>
            )}
          </div>
        )}

        {tab === 'enhance' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
                Texture Enhancement
              </h3>
              <StatusIndicator tone={enhanceStatus.tone} label={enhanceStatus.label} compact />
            </div>

            <p className="text-xs text-[#A8A49B] leading-relaxed">
              Optional Stable Diffusion v1.5 img2img retexturing via external Google Colab GPU bundle:
              1. Configure → 2. Export job → 3. Await Colab result → 4. Import result → 5. Validate &amp; apply.
            </p>

            {/* Original vs Enhanced Texture Previews */}
            <div className="grid grid-cols-2 gap-2">
              <div className="space-y-1">
                <div className="aspect-square rounded border border-[#323633] bg-[#171918] overflow-hidden flex items-center justify-center">
                  {activeProject && activeTileset ? (
                    <img
                      src={api.getTilesetImageUrl(activeProject.id)}
                      alt="Original tileset texture"
                      className="w-full h-full object-contain [image-rendering:pixelated]"
                    />
                  ) : (
                    <span className="text-[11px] font-mono text-[#848078]">No source</span>
                  )}
                </div>
                <span className="block text-[11px] font-mono text-[#A8A49B] text-center">Original</span>
              </div>

              <div className="space-y-1">
                <div className="aspect-square rounded border border-[#323633] bg-[#171918] overflow-hidden flex items-center justify-center">
                  {activeProject && hasAiScene ? (
                    <img
                      src={`${api.getAiTextureUrl(activeProject.id)}?t=${aiJob?.id || ''}`}
                      alt="Enhanced diffusion texture"
                      className="w-full h-full object-cover [image-rendering:pixelated]"
                    />
                  ) : (
                    <span className="text-[11px] font-mono text-[#848078] text-center px-1">
                      {exportedAiBundle ? 'Awaiting Colab' : 'Unavailable'}
                    </span>
                  )}
                </div>
                <span className="block text-[11px] font-mono text-[#A8A49B] text-center">Enhanced</span>
              </div>
            </div>

            {aiJob?.safety_filter_triggered && (
              <div className="p-2.5 rounded border border-[#D9A05B]/50 bg-[#D9A05B]/10 text-xs text-[#D9A05B]">
                Safety-filtered output detected. Original tileset texture retained.
              </div>
            )}

            <div className="space-y-2">
              <div>
                <label htmlFor="sd-prompt" className="block text-xs font-medium text-[#E9E6DF] mb-1">
                  Prompt (Stable Diffusion v1.5)
                </label>
                <textarea
                  id="sd-prompt"
                  rows={2}
                  value={stylePrompt}
                  onChange={(e) => setStylePrompt(e.target.value)}
                  className="w-full bg-[#171918] border border-[#323633] rounded p-2 text-xs font-mono text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none resize-none"
                />
              </div>

              <div>
                <label htmlFor="sd-neg" className="block text-xs font-medium text-[#E9E6DF] mb-1">
                  Negative prompt
                </label>
                <textarea
                  id="sd-neg"
                  rows={1}
                  value={negativePrompt}
                  onChange={(e) => setNegativePrompt(e.target.value)}
                  className="w-full bg-[#171918] border border-[#323633] rounded p-2 text-xs font-mono text-[#A8A49B] focus:border-[#D6A76A] focus:outline-none resize-none"
                />
              </div>

              <Slider
                label="Denoising strength"
                value={denoiseStrength}
                min={0.1}
                max={0.8}
                step={0.05}
                onChange={setDenoiseStrength}
                description="Lower values (<=0.40) better preserve tile boundaries."
              />

              <Slider
                label="Guidance scale (CFG)"
                value={guidanceScale}
                min={3.0}
                max={15.0}
                step={0.5}
                onChange={setGuidanceScale}
              />

              <div className="flex items-center justify-between text-xs">
                <label htmlFor="sd-seed" className="text-[#E9E6DF]">Seed</label>
                <input
                  id="sd-seed"
                  type="number"
                  value={seed}
                  onChange={(e) => setSeed(parseInt(e.target.value) || 0)}
                  className="w-24 h-7 px-2 rounded bg-[#171918] border border-[#323633] text-right font-mono text-[#D6A76A] focus:border-[#D6A76A] focus:outline-none"
                />
              </div>
            </div>

            {hasAiScene && (
              <Button
                variant="secondary"
                size="sm"
                className="w-full"
                onClick={() => setActiveSceneMode(activeSceneMode === 'ai_enhanced' ? 'baseline' : 'ai_enhanced')}
              >
                {activeSceneMode === 'ai_enhanced' ? 'Viewing: Enhanced Texture' : 'Apply Enhanced Texture to Viewport'}
              </Button>
            )}

            <div className="pt-2 border-t border-[#323633] space-y-2">
              <Button
                variant="primary"
                onClick={handleExportAi}
                isLoading={isExportingBundle}
                className="w-full"
                icon={<DownloadCloud className="w-3.5 h-3.5" />}
              >
                Export Colab job (.rfjob.zip)
              </Button>
              <input ref={fileInputRef} type="file" accept=".zip" onChange={handleAiFileChange} className="hidden" aria-label="Import Colab diffusion result" />
              <Button
                variant="secondary"
                onClick={() => fileInputRef.current?.click()}
                isLoading={isImportingBundle}
                className="w-full"
                icon={<UploadCloud className="w-3.5 h-3.5" />}
              >
                Import result (.zip)
              </Button>
            </div>
          </div>
        )}

        {tab === 'relief' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
                Surface Relief
              </h3>
              <StatusIndicator tone={reliefStatus.tone} label={reliefStatus.label} compact />
            </div>

            <div className="flex items-start gap-2 p-2.5 rounded border border-[#323633] bg-[#171918] text-[11px] text-[#A8A49B] leading-snug">
              <Info className="w-3.5 h-3.5 text-[#D6A76A] flex-shrink-0 mt-0.5" aria-hidden="true" />
              <span>
                Relative depth and tangent-space normal maps affect surface shading only; physical terrain mesh geometry is unchanged.
              </span>
            </div>

            {/* Relief Mode Selector */}
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-[#E9E6DF] block">Normal map mode</span>
              <div className="grid grid-cols-3 gap-1 bg-[#171918] p-1 rounded border border-[#323633]">
                <button
                  type="button"
                  onClick={() => {
                    setGenerateNormals(false);
                    setActiveNormalMode('sobel');
                    setActiveSceneMode('baseline');
                  }}
                  className={`py-1 rounded text-[11px] font-medium ${
                    !generateNormals ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]' : 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  }`}
                >
                  None
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setGenerateNormals(true);
                    setActiveNormalMode('sobel');
                    setActiveSceneMode('baseline');
                  }}
                  className={`py-1 rounded text-[11px] font-medium ${
                    generateNormals && activeSceneMode !== 'learned_depth'
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  }`}
                >
                  Sobel
                </button>
                <button
                  type="button"
                  disabled={!depthStatus?.has_learned_glb}
                  onClick={() => {
                    if (depthStatus?.has_learned_glb) {
                      setGenerateNormals(true);
                      setActiveNormalMode('learned_depth');
                      setActiveSceneMode('learned_depth');
                    }
                  }}
                  className={`py-1 rounded text-[11px] font-medium ${
                    activeSceneMode === 'learned_depth'
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : depthStatus?.has_learned_glb
                      ? 'text-[#A8A49B] hover:text-[#E9E6DF]'
                      : 'text-[#5F5C55] cursor-not-allowed'
                  }`}
                  title={depthStatus?.has_learned_glb ? 'Apply learned relative depth normal map' : 'Import depth results first'}
                >
                  Learned
                </button>
              </div>
            </div>

            {/* Derivation Mode: Tile-Aware vs Atlas-Wide */}
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-[#E9E6DF] block">Normal derivation scope</span>
              <div className="grid grid-cols-2 gap-1 bg-[#171918] p-1 rounded border border-[#323633]">
                <button
                  type="button"
                  onClick={() => setNormalDerivationMode('tile_aware')}
                  className={`py-1 rounded text-[11px] font-medium ${
                    normalDerivationMode === 'tile_aware'
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  }`}
                >
                  Tile-aware
                </button>
                <button
                  type="button"
                  onClick={() => setNormalDerivationMode('atlas_wide')}
                  className={`py-1 rounded text-[11px] font-medium ${
                    normalDerivationMode === 'atlas_wide'
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  }`}
                >
                  Atlas-wide
                </button>
              </div>
            </div>

            {/* Texture Source */}
            <div className="space-y-1.5">
              <span className="text-xs font-medium text-[#E9E6DF] block">Depth input texture</span>
              <div className="grid grid-cols-2 gap-1 bg-[#171918] p-1 rounded border border-[#323633]">
                <button
                  type="button"
                  onClick={() => setDepthInputSource('original_tileset')}
                  className={`py-1 rounded text-[11px] font-medium ${
                    depthInputSource === 'original_tileset'
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  }`}
                >
                  Original
                </button>
                <button
                  type="button"
                  disabled={!hasAiScene}
                  onClick={() => hasAiScene && setDepthInputSource('ai_enhanced_tileset')}
                  className={`py-1 rounded text-[11px] font-medium ${
                    depthInputSource === 'ai_enhanced_tileset'
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : hasAiScene
                      ? 'text-[#A8A49B] hover:text-[#E9E6DF]'
                      : 'text-[#5F5C55] cursor-not-allowed'
                  }`}
                >
                  Enhanced
                </button>
              </div>
            </div>

            <Slider
              label="Normal strength"
              value={depthNormalStrength}
              min={0.2}
              max={4.0}
              step={0.1}
              unit="x"
              onChange={setDepthNormalStrength}
            />

            <Slider
              label="Smoothing radius"
              value={depthSmoothingRadius}
              min={0.0}
              max={2.0}
              step={0.1}
              unit="px"
              onChange={setDepthSmoothingRadius}
            />

            {/* Depth & Normal Previews */}
            <div className="grid grid-cols-2 gap-2">
              <div className="space-y-1">
                <div className="aspect-square rounded border border-[#323633] bg-[#171918] overflow-hidden flex items-center justify-center">
                  {activeProject && depthStatus?.has_depth_preview ? (
                    <img
                      src={`${api.getDepthPreviewUrl(activeProject.id)}?t=${depthStatus.manifest?.job_id || ''}`}
                      alt="Relative depth preview"
                      className="w-full h-full object-cover [image-rendering:pixelated]"
                    />
                  ) : (
                    <span className="text-[11px] font-mono text-[#848078]">Unavailable</span>
                  )}
                </div>
                <span className="block text-[11px] font-mono text-[#A8A49B] text-center">Relative depth</span>
              </div>
              <div className="space-y-1">
                <div className="aspect-square rounded border border-[#323633] bg-[#171918] overflow-hidden flex items-center justify-center">
                  {activeProject && depthStatus?.has_learned_normal ? (
                    <img
                      src={`${api.getDepthNormalMapUrl(activeProject.id)}?t=${depthStatus.manifest?.job_id || ''}`}
                      alt="Tangent-space normal map"
                      className="w-full h-full object-cover [image-rendering:pixelated]"
                    />
                  ) : (
                    <span className="text-[11px] font-mono text-[#848078]">Unavailable</span>
                  )}
                </div>
                <span className="block text-[11px] font-mono text-[#A8A49B] text-center">Tangent normal</span>
              </div>
            </div>

            <div className="pt-2 border-t border-[#323633] space-y-2">
              <Button
                variant="primary"
                onClick={handleExportDepth}
                isLoading={isExportingDepthBundle}
                className="w-full"
                icon={<DownloadCloud className="w-3.5 h-3.5" />}
              >
                Export Depth job (.rfdjob.zip)
              </Button>
              <input ref={depthFileInputRef} type="file" accept=".zip" onChange={handleDepthFileChange} className="hidden" aria-label="Import depth results" />
              <Button
                variant="secondary"
                onClick={() => depthFileInputRef.current?.click()}
                isLoading={isImportingDepthBundle}
                className="w-full"
                icon={<UploadCloud className="w-3.5 h-3.5" />}
              >
                Import depth results (.zip)
              </Button>
            </div>
          </div>
        )}

        {tab === 'props' && <PropsPanel />}

        {tab === 'optimize' && <OptimizePanel />}
      </div>

      {/* Footer Info */}
      <div className="px-3 py-2 border-t border-[#323633] bg-[#171918]/80 text-[11px] text-[#A8A49B] font-mono flex items-center justify-between gap-2">
        <span className="truncate">{activeProject?.name || 'No project'}</span>
        <span className="flex-shrink-0">GLTF 2.0</span>
      </div>
    </div>
  );
};
