import React, { useEffect, useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { formatDepthMethodLabel } from '../../utils/formatters';
import { Button } from '../common/Button';
import { EmptyState } from '../common/EmptyState';
import { ErrorBanner } from '../common/ErrorBanner';
import { StatusIndicator } from '../common/StatusIndicator';
import { Download, Box } from 'lucide-react';

export const ExportView: React.FC = () => {
  const {
    activeProject,
    activeMap,
    currentJob,
    hasAiScene,
    depthStatus,
    propsList,
    propInstances,
    sceneStats,
    normalDerivationMode,
    setNormalDerivationMode,
  } = useStudio();
  const { addToast } = useToast();

  const [baseColor, setBaseColor] = useState<'original_tileset' | 'ai_enhanced_tileset'>('original_tileset');
  const [normalSource, setNormalSource] = useState<'none' | 'sobel_pseudo_relief' | 'learned_relative_depth'>('sobel_pseudo_relief');
  const [propVariants, setPropVariants] = useState<Record<string, string>>({});
  const [variantsByProp, setVariantsByProp] = useState<Record<string, any[]>>({});
  const [isExporting, setIsExporting] = useState(false);
  const [exportStatus, setExportStatus] = useState<{ state: 'idle' | 'validating' | 'completed' | 'error'; message?: string; bytes?: number }>({ state: 'idle' });

  const isBaselineReady = currentJob?.status === 'completed';

  useEffect(() => {
    if (!activeProject) return;
    api.getSceneConfig(activeProject.id)
      .then((cfg) => {
        if (cfg.base_color_source === 'ai_enhanced_tileset' && hasAiScene) {
          setBaseColor('ai_enhanced_tileset');
        } else {
          setBaseColor('original_tileset');
        }
        if (cfg.normal_source === 'learned_relative_depth' && depthStatus?.has_learned_normal) {
          setNormalSource('learned_relative_depth');
        } else if (cfg.normal_source === 'none') {
          setNormalSource('none');
        } else {
          setNormalSource('sobel_pseudo_relief');
        }
        setPropVariants(cfg.prop_variants || {});
      })
      .catch(() => {});

    const readyProps = propsList.filter((p) => p.mesh_url);
    Promise.all(
      readyProps.map(async (p) => [p.id, await api.listPropVariants(activeProject.id, p.id).catch(() => [])] as const)
    ).then((entries) => setVariantsByProp(Object.fromEntries(entries)));
  }, [activeProject?.id, hasAiScene, depthStatus?.has_learned_normal, propsList]);

  const handleExportScene = async () => {
    if (!activeProject || !isBaselineReady) return;
    try {
      setIsExporting(true);
      setExportStatus({ state: 'validating', message: 'Applying export configuration and validating GLB 2.0...' });

      await api.updateSceneConfig(activeProject.id, {
        base_color_source: baseColor,
        normal_source: normalSource,
        prop_variants: propVariants,
      });

      const url = api.getConfiguredCompleteSceneUrl(activeProject.id);
      const res = await fetch(url);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Export failed (HTTP ${res.status})`);
      }

      const blob = await res.blob();
      const header = new Uint8Array(await blob.slice(0, 4).arrayBuffer());
      const magic = String.fromCharCode(...header);
      if (magic !== 'glTF') {
        throw new Error('Exported payload failed GLB 2.0 header validation.');
      }

      const dlUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = dlUrl;
      a.download = `${activeProject.name.replace(/\s+/g, '_')}_scene.glb`;
      a.click();
      URL.revokeObjectURL(dlUrl);

      setExportStatus({
        state: 'completed',
        message: 'Validated GLB 2.0 binary exported.',
        bytes: blob.size,
      });
      addToast({
        type: 'success',
        title: 'GLB 2.0 exported',
        message: `${(blob.size / 1024).toFixed(1)} KB validated binary downloaded.`,
      });
    } catch (err: any) {
      const msg = err?.message || 'Scene export failed.';
      setExportStatus({ state: 'error', message: msg });
      addToast({ type: 'error', title: 'Export failed', message: msg });
    } finally {
      setIsExporting(false);
    }
  };

  if (!activeProject) {
    return (
      <div className="flex-1 p-8 max-w-4xl mx-auto w-full">
        <EmptyState
          icon={<Box className="w-5 h-5" />}
          title="No active project"
          description="Select or create a project before configuring a GLB 2.0 export."
        />
      </div>
    );
  }

  const readyProps = propsList.filter((p) => p.mesh_url);

  return (
    <div className="flex-1 overflow-y-auto bg-[#171918] text-[#E9E6DF]">
      <div className="max-w-5xl mx-auto p-4 sm:p-6 space-y-6">
        {/* Header */}
        <div className="pb-4 border-b border-[#323633]">
          <h1 className="text-2xl font-semibold tracking-tight text-[#E9E6DF]">GLB 2.0 Scene Export</h1>
          <p className="text-[13px] text-[#A8A49B] mt-1">
            Configure terrain base color, surface normal channel, and prop geometry variants for standard glTF 2.0 binary (.glb) export.
          </p>
        </div>

        {!isBaselineReady && (
          <ErrorBanner
            title="Terrain baseline required"
            message="Generate procedural terrain in Studio before exporting a complete scene GLB."
          />
        )}

        {exportStatus.state === 'error' && exportStatus.message && (
          <ErrorBanner title="Export validation failed" message={exportStatus.message} />
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Export Configuration */}
          <div className="lg:col-span-2 space-y-5 rounded border border-[#323633] bg-[#232624] p-5">
            {/* Base Color Source */}
            <section className="space-y-2 pb-4 border-b border-[#323633]">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#A8A49B]">Base Color Texture</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setBaseColor('original_tileset')}
                  className={`p-3 rounded border text-left transition-colors ${
                    baseColor === 'original_tileset'
                      ? 'bg-[#D6A76A]/15 border-[#D6A76A] text-[#E9E6DF]'
                      : 'bg-[#171918] border-[#323633] text-[#A8A49B] hover:text-[#E9E6DF]'
                  }`}
                >
                  <div className="text-[13px] font-medium">Original Tileset</div>
                  <div className="text-xs text-[#A8A49B] mt-0.5">Uploaded pixel-art tileset atlas.</div>
                </button>
                <button
                  type="button"
                  disabled={!hasAiScene}
                  onClick={() => hasAiScene && setBaseColor('ai_enhanced_tileset')}
                  className={`p-3 rounded border text-left transition-colors ${
                    baseColor === 'ai_enhanced_tileset'
                      ? 'bg-[#D6A76A]/15 border-[#D6A76A] text-[#E9E6DF]'
                      : hasAiScene
                      ? 'bg-[#171918] border-[#323633] text-[#A8A49B] hover:text-[#E9E6DF]'
                      : 'bg-[#1D201E] border-[#323633] text-[#5F5C55] cursor-not-allowed'
                  }`}
                >
                  <div className="text-[13px] font-medium">Diffusion Enhanced</div>
                  <div className="text-xs mt-0.5">
                    {hasAiScene ? 'Validated Colab diffusion texture.' : 'Unavailable (no diffusion result imported).'}
                  </div>
                </button>
              </div>
            </section>

            {/* Normal Source & Derivation */}
            <section className="space-y-3 pb-4 border-b border-[#323633]">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#A8A49B]">Surface Normal Channel</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {[
                  { id: 'none', label: 'No normal map', avail: true, desc: 'Flat vertex normals only.' },
                  { id: 'sobel_pseudo_relief', label: 'Sobel Pseudo-Relief (CPU)', avail: true, desc: 'CPU luminance gradient.' },
                  {
                    id: 'learned_relative_depth',
                    label: 'Learned depth normals',
                    avail: Boolean(depthStatus?.has_learned_normal),
                    desc: depthStatus?.has_learned_normal ? 'Depth Anything V2 tangent map.' : 'Unavailable (import depth first).',
                  },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    disabled={!opt.avail}
                    onClick={() => opt.avail && setNormalSource(opt.id as any)}
                    className={`p-2.5 rounded border text-left transition-colors ${
                      normalSource === opt.id
                        ? 'bg-[#D6A76A]/15 border-[#D6A76A] text-[#E9E6DF]'
                        : opt.avail
                        ? 'bg-[#171918] border-[#323633] text-[#A8A49B] hover:text-[#E9E6DF]'
                        : 'bg-[#1D201E] border-[#323633] text-[#5F5C55] cursor-not-allowed'
                    }`}
                  >
                    <div className="text-xs font-medium">{opt.label}</div>
                    <div className="text-[11px] mt-0.5">{opt.desc}</div>
                  </button>
                ))}
              </div>

              <div className="flex items-center justify-between gap-2 text-xs pt-1">
                <span className="text-[#A8A49B]">Normal derivation scope</span>
                <div className="flex gap-1 bg-[#171918] p-0.5 rounded border border-[#323633]">
                  {(['tile_aware', 'atlas_wide'] as const).map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      onClick={() => setNormalDerivationMode(mode)}
                      className={`px-2 py-1 rounded-sm text-[11px] font-mono ${
                        normalDerivationMode === mode ? 'bg-[#2C302D] text-[#D6A76A]' : 'text-[#A8A49B]'
                      }`}
                    >
                      {mode === 'tile_aware' ? 'Tile-aware' : 'Atlas-wide'}
                    </button>
                  ))}
                </div>
              </div>
            </section>

            {/* Prop Geometry Variants & Individual Prop Export */}
            <section className="space-y-2.5">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#A8A49B]">
                Prop Geometry Variants ({readyProps.length})
              </h2>
              {readyProps.length === 0 ? (
                <p className="text-xs text-[#A8A49B]">No reconstructed props in this project. Terrain-only scene will be exported.</p>
              ) : (
                <div className="divide-y divide-[#323633] border border-[#323633] rounded bg-[#171918]">
                  {readyProps.map((prop) => {
                    const vars = variantsByProp[prop.id] || [];
                    const selectedVar = propVariants[prop.id] || 'original';
                    return (
                      <div key={prop.id} className="p-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="flex items-center gap-2 min-w-0">
                          <img
                            src={prop.source_image_url}
                            alt={prop.name}
                            onError={(e) => {
                              (e.currentTarget as HTMLImageElement).style.display = 'none';
                            }}
                            className="w-7 h-7 rounded-sm border border-[#323633] bg-[#232624] object-contain [image-rendering:pixelated]"
                          />
                          <span className="font-medium text-[#E9E6DF] truncate">{prop.name}</span>
                        </div>

                        <div className="flex items-center gap-2">
                          <select
                            aria-label={`Export variant for ${prop.name}`}
                            value={selectedVar}
                            onChange={(e) => setPropVariants((prev) => ({ ...prev, [prop.id]: e.target.value }))}
                            className="h-7 px-2 rounded bg-[#232624] border border-[#323633] text-xs font-mono text-[#E9E6DF]"
                          >
                            <option value="original">original</option>
                            {vars
                              .filter((v) => v.variant_name !== 'original')
                              .map((v) => (
                                <option key={v.variant_name} value={v.variant_name}>
                                  {v.variant_name}
                                </option>
                              ))}
                          </select>
                          <a
                            href={
                              selectedVar === 'original'
                                ? api.getPropMeshUrl(activeProject.id, prop.id)
                                : api.getPropVariantMeshUrl(activeProject.id, prop.id, selectedVar)
                            }
                            download={`${prop.name.replace(/\s+/g, '_')}_${selectedVar}.glb`}
                            className="px-2 py-1 rounded bg-[#2C302D] hover:bg-[#313633] border border-[#4A504C] text-[11px] font-mono text-[#E9E6DF]"
                          >
                            Prop GLB
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>
          </div>

          {/* Right: Pre-Export Configuration Summary & Action */}
          <aside className="rounded border border-[#323633] bg-[#232624] p-5 flex flex-col justify-between gap-5">
            <div className="space-y-3">
              <h2 className="text-[15px] font-semibold text-[#E9E6DF]">Export Summary</h2>
              <dl className="p-3 rounded bg-[#171918] border border-[#323633] text-xs font-mono space-y-1.5">
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Project</dt>
                  <dd className="text-[#E9E6DF] truncate">{activeProject.name}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Map dimensions</dt>
                  <dd className="text-[#E9E6DF]">{activeMap ? `${activeMap.width}×${activeMap.height} tiles` : 'Default / Unloaded'}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Base color</dt>
                  <dd className="text-[#E9E6DF]">{baseColor === 'ai_enhanced_tileset' ? 'Diffusion Enhanced' : 'Original Tileset'}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Normal source</dt>
                  <dd className="text-[#E9E6DF]">{formatDepthMethodLabel(normalSource)}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Placed props</dt>
                  <dd className="text-[#E9E6DF]">{propInstances.length}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Terrain tris</dt>
                  <dd className="text-[#E9E6DF]">
                    {sceneStats?.terrainTriangles != null ? sceneStats.terrainTriangles.toLocaleString() : currentJob?.stats?.triangle_count?.toLocaleString() || 'Unavailable'}
                  </dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Materials</dt>
                  <dd className="text-[#E9E6DF]">glTF 2.0 PBR</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[#A8A49B]">Estimated size</dt>
                  <dd className="text-[#A8A49B]">Determined upon export</dd>
                </div>
              </dl>

              {exportStatus.state === 'completed' && (
                <StatusIndicator
                  tone="success"
                  label={`Exported (${((exportStatus.bytes || 0) / 1024).toFixed(1)} KB)`}
                />
              )}
              {exportStatus.state === 'validating' && (
                <StatusIndicator tone="processing" label="Validating GLB 2.0..." />
              )}
            </div>

            <Button
              variant="primary"
              className="w-full"
              disabled={!isBaselineReady || isExporting}
              isLoading={isExporting}
              onClick={handleExportScene}
              icon={<Download className="w-4 h-4" />}
            >
              {isExporting ? 'Exporting GLB...' : 'Export Complete Scene (.glb)'}
            </Button>
          </aside>
        </div>
      </div>
    </div>
  );
};
