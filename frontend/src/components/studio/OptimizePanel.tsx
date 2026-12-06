import React, { useEffect, useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Button } from '../common/Button';
import { EmptyState } from '../common/EmptyState';
import { StatusIndicator } from '../common/StatusIndicator';
import { AlertTriangle, Sliders } from 'lucide-react';

export const OptimizePanel: React.FC = () => {
  const {
    activeProject,
    propsList,
    selectedPropId,
    setSelectedPropId,
    previewPropId,
    setPreviewPropId,
    previewPropVariant,
    setPreviewPropVariant,
    refreshProps,
  } = useStudio();
  const { addToast } = useToast();

  const [variants, setVariants] = useState<any[]>([]);
  const [customTarget, setCustomTarget] = useState<number>(2500);
  const [isOptimizing, setIsOptimizing] = useState(false);
  const [exportVariant, setExportVariant] = useState<string>('original');

  const selectedProp = propsList.find((p) => p.id === selectedPropId) || propsList[0] || null;

  useEffect(() => {
    if (!activeProject || !selectedProp) {
      setVariants([]);
      return;
    }
    api.listPropVariants(activeProject.id, selectedProp.id)
      .then((list) => setVariants(Array.isArray(list) ? list : []))
      .catch(() => setVariants([]));
  }, [activeProject?.id, selectedProp?.id, selectedProp?.geometry_stats?.triangle_count]);

  const handleOptimize = async (targetTriangles: number, reductionPct?: number, preset?: string) => {
    if (!activeProject || !selectedProp) return;
    try {
      setIsOptimizing(true);
      const res = await api.optimizePropMesh(
        activeProject.id,
        selectedProp.id,
        preset || (reductionPct ? `rel_${reductionPct}pct` : `lod_${targetTriangles}`),
        targetTriangles,
        reductionPct,
        preset
      );
      const list = await api.listPropVariants(activeProject.id, selectedProp.id);
      setVariants(Array.isArray(list) ? list : []);
      await refreshProps();
      addToast({
        type: 'success',
        title: 'Mesh optimized',
        message: `${res.triangle_count?.toLocaleString() || targetTriangles} triangles generated.`,
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Optimization failed',
        message: err?.message || 'Could not simplify mesh.',
      });
    } finally {
      setIsOptimizing(false);
    }
  };

  if (!activeProject || propsList.length === 0) {
    return (
      <EmptyState
        icon={<Sliders className="w-5 h-5" />}
        title="No props to optimize"
        description="Add or reconstruct a prop in the Props tab first, then select it to create QEM LOD variants."
      />
    );
  }

  const origTris = selectedProp?.geometry_stats?.triangle_count ?? null;
  const origBytes = selectedProp?.geometry_stats?.file_size_bytes ?? null;
  const activePreviewVarName = previewPropId === selectedProp?.id ? previewPropVariant : 'original';

  const getVariantStats = (varName: string) => {
    if (varName === 'original') {
      return {
        variant_name: 'original',
        achieved_triangles: origTris,
        file_size_bytes: origBytes,
        warning: null,
      };
    }
    return variants.find((v) => v.variant_name === varName) || null;
  };

  const previewStats = getVariantStats(activePreviewVarName);
  const exportStats = getVariantStats(exportVariant);

  const formatReduction = (orig: number | null, curr: number | null | undefined) => {
    if (orig == null || orig <= 0 || curr == null) return 'Unavailable';
    const pct = ((orig - curr) / orig) * 100;
    if (Math.abs(pct) < 0.05) return '0.0%';
    return pct > 0 ? `-${pct.toFixed(1)}%` : `+${Math.abs(pct).toFixed(1)}%`;
  };

  return (
    <div className="space-y-4">
      {/* Prop Selector */}
      <div className="space-y-1">
        <label htmlFor="opt-prop-select" className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B] block">
          Target Prop
        </label>
        <select
          id="opt-prop-select"
          value={selectedProp?.id || ''}
          onChange={(e) => setSelectedPropId(e.target.value)}
          className="w-full h-8 px-2 rounded bg-[#171918] border border-[#323633] text-xs text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
        >
          {propsList.map((p) => (
            <option key={p.id} value={p.id} className="bg-[#232624]">
              {p.name} ({p.geometry_stats?.triangle_count?.toLocaleString() || 0} tris)
            </option>
          ))}
        </select>
      </div>

      {!selectedProp?.mesh_url ? (
        <p className="text-xs text-[#A8A49B] p-2.5 rounded border border-[#323633] bg-[#171918]">
          Generate a billboard, extrusion, or TripoSR mesh for this prop before running QEM simplification.
        </p>
      ) : (
        <>
          {/* Original Baseline Stats */}
          <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] text-[11px] font-mono space-y-1">
            <div className="flex justify-between">
              <dt className="text-[#A8A49B]">Original triangles</dt>
              <dd className="text-[#E9E6DF]">{origTris != null ? origTris.toLocaleString() : 'Unavailable'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-[#A8A49B]">Original GLB size</dt>
              <dd className="text-[#E9E6DF]">{origBytes != null && origBytes > 0 ? `${(origBytes / 1024).toFixed(1)} KB` : 'Unavailable'}</dd>
            </div>
          </dl>

          {/* Fixed & Research-Informed Heuristic Presets */}
          <section className="space-y-2 pb-3 border-b border-[#323633]">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
              Fixed Triangle Targets
            </div>
            <p className="text-[11px] text-[#A8A49B] leading-snug">
              Research-informed heuristics (Stage 08E: 6 of 9 test meshes met all 5K quality criteria; inspect silhouette before export).
            </p>
            <div className="grid grid-cols-3 gap-1.5">
              <Button variant="secondary" size="sm" disabled={isOptimizing} onClick={() => handleOptimize(10000, undefined, 'high_detail')}>
                10k (High)
              </Button>
              <Button variant="secondary" size="sm" disabled={isOptimizing} onClick={() => handleOptimize(5000, undefined, 'balanced')}>
                5k (Balanced)
              </Button>
              <Button variant="secondary" size="sm" disabled={isOptimizing} onClick={() => handleOptimize(1000, undefined, 'lightweight')}>
                1k (Light)
              </Button>
            </div>

            <div className="flex items-center gap-1.5 pt-1">
              <label htmlFor="opt-custom-tris" className="sr-only">Custom triangle target</label>
              <input
                id="opt-custom-tris"
                type="number"
                min={100}
                max={Math.max(100, origTris || 10000)}
                value={customTarget}
                onChange={(e) => setCustomTarget(Math.max(100, parseInt(e.target.value) || 1000))}
                className="flex-1 h-8 px-2 rounded bg-[#171918] border border-[#323633] text-xs font-mono text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
              />
              <Button variant="primary" size="sm" isLoading={isOptimizing} onClick={() => handleOptimize(customTarget)}>
                Apply target
              </Button>
            </div>
          </section>

          {/* Relative Reduction Targets */}
          <section className="space-y-2 pb-3 border-b border-[#323633]">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
              Relative Reduction
            </div>
            <div className="grid grid-cols-4 gap-1.5">
              {[50, 75, 90, 95].map((pct) => (
                <Button
                  key={pct}
                  variant="secondary"
                  size="sm"
                  disabled={isOptimizing || !origTris}
                  onClick={() => handleOptimize(Math.max(50, Math.round((origTris || 0) * (1 - pct / 100))), pct)}
                >
                  -{pct}%
                </Button>
              ))}
            </div>
          </section>

          {/* Separate Viewport Preview vs Export Variant */}
          <section className="space-y-2">
            <div className="space-y-1">
              <label htmlFor="opt-preview-var" className="text-[11px] text-[#A8A49B] block">
                Viewport preview variant (preserves camera)
              </label>
              <div className="flex gap-1.5">
                <select
                  id="opt-preview-var"
                  value={previewPropId === selectedProp.id ? previewPropVariant : 'original'}
                  onChange={(e) => {
                    setPreviewPropId(selectedProp.id);
                    setPreviewPropVariant(e.target.value);
                  }}
                  className="flex-1 h-8 px-2 rounded bg-[#171918] border border-[#323633] text-xs text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
                >
                  <option value="original" className="bg-[#232624]">
                    Original ({origTris != null ? `${origTris.toLocaleString()} tris` : 'Unavailable'})
                  </option>
                  {variants
                    .filter((v) => v.variant_name !== 'original')
                    .map((v) => {
                      const vt = v.achieved_triangles ?? v.triangle_count;
                      return (
                        <option key={v.variant_name} value={v.variant_name} className="bg-[#232624]">
                          {v.variant_name} ({vt != null ? `${vt.toLocaleString()} tris` : 'Unavailable'})
                        </option>
                      );
                    })}
                </select>
                {previewPropId === selectedProp.id && (
                  <Button variant="ghost" size="sm" onClick={() => setPreviewPropId(null)}>
                    Exit
                  </Button>
                )}
              </div>
            </div>

            <div className="space-y-1">
              <label htmlFor="opt-export-var" className="text-[11px] text-[#A8A49B] block">
                Export variant selection
              </label>
              <select
                id="opt-export-var"
                value={exportVariant}
                onChange={async (e) => {
                  const val = e.target.value;
                  setExportVariant(val);
                  try {
                    const cfg = await api.getSceneConfig(activeProject.id);
                    await api.updateSceneConfig(activeProject.id, {
                      base_color_source: cfg.base_color_source || 'original',
                      normal_source: cfg.normal_source || 'sobel',
                      prop_variants: { ...(cfg.prop_variants || {}), [selectedProp.id]: val },
                    });
                    addToast({ type: 'success', title: 'Export variant updated', message: `${selectedProp.name} set to ${val}.` });
                  } catch {
                    // non-fatal
                  }
                }}
                className="w-full h-8 px-2 rounded bg-[#171918] border border-[#323633] text-xs text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
              >
                <option value="original" className="bg-[#232624]">Original</option>
                {variants
                  .filter((v) => v.variant_name !== 'original')
                  .map((v) => (
                    <option key={v.variant_name} value={v.variant_name} className="bg-[#232624]">
                      {v.variant_name}
                    </option>
                  ))}
              </select>
            </div>

            {/* Separate Viewport Preview vs Export Variant Metrics */}
            <div className="space-y-2">
              {previewStats && (
                <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] text-[11px] font-mono space-y-1">
                  <div className="text-[10px] uppercase tracking-wider text-[#D6A76A] pb-0.5">
                    Preview: {activePreviewVarName}
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">Achieved triangles</dt>
                    <dd className="text-[#E9E6DF]">
                      {previewStats.achieved_triangles != null ? previewStats.achieved_triangles.toLocaleString() : 'Unavailable'}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">Triangle change</dt>
                    <dd className="text-[#789580]">{formatReduction(origTris, previewStats.achieved_triangles)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">GLB size</dt>
                    <dd className="text-[#E9E6DF]">
                      {previewStats.file_size_bytes != null && previewStats.file_size_bytes > 0
                        ? `${(previewStats.file_size_bytes / 1024).toFixed(1)} KB`
                        : 'Unavailable'}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">Size change</dt>
                    <dd className="text-[#E9E6DF]">{formatReduction(origBytes, previewStats.file_size_bytes)}</dd>
                  </div>
                </dl>
              )}

              {exportStats && exportVariant !== activePreviewVarName && (
                <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] text-[11px] font-mono space-y-1">
                  <div className="text-[10px] uppercase tracking-wider text-[#A8A49B] pb-0.5">
                    Export target: {exportVariant}
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">Achieved triangles</dt>
                    <dd className="text-[#E9E6DF]">
                      {exportStats.achieved_triangles != null ? exportStats.achieved_triangles.toLocaleString() : 'Unavailable'}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#A8A49B]">Triangle change</dt>
                    <dd className="text-[#789580]">{formatReduction(origTris, exportStats.achieved_triangles)}</dd>
                  </div>
                </dl>
              )}
            </div>

            {previewStats?.warning && (
              <div className="flex items-start gap-2 p-2 rounded border border-[#D9A05B]/40 bg-[#D9A05B]/10 text-[11px] text-[#D9A05B]">
                <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" aria-hidden="true" />
                <span>{previewStats.warning}</span>
              </div>
            )}

            <StatusIndicator
              tone={variants.filter((v) => v.variant_name !== 'original').length > 0 ? 'success' : 'neutral'}
              label={
                variants.filter((v) => v.variant_name !== 'original').length > 0
                  ? `${variants.filter((v) => v.variant_name !== 'original').length} derived variant(s) ready`
                  : 'Original mesh only'
              }
              compact
            />
          </section>
        </>
      )}
    </div>
  );
};
