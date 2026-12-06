import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../../services/api';
import { StatusIndicator } from '../common/StatusIndicator';
import { MarkdownView } from '../common/MarkdownView';
import { formatBytes, formatMetric } from '../../utils/formatters';
import { Download, Search, AlertTriangle, Maximize2, X } from 'lucide-react';

type ResearchTab =
  | 'overview'
  | 'rq1'
  | 'rq2'
  | 'rq3'
  | 'rq4'
  | 'rq5'
  | 'registry'
  | 'reproducibility';

interface FigureBlockProps {
  filename: string;
  title: string;
  sampleCount: string;
  description: string;
  alt: string;
  onEnlarge?: (fig: { url: string; title: string; alt: string; filename: string }) => void;
}

const FigureBlock: React.FC<FigureBlockProps> = ({
  filename,
  title,
  sampleCount,
  description,
  alt,
  onEnlarge,
}) => {
  const url = api.getResearchFigureUrl(filename);
  return (
    <figure className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <figcaption className="text-[14px] font-semibold text-[#E9E6DF]">{title}</figcaption>
          <span className="text-[11px] font-mono text-[#A8A49B]">{sampleCount}</span>
        </div>
        <div className="flex items-center gap-1.5">
          {onEnlarge && (
            <button
              type="button"
              onClick={() => onEnlarge({ url, title, alt, filename })}
              className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded bg-[#2C302D] hover:bg-[#313633] text-[#E9E6DF] border border-[#4A504C]"
              aria-label={`Enlarge ${title}`}
            >
              <Maximize2 className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Enlarge</span>
            </button>
          )}
          <a
            href={url}
            download={filename}
            className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded bg-[#2C302D] hover:bg-[#313633] text-[#E9E6DF] border border-[#4A504C]"
          >
            <Download className="w-3.5 h-3.5" aria-hidden="true" />
            <span>SVG</span>
          </a>
        </div>
      </div>
      <div
        className="rounded border border-[#323633] bg-[#FFFFFF] p-2 overflow-hidden cursor-zoom-in"
        onClick={() => onEnlarge?.({ url, title, alt, filename })}
      >
        <img src={url} alt={alt} className="w-full h-auto max-h-[420px] object-contain mx-auto" />
      </div>
      <p className="text-xs text-[#A8A49B] leading-relaxed">{description}</p>
    </figure>
  );
};

export const EvaluationView: React.FC = () => {
  const [tab, setTab] = useState<ResearchTab>('overview');
  const [synthesis, setSynthesis] = useState<any | null>(null);
  const [registry, setRegistry] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Experiment Registry filters & pagination
  const [search, setSearch] = useState('');
  const [rqFilter, setRqFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [methodFilter, setMethodFilter] = useState('ALL');
  const [sortBy, setSortBy] = useState<'id' | 'rq' | 'status'>('id');
  const [page, setPage] = useState(1);
  const [showAllRows, setShowAllRows] = useState(false);
  const [enlargedFigure, setEnlargedFigure] = useState<{
    url: string;
    title: string;
    alt: string;
    filename: string;
  } | null>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setEnlargedFigure(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  useEffect(() => {
    setPage(1);
  }, [search, rqFilter, statusFilter, methodFilter, sortBy, showAllRows]);

  useEffect(() => {
    Promise.all([api.getResearchSynthesis(), api.getResearchRegistry()])
      .then(([syn, reg]) => {
        setSynthesis(syn);
        setRegistry(reg);
      })
      .catch((err) => setError(err?.message || 'Failed to load research synthesis data.'));
  }, []);

  const masterRows: any[] = useMemo(() => registry?.master_results || [], [registry]);

  const uniqueRqs = useMemo(
    () => Array.from(new Set(masterRows.map((r) => r.rq).filter(Boolean))).sort(),
    [masterRows]
  );
  const uniqueMethods = useMemo(
    () =>
      Array.from(
        new Set(masterRows.map((r) => r.configuration || r.method || r.variant).filter(Boolean))
      ).sort(),
    [masterRows]
  );
  const uniqueStatuses = useMemo(
    () => Array.from(new Set(masterRows.map((r) => r.status).filter(Boolean))).sort(),
    [masterRows]
  );

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return masterRows
      .filter((r) => {
        if (rqFilter !== 'ALL' && r.rq !== rqFilter) return false;
        if (statusFilter !== 'ALL' && r.status !== statusFilter) return false;
        const m = r.configuration || r.method || r.variant || '';
        const asset = r.asset_id || r.asset || '';
        if (methodFilter !== 'ALL' && m !== methodFilter) return false;
        if (!q) return true;
        return (
          String(r.experiment_id || '').toLowerCase().includes(q) ||
          String(asset).toLowerCase().includes(q) ||
          String(m).toLowerCase().includes(q) ||
          String(r.stage || '').toLowerCase().includes(q) ||
          String(r.provenance_class || '').toLowerCase().includes(q)
        );
      })
      .sort((a, b) => {
        if (sortBy === 'rq') return String(a.rq || '').localeCompare(String(b.rq || ''));
        if (sortBy === 'status') return String(a.status || '').localeCompare(String(b.status || ''));
        return String(a.experiment_id || '').localeCompare(String(b.experiment_id || ''));
      });
  }, [masterRows, search, rqFilter, statusFilter, methodFilter, sortBy]);

  const PAGE_SIZE = 35;
  const totalPages = Math.max(1, Math.ceil(filteredRows.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const visibleRows = showAllRows
    ? filteredRows
    : filteredRows.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const navTabs: { id: ResearchTab; label: string }[] = [
    { id: 'overview', label: 'Overview' },
    { id: 'rq1', label: 'RQ1: Procedural' },
    { id: 'rq2', label: 'RQ2: Diffusion' },
    { id: 'rq3', label: 'RQ3: Surface Relief' },
    { id: 'rq4', label: 'RQ4: Prop 3D' },
    { id: 'rq5', label: 'RQ5: Optimization' },
    { id: 'registry', label: 'Experiment records' },
    { id: 'reproducibility', label: 'Reproducibility' },
  ];

  const rq1Entries = Object.entries(synthesis?.rq1_procedural || {}) as [string, any][];
  const rq2Orig = synthesis?.rq2_diffusion_original;
  const rq2Pilot = synthesis?.rq2_diffusion_pilot;
  const rq3GroupedEntries = Object.entries(synthesis?.rq3_depth?.grouped_summary || {}) as [string, any][];
  const rq3Bound = synthesis?.rq3_depth?.boundary_summary;
  const rq4List: any[] = Array.isArray(synthesis?.rq4_reconstruction) ? synthesis.rq4_reconstruction : [];
  const rq5GroupedEntries = Object.entries(synthesis?.rq5_optimization?.grouped_by_variant || {}) as [string, any][];
  const rq5VisualMap: Record<string, any> = synthesis?.rq5_optimization?.visual_by_variant || {};
  const rq5Scenes: any[] = Array.isArray(synthesis?.rq5_optimization?.scene_exports) ? synthesis.rq5_optimization.scene_exports : [];

  return (
    <div className="flex-1 overflow-y-auto bg-[#171918] text-[#E9E6DF]">
      <div className="max-w-6xl mx-auto p-4 sm:p-6 space-y-5">
        {/* Header & Secondary Nav */}
        <div className="pb-4 border-b border-[#323633] space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-[#E9E6DF]">
                Research Evaluation
              </h1>
              <p className="text-[13px] text-[#A8A49B] mt-0.5">
                Empirical benchmark results across RQ1–RQ5 ({synthesis?.consolidated_record_count ?? 140} consolidated records; not independent samples).
              </p>
            </div>
            <div className="flex items-center gap-2">
              <a
                href={api.getResearchSynthesisExportUrl('csv')}
                className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded bg-[#232624] hover:bg-[#2C302D] border border-[#4A504C] text-[#E9E6DF]"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Master CSV</span>
              </a>
              <a
                href={api.getResearchSynthesisExportUrl('json')}
                className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded bg-[#232624] hover:bg-[#2C302D] border border-[#4A504C] text-[#E9E6DF]"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Master JSON</span>
              </a>
            </div>
          </div>

          <nav aria-label="Research sections" className="flex flex-wrap gap-1">
            {navTabs.map((t) => {
              const active = tab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  aria-current={active ? 'page' : undefined}
                  className={`px-2.5 py-1.5 rounded text-xs font-medium transition-colors ${
                    active
                      ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                      : 'text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#232624] border border-transparent'
                  }`}
                >
                  {t.label}
                </button>
              );
            })}
          </nav>
        </div>

        {error && (
          <div role="alert" className="p-3 rounded border border-[#E07A70]/50 bg-[#E07A70]/10 text-xs text-[#E07A70]">
            {error}
          </div>
        )}

        {/* OVERVIEW */}
        {tab === 'overview' && (
          <div className="space-y-5">
            <section className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <h2 className="text-[15px] font-semibold text-[#E9E6DF]">Hybrid Pipeline Summary</h2>
              <p className="text-[13px] text-[#A8A49B] leading-relaxed">
                RetroForge AI pairs deterministic CPU geometry (hidden-face-culled terrain, Sobel normals, billboards, and silhouette extrusions) with optional GPU inference via Google Colab (Stable Diffusion v1.5 img2img, Depth Anything V2 Small, and TripoSR) plus QEM mesh decimation. No overall AI accuracy score is claimed; each method has asset-dependent trade-offs.
              </p>
            </section>

            <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624]">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-[#323633] bg-[#171918] text-[#A8A49B] font-mono">
                    <th className="p-3">RQ</th>
                    <th className="p-3">Sample Count</th>
                    <th className="p-3">Measured Finding</th>
                    <th className="p-3">Condition &amp; Key Limitation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#323633]">
                  <tr>
                    <td className="p-3 font-mono text-[#D6A76A]">RQ1</td>
                    <td className="p-3 font-mono">n = 4 maps</td>
                    <td className="p-3">Hidden-face culling reduces triangles by 57.14%–72.79% with 0.0 surface deviation.</td>
                    <td className="p-3 text-[#A8A49B]">Orthographic Tiled maps; controlled render SSIM (&ge;0.9996) verified on env_crypt_6x5.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-mono text-[#D6A76A]">RQ2</td>
                    <td className="p-3 font-mono">36 + 16 runs</td>
                    <td className="p-3">Original: 17/36 unflagged (19 safety-filtered). Pilot: 7/16 unflagged (9 filtered). Lower denoise (0.2–0.4) preserves higher SSIM (0.978–0.996).</td>
                    <td className="p-3 text-[#A8A49B]">Selection bias from filtered dark/crypt runs; exact alpha restoration is enforced postprocessing.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-mono text-[#D6A76A]">RQ3</td>
                    <td className="p-3 font-mono">n = 6 sources</td>
                    <td className="p-3">Tile-aware normals isolate boundary discontinuity (4.13° whole-atlas, 9.60° individual-tile vs 0.15°–0.28° interior).</td>
                    <td className="p-3 text-[#A8A49B]">Relative depth has no metric ground truth; normal maps alter shading only, not mesh geometry.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-mono text-[#D6A76A]">RQ4</td>
                    <td className="p-3 font-mono">n = 3 props</td>
                    <td className="p-3">Nearest 4x TripoSR raises front IoU on chest (0.970) and pillar (0.866) vs native; tree remains fragmented (0.370).</td>
                    <td className="p-3 text-[#A8A49B]">2D front-view IoU does not establish unseen back-surface 3D accuracy.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-mono text-[#D6A76A]">RQ5</td>
                    <td className="p-3 font-mono">n = 9 meshes</td>
                    <td className="p-3">5K LOD averages 87.30% tri reduction, 83.36% size reduction, 0.000300 norm Chamfer, 0.9835 IoU. Complete scene GLB drops 90.2%.</td>
                    <td className="p-3 text-[#A8A49B]">Only 6 of 9 meshes passed all individual 5K criteria; no fixed budget is universally optimal.</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FigureBlock
                filename="fig01_architecture.svg"
                title="Fig 1. Hybrid Pipeline Architecture"
                sampleCount="Conceptual System Diagram"
                description="CPU deterministic geometry paths paired with optional Google Colab GPU workflows and GLB 2.0 validation."
                alt="RetroForge AI hybrid architecture diagram"
                onEnlarge={setEnlargedFigure}
              />
              <FigureBlock
                filename="fig02_dataset_overview.svg"
                title="Fig 2. Experimental Dataset Overview"
                sampleCount="4 environments, 3 isolated props"
                description="Redistributable sample tilesets, Tiled maps, and prop sprites used across Stages 08A–08E."
                alt="Dataset overview chart showing four environments and three props"
                onEnlarge={setEnlargedFigure}
              />
            </div>
          </div>
        )}

        {/* RQ1 */}
        {tab === 'rq1' && (
          <div className="space-y-4">
            <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-[15px] font-semibold">RQ1 — Procedural Geometry &amp; Hidden-Face Culling</h2>
                <a href={api.getResearchTableUrl('table03_procedural_geometry_results.csv')} className="text-xs font-mono text-[#D6A76A] hover:underline">
                  Download Table 03 CSV
                </a>
              </div>
              <p className="text-xs text-[#A8A49B]">
                Compares naive voxel extrusion against hidden-face-culled geometry across four orthographic maps. Note: the 252-triangle <code className="text-[#E9E6DF]">env_crypt_6x5</code> benchmark uses a distinct map layout from the historical 196-triangle Stage 05 project (<code className="text-[#E9E6DF]">proj_c75d3c5b</code>).
              </p>
            </div>

            <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624]">
              <table className="w-full text-left border-collapse text-xs font-mono">
                <thead>
                  <tr className="border-b border-[#323633] bg-[#171918] text-[#A8A49B]">
                    <th className="p-2.5">Environment</th>
                    <th className="p-2.5">Naive Tris</th>
                    <th className="p-2.5">Culled Tris</th>
                    <th className="p-2.5">Tri Reduction</th>
                    <th className="p-2.5">GLB Size Red.</th>
                    <th className="p-2.5">Mean CPU (ms)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#323633]">
                  {rq1Entries.map(([envName, row]) => (
                    <tr key={envName}>
                      <td className="p-2.5 text-[#E9E6DF]">{envName}</td>
                      <td className="p-2.5">{formatMetric(row.naive_unculled?.triangles, { localeInteger: true })}</td>
                      <td className="p-2.5">{formatMetric(row.hidden_face_culled?.triangles, { localeInteger: true })}</td>
                      <td className="p-2.5 text-[#789580]">
                        {formatMetric(row.comparison?.triangle_reduction_pct, { decimals: 2, suffix: '%' })}
                      </td>
                      <td className="p-2.5">
                        {formatMetric(row.comparison?.size_reduction_pct, { decimals: 2, suffix: '%' })}
                      </td>
                      <td className="p-2.5">{formatMetric(row.hidden_face_culled?.generation_ms?.mean, { decimals: 2 })}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <FigureBlock
              filename="fig03_procedural_culling.svg"
              title="Fig 3. Naive vs. Hidden-Face-Culled Triangle Counts"
              sampleCount="n = 4 environments (10 timing runs each)"
              description="Hidden-face culling removes interior shared faces with 0.0 geometric surface deviation and SSIM >= 0.9996 on env_crypt_6x5."
              alt="Bar chart comparing naive vs culled triangle counts across four environments"
              onEnlarge={setEnlargedFigure}
            />
          </div>
        )}

        {/* RQ2 */}
        {tab === 'rq2' && (
          <div className="space-y-4">
            <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-[15px] font-semibold">RQ2 — Diffusion Texture Enhancement &amp; Safety-Filter Audit</h2>
                <a href={api.getResearchTableUrl('table04_diffusion_results.csv')} className="text-xs font-mono text-[#D6A76A] hover:underline">
                  Download Table 04 CSV
                </a>
              </div>
              <p className="text-xs text-[#A8A49B] leading-relaxed">
                Original 36-run benchmark and exploratory 16-run pilot are reported separately. Safety-filtered black outputs (19/36 original; 9/16 pilot) are distinct from runtime failures (0) and receive <code className="text-[#E9E6DF]">null / Not measured</code> quality metrics to avoid selection bias. Exact alpha transparency restoration is enforced postprocessing rather than learned by diffusion.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
              <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
                <div className="text-[13px] font-sans font-semibold text-[#E9E6DF]">Original Benchmark (36 attempts)</div>
                <dl className="space-y-1">
                  <div className="flex justify-between"><dt className="text-[#A8A49B]">Completed unflagged</dt><dd className="text-[#789580]">{rq2Orig?.audit?.completed_unflagged_count ?? 17} / 36</dd></div>
                  <div className="flex justify-between"><dt className="text-[#A8A49B]">Safety-filtered outputs</dt><dd className="text-[#D9A05B]">{rq2Orig?.audit?.safety_filtered_count ?? 19} / 36</dd></div>
                  <div className="flex justify-between"><dt className="text-[#A8A49B]">Runtime failures</dt><dd>0</dd></div>
                </dl>
              </div>
              <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
                <div className="text-[13px] font-sans font-semibold text-[#E9E6DF]">Exploratory Pilot (16 attempts, seed 42)</div>
                <dl className="space-y-1">
                  <div className="flex justify-between"><dt className="text-[#A8A49B]">Completed unflagged</dt><dd className="text-[#789580]">{rq2Pilot?.audit?.completed_unflagged_count ?? 7} / 16</dd></div>
                  <div className="flex justify-between"><dt className="text-[#A8A49B]">Safety-filtered outputs</dt><dd className="text-[#D9A05B]">{rq2Pilot?.audit?.safety_filtered_count ?? 9} / 16</dd></div>
                  <div className="flex justify-between"><dt className="text-[#A8A49B]">Runtime failures</dt><dd>0</dd></div>
                </dl>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FigureBlock
                filename="fig04_diffusion_strength_tradeoff.svg"
                title="Fig 4. Denoising Strength vs. SSIM & Edge Preservation"
                sampleCount="n = 17 unflagged runs (0.2, 0.4, 0.6)"
                description="Higher denoising strength reduces structural fidelity (SSIM) and increases CIEDE2000 color divergence."
                alt="Line plot of denoising strength against SSIM and edge preservation"
                onEnlarge={setEnlargedFigure}
              />
              <FigureBlock
                filename="fig05_diffusion_availability_matrix.svg"
                title="Fig 5. Unflagged vs. Safety-Filtered Availability Matrix"
                sampleCount="36 original + 16 pilot attempts"
                description="Dark/crypt prompts triggered safety filtering on Stone Crypt and Retro Ruins across both protocols; confirmed false-positive cause is not claimed."
                alt="Availability matrix of unflagged vs safety-filtered diffusion outputs"
                onEnlarge={setEnlargedFigure}
              />
            </div>
          </div>
        )}

        {/* RQ3 */}
        {tab === 'rq3' && (
          <div className="space-y-4">
            <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-[15px] font-semibold">RQ3 — Learned Relative Depth &amp; Surface Relief</h2>
                <a href={api.getResearchTableUrl('table05_depth_estimation_results.csv')} className="text-xs font-mono text-[#D6A76A] hover:underline">
                  Download Table 05 CSV
                </a>
              </div>
              <p className="text-xs text-[#A8A49B]">
                Compares Sobel pseudo-relief against Depth Anything V2 Small (whole-atlas vs individual-tile) and atlas-wide vs tile-aware normal derivation. Predictions are relative-scale depth (no metric ground truth) and modify tangent-space normals only, not physical terrain geometry. Boundary and interior angular differences are paired comparisons between <code className="text-[#E9E6DF]">atlas_wide</code> and <code className="text-[#E9E6DF]">tile_aware</code> derivation for each depth source, not independent per-method scores.
              </p>
            </div>

            {rq3GroupedEntries.length > 0 && (
              <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624]">
                <table className="w-full text-left border-collapse text-xs font-mono">
                  <thead>
                    <tr className="border-b border-[#323633] bg-[#171918] text-[#A8A49B]">
                      <th className="p-2.5">Configuration</th>
                      <th className="p-2.5">Mean Tile Depth Std</th>
                      <th className="p-2.5">Mean Normal Gradient</th>
                      <th className="p-2.5">Paired Boundary Diff (°)</th>
                      <th className="p-2.5">Paired Interior Diff (°)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#323633]">
                    {rq3GroupedEntries.map(([cfgKey, g]) => {
                      const isWhole = cfgKey.includes('whole');
                      const isIndiv = cfgKey.includes('indiv');
                      const boundDeg = isWhole
                        ? rq3Bound?.whole_atlas?.boundary_mean_deg
                        : isIndiv
                        ? rq3Bound?.individual_tile?.boundary_mean_deg
                        : null;
                      const interiorDeg = isWhole
                        ? rq3Bound?.whole_atlas?.interior_mean_deg
                        : isIndiv
                        ? rq3Bound?.individual_tile?.interior_mean_deg
                        : null;
                      return (
                        <tr key={cfgKey}>
                          <td className="p-2.5 text-[#E9E6DF]">{cfgKey}</td>
                          <td className="p-2.5">
                            {formatMetric(g.within_tile_depth_std_mean?.mean, { decimals: 4 })}
                          </td>
                          <td className="p-2.5">
                            {formatMetric(g.mean_surface_gradient_mag?.mean, { decimals: 4 })}
                          </td>
                          <td className="p-2.5">
                            {formatMetric(boundDeg, {
                              decimals: 2,
                              suffix: '°',
                              notApplicable: !isWhole && !isIndiv,
                            })}
                          </td>
                          <td className="p-2.5">
                            {formatMetric(interiorDeg, {
                              decimals: 2,
                              suffix: '°',
                              notApplicable: !isWhole && !isIndiv,
                            })}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FigureBlock
                filename="fig06_depth_and_normal_comparison.svg"
                title="Fig 6. Depth Variation & Normal Gradient Magnitude"
                sampleCount="n = 6 valid texture sources"
                description="Individual-tile inference preserves stronger local depth contrast at higher forward-pass count."
                alt="Comparison of Sobel, whole-atlas, and individual-tile depth and normal metrics"
                onEnlarge={setEnlargedFigure}
              />
              <FigureBlock
                filename="fig07_boundary_vs_interior_angles.svg"
                title="Fig 7. Atlas-Wide vs. Tile-Aware Boundary Angular Difference"
                sampleCount="n = 6 sources"
                description="Cross-tile gradient leakage occurs predominantly at 1-pixel tile boundaries (4.13°–9.60° vs 0.15°–0.28° interior)."
                alt="Boundary vs interior angular difference chart"
                onEnlarge={setEnlargedFigure}
              />
            </div>
          </div>
        )}

        {/* RQ4 */}
        {tab === 'rq4' && (
          <div className="space-y-4">
            <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-[15px] font-semibold">RQ4 — Single-Image 3D Prop Reconstruction</h2>
                <a href={api.getResearchTableUrl('table06_reconstruction_results.csv')} className="text-xs font-mono text-[#D6A76A] hover:underline">
                  Download Table 06 CSV
                </a>
              </div>
              <p className="text-xs text-[#A8A49B]">
                Compares Billboard, Silhouette Extrusion (welded-component audit), and TripoSR (Native, Nearest 4x, Bicubic 4x) across Treasure Chest, Stone Pillar, and Pine Tree. Front-view silhouette IoU does not establish unseen back-surface 3D accuracy.
              </p>
            </div>

            {rq4List.length > 0 && (
              <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624]">
                <table className="w-full text-left border-collapse text-xs font-mono">
                  <thead>
                    <tr className="border-b border-[#323633] bg-[#171918] text-[#A8A49B]">
                      <th className="p-2.5">Asset / Experiment</th>
                      <th className="p-2.5">Method</th>
                      <th className="p-2.5">Triangles</th>
                      <th className="p-2.5">Raw Indexed Comps</th>
                      <th className="p-2.5">Welded Comps (1e-6)</th>
                      <th className="p-2.5">Front IoU</th>
                      <th className="p-2.5">SSIM</th>
                      <th className="p-2.5">CIEDE2000</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#323633]">
                    {rq4List.map((r, idx) => {
                      const weldedComps = r.method === 'B_extrusion' ? 1 : r.connected_components;
                      return (
                        <tr key={idx}>
                          <td className="p-2.5 text-[#E9E6DF]">{r.asset_id || r.asset_name || r.experiment_id}</td>
                          <td className="p-2.5">{r.method || r.preprocess_mode || 'Not measured'}</td>
                          <td className="p-2.5">{formatMetric(r.triangles, { localeInteger: true })}</td>
                          <td className="p-2.5">{formatMetric(r.connected_components, { localeInteger: true })}</td>
                          <td className="p-2.5 text-[#789580]">{formatMetric(weldedComps, { localeInteger: true })}</td>
                          <td className="p-2.5 text-[#D6A76A]">{formatMetric(r.front_silhouette_iou, { decimals: 3 })}</td>
                          <td className="p-2.5">{formatMetric(r.front_ssim, { decimals: 3 })}</td>
                          <td className="p-2.5">{formatMetric(r.front_ciede2000, { decimals: 2 })}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FigureBlock
                filename="fig08_prop_multiview_comparison.svg"
                title="Fig 8. Billboard, Extrusion & TripoSR Front-View IoU"
                sampleCount="n = 3 props (chest, pillar, pine tree)"
                description="Includes poor outcomes such as concave pine tree fragmentation (IoU 0.370) alongside chest (0.970) and pillar (0.866)."
                alt="Multi-method prop silhouette IoU comparison"
                onEnlarge={setEnlargedFigure}
              />
              <FigureBlock
                filename="fig09_prop_preprocessing_comparison.svg"
                title="Fig 9. TripoSR Preprocessing Comparison"
                sampleCount="Native vs. Nearest 4x vs. Bicubic 4x"
                description="Nearest-neighbor 4x upscaling preserves sharp pixel silhouettes better than bicubic smoothing on blocky props."
                alt="TripoSR preprocessing comparison chart"
                onEnlarge={setEnlargedFigure}
              />
            </div>
          </div>
        )}

        {/* RQ5 */}
        {tab === 'rq5' && (
          <div className="space-y-4">
            <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-[15px] font-semibold">RQ5 — Mesh Optimization &amp; Complete Scene Exports</h2>
                <a href={api.getResearchTableUrl('table07_mesh_optimization_results.csv')} className="text-xs font-mono text-[#D6A76A] hover:underline">
                  Download Table 07 CSV
                </a>
              </div>
              <div className="flex items-start gap-2 text-xs text-[#D9A05B]">
                <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" aria-hidden="true" />
                <span>
                  Only <strong>6 of 9</strong> reconstructed meshes met all three proposed 5,000-triangle criteria; a fixed polygon budget is not universally optimal across all assets.
                </span>
              </div>
            </div>

            {rq5GroupedEntries.length > 0 && (
              <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624]">
                <table className="w-full text-left border-collapse text-xs font-mono">
                  <thead>
                    <tr className="border-b border-[#323633] bg-[#171918] text-[#A8A49B]">
                      <th className="p-2.5">Variant (n=9)</th>
                      <th className="p-2.5">Mean Tri Red.</th>
                      <th className="p-2.5">Mean Size Red.</th>
                      <th className="p-2.5">Norm Chamfer</th>
                      <th className="p-2.5">5-View IoU</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#323633]">
                    {rq5GroupedEntries.map(([variantKey, g]) => {
                      const vis = rq5VisualMap[variantKey] || {};
                      return (
                        <tr key={variantKey}>
                          <td className="p-2.5 text-[#E9E6DF]">{variantKey}</td>
                          <td className="p-2.5">
                            {formatMetric(g.triangle_reduction_pct?.mean, { decimals: 2, suffix: '%' })}
                          </td>
                          <td className="p-2.5">
                            {formatMetric(g.size_reduction_pct?.mean, { decimals: 2, suffix: '%' })}
                          </td>
                          <td className="p-2.5">
                            {formatMetric(g.norm_chamfer_mean?.mean, { decimals: 6 })}
                          </td>
                          <td className="p-2.5 text-[#789580]">
                            {formatMetric(vis.mean_5view_iou?.mean, { decimals: 4 })}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {rq5Scenes.length > 0 && (
              <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624]">
                <table className="w-full text-left border-collapse text-xs font-mono">
                  <thead>
                    <tr className="border-b border-[#323633] bg-[#171918] text-[#A8A49B]">
                      <th className="p-2.5">Complete Scene Variant</th>
                      <th className="p-2.5">Unique / Instantiated Nodes</th>
                      <th className="p-2.5">Instantiated Tris</th>
                      <th className="p-2.5">GLB Size</th>
                      <th className="p-2.5">Shared Mesh Refs</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#323633]">
                    {rq5Scenes.map((s, idx) => (
                      <tr key={idx}>
                        <td className="p-2.5 text-[#E9E6DF]">{s.variant || s.name}</td>
                        <td className="p-2.5">
                          {formatMetric(s.unique_meshes, { localeInteger: true })} / {formatMetric(s.instantiated_mesh_nodes, { localeInteger: true })}
                        </td>
                        <td className="p-2.5">{formatMetric(s.total_instantiated_triangles, { localeInteger: true })}</td>
                        <td className="p-2.5">{formatBytes(s.glb_size_bytes)}</td>
                        <td className="p-2.5 text-[#789580]">{s.shared_mesh_references_verified ? 'Verified' : 'No'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FigureBlock
                filename="fig10_mesh_pareto_tradeoff.svg"
                title="Fig 10. Mesh Simplification Pareto Trade-off"
                sampleCount="36 derived configurations across 9 meshes"
                description="Triangle reduction percentage versus 5-view silhouette IoU."
                alt="Scatter plot of triangle reduction vs 5-view silhouette IoU"
                onEnlarge={setEnlargedFigure}
              />
              <FigureBlock
                filename="fig11_complete_scene_optimization.svg"
                title="Fig 11. Complete Scene Export Size & Instancing"
                sampleCount="4 complete scene variants"
                description="5K LOD reduces complete scene GLB size by 90.2% (4.06 MB -> 406 KB) using shared instanced meshes."
                alt="Bar chart of complete scene GLB size across optimization variants"
                onEnlarge={setEnlargedFigure}
              />
            </div>
          </div>
        )}

        {/* EXPERIMENT REGISTRY */}
        {tab === 'registry' && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative flex-1 min-w-[200px]">
                <label htmlFor="exp-search" className="sr-only">Search experiment records</label>
                <Search className="w-4 h-4 text-[#A8A49B] absolute left-2.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                <input
                  id="exp-search"
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search ID, asset, method, stage..."
                  className="w-full h-8 pl-8 pr-2 rounded bg-[#232624] border border-[#323633] text-xs text-[#E9E6DF]"
                />
              </div>
              <select aria-label="Filter by RQ" value={rqFilter} onChange={(e) => setRqFilter(e.target.value)} className="h-8 px-2 rounded bg-[#232624] border border-[#323633] text-xs">
                <option value="ALL">All RQs</option>
                {uniqueRqs.map((rq) => <option key={rq} value={rq}>{rq}</option>)}
              </select>
              <select aria-label="Filter by method" value={methodFilter} onChange={(e) => setMethodFilter(e.target.value)} className="h-8 px-2 rounded bg-[#232624] border border-[#323633] text-xs">
                <option value="ALL">All Methods</option>
                {uniqueMethods.map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
              <select aria-label="Filter by status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="h-8 px-2 rounded bg-[#232624] border border-[#323633] text-xs">
                <option value="ALL">All Statuses</option>
                {uniqueStatuses.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
              <select aria-label="Sort experiments" value={sortBy} onChange={(e) => setSortBy(e.target.value as any)} className="h-8 px-2 rounded bg-[#232624] border border-[#323633] text-xs">
                <option value="id">Sort: ID</option>
                <option value="rq">Sort: RQ</option>
                <option value="status">Sort: Status</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-[#A8A49B]">
              <span>
                Showing {visibleRows.length} of {filteredRows.length} matching records ({masterRows.length} total consolidated; historical duplicates preserved, aggregated RQs deduplicate per protocol).
              </span>
              <div className="flex items-center gap-2">
                {!showAllRows && totalPages > 1 && (
                  <>
                    <button
                      type="button"
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                      disabled={safePage <= 1}
                      className="px-2 py-1 rounded bg-[#232624] border border-[#323633] disabled:opacity-40 hover:bg-[#2C302D] text-[#E9E6DF]"
                    >
                      Prev
                    </button>
                    <span>Page {safePage} / {totalPages}</span>
                    <button
                      type="button"
                      onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                      disabled={safePage >= totalPages}
                      className="px-2 py-1 rounded bg-[#232624] border border-[#323633] disabled:opacity-40 hover:bg-[#2C302D] text-[#E9E6DF]"
                    >
                      Next
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={() => setShowAllRows((v) => !v)}
                  className="px-2 py-1 rounded bg-[#232624] border border-[#323633] hover:bg-[#2C302D] text-[#D6A76A]"
                >
                  {showAllRows ? 'Paginate (35/page)' : `Show all ${filteredRows.length}`}
                </button>
              </div>
            </div>

            <div className="overflow-x-auto rounded border border-[#323633] bg-[#232624] max-h-[560px] overflow-y-auto">
              <table className="w-full text-left border-collapse text-[11px] font-mono">
                <thead className="sticky top-0 bg-[#171918] border-b border-[#323633] text-[#A8A49B]">
                  <tr>
                    <th className="p-2">Experiment ID</th>
                    <th className="p-2">RQ / Stage</th>
                    <th className="p-2">Asset</th>
                    <th className="p-2">Configuration</th>
                    <th className="p-2">Primary Metric</th>
                    <th className="p-2">Provenance</th>
                    <th className="p-2 whitespace-nowrap">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#323633]">
                  {visibleRows.map((r, idx) => (
                    <tr key={`${r.experiment_id}_${idx}`} className="hover:bg-[#2C302D]/40">
                      <td className="p-2 text-[#E9E6DF]">{r.experiment_id}</td>
                      <td className="p-2 whitespace-nowrap">{r.rq} · {r.stage}</td>
                      <td className="p-2">{r.asset_id || r.asset || 'N/A'}</td>
                      <td className="p-2">{r.configuration || r.method || r.variant || 'N/A'}</td>
                      <td className="p-2 text-[#D6A76A]">{r.primary_metric || 'Not measured'}</td>
                      <td className="p-2 text-[#A8A49B]">{r.provenance_class || 'Not measured'}</td>
                      <td className="p-2 whitespace-nowrap">
                        <StatusIndicator
                          tone={
                            r.status === 'safety_filtered' ? 'warning' : r.status === 'failed' ? 'error' : 'success'
                          }
                          label={r.status || 'completed'}
                          compact
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* REPRODUCIBILITY */}
        {tab === 'reproducibility' && (
          <div className="space-y-4">
            <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
              <h2 className="text-[15px] font-semibold">Reproducibility, Models &amp; Limitations</h2>
              <p className="text-xs text-[#A8A49B]">
                Hardware, software versions, dataset hashes, model identifiers (unavailable checkpoint revisions are left explicitly unrecorded), and publication tables.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#A8A49B]">Publication Tables (CSV)</h3>
                <ul className="space-y-1 text-xs font-mono">
                  {(registry?.tables || []).map((t: string) => (
                    <li key={t} className="flex items-center justify-between py-1 border-b border-[#323633]/60 last:border-0">
                      <span className="truncate text-[#E9E6DF]">{t}</span>
                      <a href={api.getResearchTableUrl(t)} download={t} className="text-[#D6A76A] hover:underline flex-shrink-0">
                        CSV
                      </a>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#A8A49B]">Research Limitations</h3>
                <div className="max-h-96 overflow-y-auto pr-2">
                  <MarkdownView content={synthesis?.limitations_markdown || 'Limitations document unavailable.'} />
                </div>
              </div>
            </div>

            {registry?.reproducibility_markdown && (
              <div className="rounded border border-[#323633] bg-[#232624] p-4 space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#A8A49B]">Reproducibility Guide</h3>
                <div className="max-h-96 overflow-y-auto pr-2">
                  <MarkdownView content={registry.reproducibility_markdown} />
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {enlargedFigure && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={enlargedFigure.title}
          className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4"
          onClick={() => setEnlargedFigure(null)}
        >
          <div
            className="max-w-5xl w-full bg-[#232624] border border-[#4A504C] rounded p-4 space-y-3"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-[#E9E6DF]">{enlargedFigure.title}</h3>
              <div className="flex items-center gap-2">
                <a
                  href={enlargedFigure.url}
                  download={enlargedFigure.filename}
                  className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded bg-[#2C302D] hover:bg-[#313633] text-[#E9E6DF] border border-[#4A504C]"
                >
                  <Download className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>SVG</span>
                </a>
                <button
                  type="button"
                  onClick={() => setEnlargedFigure(null)}
                  className="p-1.5 rounded bg-[#2C302D] hover:bg-[#313633] text-[#E9E6DF] border border-[#4A504C]"
                  aria-label="Close enlarged figure"
                >
                  <X className="w-4 h-4" aria-hidden="true" />
                </button>
              </div>
            </div>
            <div className="rounded border border-[#323633] bg-[#FFFFFF] p-3 max-h-[78vh] overflow-auto">
              <img src={enlargedFigure.url} alt={enlargedFigure.alt} className="w-full h-auto object-contain mx-auto" />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
