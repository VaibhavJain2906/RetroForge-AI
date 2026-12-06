import React, { useEffect, useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import { MetricValues, EvaluationRecord } from '../../types';
import { BeforeAfterSlider } from '../common/BeforeAfterSlider';
import { Badge } from '../common/Badge';
import { Button } from '../common/Button';
import { 
  Scale, 
  BarChart3, 
  CheckCircle2, 
  Layers, 
  Eye, 
  Download, 
  FileText,
  Activity,
  History,
  AlertTriangle,
  Info
} from 'lucide-react';

export const EvaluationView: React.FC = () => {
  const { activeProject } = useStudio();
  const [evaluation, setEvaluation] = useState<EvaluationRecord | null>(null);
  const [showDemoMetrics, setShowDemoMetrics] = useState<boolean>(false);
  const [experiments, setExperiments] = useState<any[]>([]);
  const [synthesis, setSynthesis] = useState<any | null>(null);

  useEffect(() => {
    api.getResearchSynthesis().then(setSynthesis).catch(() => setSynthesis(null));
  }, []);

  useEffect(() => {
    if (activeProject) {
      api.getEvaluation(activeProject.id)
        .then(setEvaluation)
        .catch(() => setEvaluation(null));
      api.syncResearchExperiments(activeProject.id)
        .then(() => api.listResearchExperiments(activeProject.id))
        .then(setExperiments)
        .catch(() => setExperiments([]));
    } else {
      setEvaluation(null);
      setExperiments([]);
    }
  }, [activeProject]);

  // Demo archetype reference data — clearly labeled for research schema illustration only
  const demoMetrics: MetricValues = {
    layout_iou: 1.0,
    ssim_texture_fidelity: 0.884,
    ciede2000_palette_distance: 2.85,
    polycount: 1200,
    generation_time_seconds: 0.42,
  };

  const displayedMetrics = evaluation?.evaluated && evaluation.metrics 
    ? evaluation.metrics 
    : showDemoMetrics 
    ? demoMetrics 
    : null;

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-7xl mx-auto w-full">
      {/* Header */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="text-xl font-black text-white tracking-tight">
              Research Evaluation & Benchmark Suite
            </h1>
            <Badge variant={evaluation?.evaluated ? 'healthy' : 'warning'}>
              {evaluation?.evaluated ? 'Empirical Benchmark Recorded' : 'Not Evaluated'}
            </Badge>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Empirical comparative framework evaluating spatial preservation (IoU), texture fidelity (SSIM), and color divergence (CIEDE2000 ΔE).
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <Badge variant="implemented">Control Baseline: CPU Procedural</Badge>
          <Badge variant="planned">Test Pipeline: GenAI Bundle</Badge>
        </div>
      </div>

      {/* Stage 08F Consolidated Research Synthesis (RQ1-RQ5) */}
      {synthesis && (
        <div className="space-y-4 p-5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-white flex items-center space-x-2">
                <BarChart3 className="w-4 h-4 text-emerald-400" />
                <span>Stage 08F Empirical Research Synthesis (RQ1–RQ5)</span>
              </h2>
              <p className="text-[11px] text-slate-400 mt-0.5">{synthesis.sample_note}</p>
            </div>
            <div className="flex items-center space-x-2">
              <a
                href={api.getResearchSynthesisExportUrl('csv')}
                className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 border border-slate-700"
              >
                Export Master CSV
              </a>
              <a
                href={api.getResearchSynthesisExportUrl('json')}
                className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 border border-slate-700"
              >
                Export Master JSON
              </a>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="font-bold text-emerald-400">RQ1: Procedural Culling (n=4 envs)</div>
              <p className="text-slate-300 mt-1 text-[11px]">
                Hidden-face culling reduces triangle count by 57.14%–72.79% with 0.0 geometric surface deviation and near-exact silhouette preservation.
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="font-bold text-amber-400">RQ2: Diffusion Retexturing (36 + 16 runs)</div>
              <p className="text-slate-300 mt-1 text-[11px]">
                Original: {synthesis.rq2_diffusion_original?.audit?.completed_unflagged_count}/36 unflagged ({synthesis.rq2_diffusion_original?.audit?.safety_filtered_count} safety-filtered).
                Pilot: {synthesis.rq2_diffusion_pilot?.audit?.completed_unflagged_count}/16 unflagged ({synthesis.rq2_diffusion_pilot?.audit?.safety_filtered_count} filtered).
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="font-bold text-sky-400">RQ3: Learned Depth & Normals (n=6)</div>
              <p className="text-slate-300 mt-1 text-[11px]">
                Tile-aware normal derivation shows boundary angular differences of {synthesis.rq3_depth?.boundary_summary?.whole_atlas?.boundary_mean_deg}° (whole-atlas) and {synthesis.rq3_depth?.boundary_summary?.individual_tile?.boundary_mean_deg}° (individual-tile) vs {synthesis.rq3_depth?.boundary_summary?.whole_atlas?.interior_mean_deg}°–{synthesis.rq3_depth?.boundary_summary?.individual_tile?.interior_mean_deg}° interior.
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="font-bold text-purple-400">RQ4: 3D Prop Reconstruction (n=3 props)</div>
              <p className="text-slate-300 mt-1 text-[11px]">
                Nearest 4x TripoSR improves front IoU on chest (0.970) and pillar (0.866) vs native; concave tree remains fragmented (0.370). Billboards &amp; extrusions preserve 2D silhouettes (0.970–0.999 IoU).
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="font-bold text-rose-400">RQ5: Mesh Optimization (n=9 meshes)</div>
              <p className="text-slate-300 mt-1 text-[11px]">
                5K LOD achieves 87.30% tri reduction, 83.36% size reduction, 0.000300 norm Chamfer, 0.9835 IoU (6/9 pass all 3 individual 5K criteria).
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="font-bold text-teal-400">Complete Scene Exports (4 variants)</div>
              <p className="text-slate-300 mt-1 text-[11px]">
                5K LOD reduces complete scene GLB size by 90.2% (4.06 MB → 406 KB) with verified shared mesh instancing.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Honest Status Banner */}
      {!evaluation?.evaluated && (
        <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-start space-x-3">
            <Info className="w-4 h-4 text-sky-400 flex-shrink-0 mt-0.5" />
            <div>
              <span className="font-bold text-slate-200">
                Project Evaluation Status: Not Evaluated
              </span>
              <p className="text-[11px] text-slate-400 mt-0.5">
                No empirical benchmark calculation has been executed for &quot;{activeProject?.name || 'current project'}&quot;. Automated evaluation scripts run in Phase 4.
              </p>
            </div>
          </div>

          <button
            onClick={() => setShowDemoMetrics(!showDemoMetrics)}
            className="text-xs text-purple-400 hover:text-purple-300 font-semibold underline self-start sm:self-center"
          >
            {showDemoMetrics ? 'Hide Demonstration Reference' : 'Preview Target Metric Schema'}
          </button>
        </div>
      )}

      {showDemoMetrics && !evaluation?.evaluated && (
        <div className="p-3 rounded-lg bg-amber-950/30 border border-amber-800/40 text-[11px] text-amber-300 flex items-center space-x-2">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>
            <strong>RESEARCH HONESTY NOTICE:</strong> Displaying theoretical target archetype schema for demonstration. These values do not represent experimental evidence for your project.
          </span>
        </div>
      )}

      {/* Interactive Split Comparison */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-2">
            <Eye className="w-4 h-4 text-sky-400" />
            <span>Visual Inspection Demonstration: 2D Pixel Art vs. 3D Surface Relief</span>
          </h2>
          <span className="text-[10px] text-slate-400 font-mono bg-slate-900 px-2 py-0.5 rounded border border-slate-800">
            Qualitative Visual Inspection
          </span>
        </div>

        <BeforeAfterSlider
          beforeLabel="Original 2D Pixel Art Tileset"
          afterLabel="Procedural 3D Surface Relief (Normal + Voxel Height)"
          beforeContent={
            <div className="w-full h-full bg-slate-900 flex items-center justify-center p-8">
              <div className="grid grid-cols-4 gap-2 w-72 h-72 p-4 bg-slate-950 rounded-xl border border-slate-800 shadow-inner">
                {Array.from({ length: 16 }).map((_, i) => (
                  <div
                    key={i}
                    className="rounded border border-slate-700/60 flex items-center justify-center text-[10px] font-mono text-white/90"
                    style={{
                      backgroundColor:
                        i % 5 === 0
                          ? '#0284c7'
                          : i % 3 === 0
                          ? '#0d9488'
                          : i % 2 === 0
                          ? '#64748b'
                          : '#475569',
                    }}
                  >
                    #{i}
                  </div>
                ))}
              </div>
            </div>
          }
          afterContent={
            <div className="w-full h-full bg-[#060913] flex items-center justify-center p-8">
              <div className="grid grid-cols-4 gap-2 w-72 h-72 p-4 bg-slate-950 rounded-xl border border-purple-500/30 shadow-[0_0_30px_rgba(139,92,246,0.15)]">
                {Array.from({ length: 16 }).map((_, i) => (
                  <div
                    key={i}
                    className="rounded border border-purple-400/40 flex items-center justify-center text-[10px] font-mono text-white shadow-lg"
                    style={{
                      background:
                        i % 5 === 0
                          ? 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)'
                          : i % 3 === 0
                          ? 'linear-gradient(135deg, #0d9488 0%, #0f766e 100%)'
                          : 'linear-gradient(135deg, #475569 0%, #1e293b 100%)',
                      boxShadow: 'inset 0 2px 4px rgba(255,255,255,0.2)',
                    }}
                  >
                    3D #{i}
                  </div>
                ))}
              </div>
            </div>
          }
        />
      </div>

      {/* Quantitative Research Telemetry Cards */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-2">
            <BarChart3 className="w-4 h-4 text-purple-400" />
            <span>Calculated Empirical Metrics</span>
          </h2>
          {displayedMetrics && showDemoMetrics && !evaluation?.evaluated && (
            <Badge variant="planned">Demonstration Archetype Schema</Badge>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {/* Layout IoU */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
            <span className="text-[11px] text-slate-400 font-medium">Layout IoU (RQ1)</span>
            <div className={`text-2xl font-black font-mono ${displayedMetrics ? 'text-sky-400' : 'text-slate-600'}`}>
              {displayedMetrics ? `${(displayedMetrics.layout_iou * 100).toFixed(1)}%` : 'Not evaluated'}
            </div>
            <p className="text-[10px] text-slate-500">
              Spatial grid occupancy preservation. Target: ≥ 95%
            </p>
          </div>

          {/* SSIM */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
            <span className="text-[11px] text-slate-400 font-medium">SSIM Fidelity (RQ2)</span>
            <div className={`text-2xl font-black font-mono ${displayedMetrics ? 'text-purple-400' : 'text-slate-600'}`}>
              {displayedMetrics ? displayedMetrics.ssim_texture_fidelity.toFixed(3) : 'Not evaluated'}
            </div>
            <p className="text-[10px] text-slate-500">
              Structural similarity vs. input. Target: ≥ 0.80
            </p>
          </div>

          {/* CIEDE2000 */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
            <span className="text-[11px] text-slate-400 font-medium">CIEDE2000 ΔE (RQ2)</span>
            <div className={`text-2xl font-black font-mono ${displayedMetrics ? 'text-emerald-400' : 'text-slate-600'}`}>
              {displayedMetrics ? displayedMetrics.ciede2000_palette_distance.toFixed(2) : 'Not evaluated'}
            </div>
            <p className="text-[10px] text-slate-500">
              Color divergence from palette. Target: ≤ 4.0
            </p>
          </div>

          {/* Polycount */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
            <span className="text-[11px] text-slate-400 font-medium">Polygon Budget</span>
            <div className={`text-2xl font-black font-mono ${displayedMetrics ? 'text-amber-400' : 'text-slate-600'}`}>
              {displayedMetrics ? displayedMetrics.polycount.toLocaleString() : 'Not evaluated'}
            </div>
            <p className="text-[10px] text-slate-500">
              Decimated triangle count. Target: &lt; 50,000
            </p>
          </div>

          {/* Latency */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
            <span className="text-[11px] text-slate-400 font-medium">Runtime Latency (RQ4)</span>
            <div className={`text-2xl font-black font-mono ${displayedMetrics ? 'text-rose-400' : 'text-slate-600'}`}>
              {displayedMetrics ? `${displayedMetrics.generation_time_seconds.toFixed(2)}s` : 'Not evaluated'}
            </div>
            <p className="text-[10px] text-slate-500">
              Local CPU execution time. Target: &lt; 5.0s
            </p>
          </div>
        </div>
      </div>

      {/* Benchmark Provenance Table */}
      <div className="space-y-3">
        <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-2">
          <History className="w-4 h-4 text-sky-400" />
          <span>Benchmark Registry & Provenance Audit</span>
        </h2>

        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400 font-mono text-[11px]">
                <tr>
                  <th className="py-3 px-4">Run Identifier</th>
                  <th className="py-3 px-4">Provenance Type</th>
                  <th className="py-3 px-4">Dataset Target</th>
                  <th className="py-3 px-4">Pipeline</th>
                  <th className="py-3 px-4">Layout IoU</th>
                  <th className="py-3 px-4">SSIM</th>
                  <th className="py-3 px-4">ΔE00</th>
                  <th className="py-3 px-4">Latency</th>
                  <th className="py-3 px-4">Scientific Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 font-mono text-[11px]">
                {/* Active Project Row */}
                <tr className="hover:bg-slate-800/40 transition-colors bg-sky-950/10">
                  <td className="py-3 px-4 font-bold text-sky-400">
                    {activeProject?.id ? `RUN-${activeProject.id.toUpperCase()}` : 'RUN-CURRENT'}
                  </td>
                  <td className="py-3 px-4 text-slate-300">
                    {evaluation?.evaluated ? 'Empirical Measurement' : 'Live Active Project'}
                  </td>
                  <td className="py-3 px-4 text-slate-300">{activeProject?.name || 'Default Project'}</td>
                  <td className="py-3 px-4 text-slate-200">CPU Procedural Baseline</td>
                  <td className="py-3 px-4 text-slate-400 font-bold">
                    {evaluation?.metrics ? `${(evaluation.metrics.layout_iou * 100).toFixed(1)}%` : '—'}
                  </td>
                  <td className="py-3 px-4 text-slate-400 font-bold">
                    {evaluation?.metrics ? evaluation.metrics.ssim_texture_fidelity.toFixed(3) : '—'}
                  </td>
                  <td className="py-3 px-4 text-slate-400">
                    {evaluation?.metrics ? evaluation.metrics.ciede2000_palette_distance.toFixed(2) : '—'}
                  </td>
                  <td className="py-3 px-4 text-slate-400">
                    {evaluation?.metrics ? `${evaluation.metrics.generation_time_seconds.toFixed(2)}s` : '—'}
                  </td>
                  <td className="py-3 px-4">
                    <Badge variant={evaluation?.evaluated ? 'healthy' : 'warning'}>
                      {evaluation?.evaluated ? 'Empirically Verified' : 'Awaiting Phase 4 Run'}
                    </Badge>
                  </td>
                </tr>

                {/* Demonstration Archetype Reference */}
                <tr className="hover:bg-slate-800/40 transition-colors opacity-75">
                  <td className="py-3 px-4 font-bold text-purple-400">DEMO-REF-001</td>
                  <td className="py-3 px-4 text-slate-400">Demonstration Archetype</td>
                  <td className="py-3 px-4 text-slate-400">Synthetic Dungeon 16x16</td>
                  <td className="py-3 px-4 text-slate-400">CPU Sobel Voxel Baseline</td>
                  <td className="py-3 px-4 text-slate-400">100.0%</td>
                  <td className="py-3 px-4 text-slate-400">0.884</td>
                  <td className="py-3 px-4 text-slate-400">2.85</td>
                  <td className="py-3 px-4 text-slate-400">0.42s</td>
                  <td className="py-3 px-4">
                    <Badge variant="planned">Demonstration Only</Badge>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Stage 07: Live Measured Experiment Registry */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-2">
            <BarChart3 className="w-4 h-4 text-emerald-400" />
            <span>Measured Experiment Registry ({experiments.length})</span>
          </h2>
          <div className="flex items-center gap-2">
            <a
              href={api.getResearchExportUrl(activeProject?.id, 'csv')}
              download="retroforge_experiments.csv"
              className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs inline-flex items-center gap-1"
            >
              <Download className="w-3.5 h-3.5" /> Export CSV
            </a>
            <a
              href={api.getResearchExportUrl(activeProject?.id, 'json')}
              download="retroforge_experiments.json"
              className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs inline-flex items-center gap-1"
            >
              <FileText className="w-3.5 h-3.5" /> Export JSON
            </a>
          </div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-950/60 border-b border-slate-800 text-[10px] font-bold text-slate-400 uppercase">
                <th className="py-2.5 px-3">Job ID</th>
                <th className="py-2.5 px-3">Type</th>
                <th className="py-2.5 px-3">Model / Algorithm</th>
                <th className="py-2.5 px-3">Runtime (s)</th>
                <th className="py-2.5 px-3">Triangles</th>
                <th className="py-2.5 px-3">Vertices</th>
                <th className="py-2.5 px-3">Size (B)</th>
                <th className="py-2.5 px-3">Provenance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 font-mono text-[11px]">
              {experiments.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-4 px-3 text-center text-slate-500">
                    No measured experiment records synced for this project yet.
                  </td>
                </tr>
              ) : (
                experiments.map((exp) => {
                  const m = exp.metrics || {};
                  const tris = m.triangle_count ?? 'Not measured';
                  const verts = m.vertex_count ?? 'Not measured';
                  const sz = m.file_size_bytes ?? m.glb_size_bytes ?? 'Not measured';
                  return (
                    <tr key={exp.id} className="hover:bg-slate-800/40">
                      <td className="py-2.5 px-3 text-sky-400">{exp.job_id}</td>
                      <td className="py-2.5 px-3 text-slate-200">{exp.experiment_type}</td>
                      <td className="py-2.5 px-3 text-slate-300">{exp.model_id || 'Not measured'}</td>
                      <td className="py-2.5 px-3 text-emerald-400">{exp.runtime_seconds > 0 ? exp.runtime_seconds.toFixed(3) : 'Not measured'}</td>
                      <td className="py-2.5 px-3 text-amber-400">{typeof tris === 'number' ? tris.toLocaleString() : tris}</td>
                      <td className="py-2.5 px-3 text-purple-400">{typeof verts === 'number' ? verts.toLocaleString() : verts}</td>
                      <td className="py-2.5 px-3 text-slate-300">{typeof sz === 'number' ? sz.toLocaleString() : sz}</td>
                      <td className="py-2.5 px-3">
                        <Badge variant={exp.is_historical ? 'healthy' : 'implemented'}>
                          {exp.provenance}{exp.is_historical ? ' (Historical)' : ''}
                        </Badge>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
