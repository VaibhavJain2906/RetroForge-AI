import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { PropCategory, PropInstanceRecord, PropRecord } from '../../types';
import {
  Box,
  DownloadCloud,
  UploadCloud,
  Plus,
  Trash2,
  Eye,
  Copy,
  Download,
  Edit3,
  AlertTriangle,
  CheckCircle2,
  Clock,
} from 'lucide-react';

const CATEGORIES: PropCategory[] = [
  'Treasure chest',
  'Pillar',
  'Tree',
  'Rock',
  'Barrel',
  'Furniture',
  'Other',
];

export const PropsPanel: React.FC = () => {
  const {
    activeProject,
    activeTileset,
    activeSceneMode,
    propsList,
    propInstances,
    propProviders,
    previewPropId,
    setPreviewPropId,
    previewPropVariant,
    setPreviewPropVariant,
    selectedInstanceId,
    setSelectedInstanceId,
    refreshProps,
  } = useStudio();
  const { addToast } = useToast();

  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const resultInputRef = useRef<HTMLInputElement | null>(null);
  const [importTargetPropId, setImportTargetPropId] = useState<string | null>(null);

  // Input & Preprocessing state
  const [inputMode, setInputMode] = useState<'upload' | 'crop'>('upload');
  const [propName, setPropName] = useState<string>('Dungeon Chest');
  const [category, setCategory] = useState<PropCategory>('Treasure chest');
  const [cropSource, setCropSource] = useState<'original_tileset' | 'ai_enhanced_tileset'>('original_tileset');
  const [cropX, setCropX] = useState<number>(0);
  const [cropY, setCropY] = useState<number>(0);
  const [cropW, setCropW] = useState<number>(16);
  const [cropH, setCropH] = useState<number>(16);
  const [preserveAlpha, setPreserveAlpha] = useState<boolean>(true);
  const [centerObject, setCenterObject] = useState<boolean>(true);
  const [paddingPx, setPaddingPx] = useState<number>(8);
  const [upscaleFactor, setUpscaleFactor] = useState<number>(4);

  // Reconstruction settings
  const [mcResolution, setMcResolution] = useState<number>(192);
  const [seed, setSeed] = useState<number>(42);
  const [busyId, setBusyId] = useState<string | null>(null);

  // Stage 07: Variants, Collisions, and Explicit Scene Config
  const [variantsByProp, setVariantsByProp] = useState<Record<string, any[]>>({});
  const [customBudget, setCustomBudget] = useState<number>(2500);
  const [collisionInfo, setCollisionInfo] = useState<any | null>(null);
  const [sceneConfig, setSceneConfig] = useState<{
    base_color_source: string;
    normal_source: string;
    prop_variants: Record<string, string>;
    available_sources?: { ai_enhanced_tileset?: boolean; learned_relative_depth?: boolean };
  }>({
    base_color_source: 'original_tileset',
    normal_source: 'sobel_pseudo_relief',
    prop_variants: {},
  });

  const refreshStage07 = useCallback(async () => {
    if (!activeProject) return;
    try {
      const [cfg, col] = await Promise.all([
        api.getSceneConfig(activeProject.id),
        api.checkPropCollisions(activeProject.id),
      ]);
      setSceneConfig(cfg);
      setCollisionInfo(col);
      const readyProps = propsList.filter((p) => p.availability_status === 'ready');
      if (readyProps.length > 0) {
        const entries = await Promise.all(
          readyProps.map(async (p) => [p.id, await api.listPropVariants(activeProject.id, p.id)] as const)
        );
        setVariantsByProp(Object.fromEntries(entries));
      }
    } catch {
      // Non-fatal
    }
  }, [activeProject, propsList]);

  useEffect(() => {
    refreshStage07();
  }, [refreshStage07, propInstances.length]);

  const handleOptimizeProp = async (propId: string, variantName: string, targetTris: number) => {
    if (!activeProject) return;
    try {
      setBusyId(`opt_${propId}`);
      const res = await api.optimizePropMesh(activeProject.id, propId, variantName, targetTris);
      await refreshStage07();
      addToast({
        type: 'success',
        title: 'Mesh Variant Built',
        message: `${variantName}: ${res.achieved_triangles.toLocaleString()} tris (${res.runtime_ms} ms)`,
      });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Optimization Failed', message: err.message });
    } finally {
      setBusyId(null);
    }
  };

  const handleUpdateSceneCfg = async (patch: Partial<typeof sceneConfig>) => {
    if (!activeProject) return;
    const next = { ...sceneConfig, ...patch };
    try {
      const saved = await api.updateSceneConfig(activeProject.id, {
        base_color_source: next.base_color_source,
        normal_source: next.normal_source,
        prop_variants: next.prop_variants || {},
      });
      setSceneConfig(saved);
      addToast({ type: 'success', title: 'Scene Config Saved', message: `${saved.base_color_source} + ${saved.normal_source}` });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Invalid Scene Config', message: err.message });
    }
  };

  const selectedInstance: PropInstanceRecord | undefined = propInstances.find(
    (i) => i.id === selectedInstanceId
  );

  const handleUploadFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject) return;
    try {
      setBusyId('upload');
      const fd = new FormData();
      fd.append('file', file);
      fd.append('name', propName || file.name.replace(/\.png$/i, ''));
      fd.append('category', category);
      fd.append('preserve_transparency', String(preserveAlpha));
      fd.append('center_object', String(centerObject));
      fd.append('padding_px', String(paddingPx));
      fd.append('preserve_aspect_ratio', 'true');
      fd.append('upscale_factor', String(upscaleFactor));
      fd.append('remove_background', 'false');
      await api.uploadProp(activeProject.id, fd);
      await refreshProps();
      addToast({ type: 'success', title: 'Prop Uploaded', message: `${propName} preprocessed and added.` });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Prop Upload Failed', message: err.message });
    } finally {
      setBusyId(null);
      if (uploadInputRef.current) uploadInputRef.current.value = '';
    }
  };

  const handleCropFromTileset = async () => {
    if (!activeProject) return;
    try {
      setBusyId('crop');
      await api.cropPropFromTileset(activeProject.id, {
        name: propName || 'Cropped Prop',
        category,
        source_kind: cropSource,
        x: cropX,
        y: cropY,
        width: cropW,
        height: cropH,
        preserve_transparency: preserveAlpha,
        center_object: centerObject,
        padding_px: paddingPx,
        preserve_aspect_ratio: true,
        upscale_factor: upscaleFactor,
        remove_background: false,
      });
      await refreshProps();
      addToast({ type: 'success', title: 'Prop Cropped', message: 'Tileset region preprocessed and added.' });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Crop Failed', message: err.message });
    } finally {
      setBusyId(null);
    }
  };

  const handleExportBundle = async (prop: PropRecord) => {
    if (!activeProject) return;
    try {
      setBusyId(prop.id);
      const { blob, filename } = await api.exportPropBundle(activeProject.id, prop.id, {
        model_id: 'stabilityai/TripoSR',
        checkpoint_revision: 'main',
        mc_resolution: mcResolution,
        chunk_size: 8192,
        seed,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      addToast({ type: 'success', title: 'Prop Job Exported', message: filename });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Export Failed', message: err.message });
    } finally {
      setBusyId(null);
    }
  };

  const handleImportResult = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject || !importTargetPropId) return;
    try {
      setBusyId(importTargetPropId);
      const res = await api.importPropBundle(activeProject.id, importTargetPropId, file);
      await refreshProps();
      addToast({
        type: 'success',
        title: 'Prop Mesh Imported',
        message: `${res.geometry_stats.triangle_count} tris (${res.provenance})`,
      });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Prop Import Rejected', message: err.message });
    } finally {
      setBusyId(null);
      setImportTargetPropId(null);
      if (resultInputRef.current) resultInputRef.current.value = '';
    }
  };

  const handleRename = async (prop: PropRecord) => {
    if (!activeProject) return;
    const next = window.prompt('Rename prop asset:', prop.name);
    if (!next || next.trim() === prop.name) return;
    await api.renameProp(activeProject.id, prop.id, next.trim());
    await refreshProps();
  };

  const handleDeleteProp = async (prop: PropRecord) => {
    if (!activeProject) return;
    if (!window.confirm(`Delete prop "${prop.name}" and its placed instances?`)) return;
    if (previewPropId === prop.id) setPreviewPropId(null);
    await api.deleteProp(activeProject.id, prop.id);
    await refreshProps();
  };

  const handlePlaceInScene = async (prop: PropRecord) => {
    if (!activeProject) return;
    try {
      const spawn = await api.getSuggestedPropPlacement(activeProject.id);
      const created = await api.createPropInstance(activeProject.id, {
        prop_id: prop.id,
        label: prop.name,
        pos_x: spawn.pos_x,
        pos_y: spawn.pos_y,
        pos_z: spawn.pos_z,
        rot_x: 0.0,
        rot_y: 0.0,
        rot_z: 0.0,
        scale_x: 1.0,
        scale_y: 1.0,
        scale_z: 1.0,
        grid_x: spawn.grid_x,
        grid_y: spawn.grid_y,
        ground_aligned: true,
      });
      await refreshProps();
      setPreviewPropId(null);
      setSelectedInstanceId(created.id);
      addToast({ type: 'success', title: 'Prop Placed', message: `${prop.name} placed at walkable cell (${spawn.grid_x}, ${spawn.grid_y}).` });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Placement Failed', message: err.message });
    }
  };

  const handleUpdateInstance = async (patch: Record<string, any>) => {
    if (!activeProject || !selectedInstance) return;
    await api.updatePropInstance(activeProject.id, selectedInstance.id, patch);
    await refreshProps();
  };

  const handleDuplicateInstance = async (inst: PropInstanceRecord) => {
    if (!activeProject) return;
    const dup = await api.createPropInstance(activeProject.id, {
      prop_id: inst.prop_id,
      label: `${inst.label} (Copy)`,
      pos_x: inst.pos_x + 1.0,
      pos_y: inst.pos_y,
      pos_z: inst.pos_z,
      rot_x: inst.rot_x,
      rot_y: inst.rot_y,
      rot_z: inst.rot_z,
      scale_x: inst.scale_x,
      scale_y: inst.scale_y,
      scale_z: inst.scale_z,
      ground_aligned: inst.ground_aligned,
    });
    await refreshProps();
    setSelectedInstanceId(dup.id);
  };

  const handleDeleteInstance = async (inst: PropInstanceRecord) => {
    if (!activeProject) return;
    if (selectedInstanceId === inst.id) setSelectedInstanceId(null);
    await api.deletePropInstance(activeProject.id, inst.id);
    await refreshProps();
  };

  const provenanceBadge = (prop: PropRecord) => {
    if (prop.availability_status === 'pending') {
      return <Badge variant="warning"><Clock className="w-2.5 h-2.5 mr-1" />Pending</Badge>;
    }
    if (prop.provenance === 'synthetic_test_fixture') {
      return <Badge variant="warning"><AlertTriangle className="w-2.5 h-2.5 mr-1" />Synthetic Fixture</Badge>;
    }
    if (prop.provenance === 'ai_reconstructed_prop') {
      return <Badge variant="healthy"><CheckCircle2 className="w-2.5 h-2.5 mr-1" />AI Reconstructed</Badge>;
    }
    return <Badge variant="neutral">{prop.provenance}</Badge>;
  };

  return (
    <div className="space-y-4">
      <input
        ref={uploadInputRef}
        type="file"
        accept="image/png"
        className="hidden"
        onChange={handleUploadFile}
      />
      <input
        ref={resultInputRef}
        type="file"
        accept=".zip"
        className="hidden"
        onChange={handleImportResult}
      />

      {/* Provider Availability */}
      <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1.5">
        <div className="text-[11px] font-semibold text-slate-300 flex items-center gap-1.5">
          <Box className="w-3.5 h-3.5 text-cyan-400" />
          3D Prop Reconstruction Providers
        </div>
        {propProviders.map((prov) => (
          <div key={prov.id} className="text-[10px] flex items-center justify-between gap-2 text-slate-400">
            <span className="truncate">{prov.name}</span>
            <Badge variant={prov.available ? 'healthy' : 'neutral'}>
              {prov.available ? 'Ready' : 'Unavailable'}
            </Badge>
          </div>
        ))}
      </div>

      {/* Prop Input & Preprocessing */}
      <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 space-y-2.5">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold text-slate-200">1. Add Prop Source</span>
          <div className="flex gap-1">
            <button
              onClick={() => setInputMode('upload')}
              className={`px-2 py-0.5 text-[10px] rounded ${inputMode === 'upload' ? 'bg-cyan-500/20 text-cyan-300' : 'text-slate-400'}`}
            >
              PNG Upload
            </button>
            <button
              onClick={() => setInputMode('crop')}
              className={`px-2 py-0.5 text-[10px] rounded ${inputMode === 'crop' ? 'bg-cyan-500/20 text-cyan-300' : 'text-slate-400'}`}
            >
              Tileset Crop
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <input
            type="text"
            value={propName}
            onChange={(e) => setPropName(e.target.value)}
            placeholder="Prop name"
            className="px-2 py-1 text-xs rounded bg-slate-950 border border-slate-800 text-slate-200"
          />
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value as PropCategory)}
            className="px-2 py-1 text-xs rounded bg-slate-950 border border-slate-800 text-slate-200"
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-400">
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={preserveAlpha} onChange={(e) => setPreserveAlpha(e.target.checked)} />
            Preserve Alpha
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={centerObject} onChange={(e) => setCenterObject(e.target.checked)} />
            Center &amp; Crop
          </label>
          <label className="flex items-center justify-between gap-1">
            Pad(px)
            <input
              type="number"
              min={0}
              max={64}
              value={paddingPx}
              onChange={(e) => setPaddingPx(Number(e.target.value))}
              className="w-12 px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
            />
          </label>
          <label className="flex items-center justify-between gap-1">
            Upscale
            <input
              type="number"
              min={1}
              max={16}
              value={upscaleFactor}
              onChange={(e) => setUpscaleFactor(Number(e.target.value))}
              className="w-12 px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
            />
          </label>
        </div>

        {inputMode === 'upload' ? (
          <Button
            size="sm"
            variant="secondary"
            className="w-full"
            disabled={!activeProject || busyId === 'upload'}
            onClick={() => uploadInputRef.current?.click()}
            icon={<UploadCloud className="w-3.5 h-3.5" />}
          >
            {busyId === 'upload' ? 'Uploading...' : 'Upload Isolated PNG'}
          </Button>
        ) : (
          <div className="space-y-2">
            <select
              value={cropSource}
              onChange={(e) => setCropSource(e.target.value as any)}
              className="w-full px-2 py-1 text-xs rounded bg-slate-950 border border-slate-800 text-slate-200"
            >
              <option value="original_tileset">Original Tileset</option>
              <option value="ai_enhanced_tileset">AI Diffusion Tileset</option>
            </select>
            <div className="grid grid-cols-4 gap-1 text-[10px]">
              <input type="number" value={cropX} onChange={(e) => setCropX(Number(e.target.value))} placeholder="X" className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200" />
              <input type="number" value={cropY} onChange={(e) => setCropY(Number(e.target.value))} placeholder="Y" className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200" />
              <input type="number" value={cropW} onChange={(e) => setCropW(Number(e.target.value))} placeholder="W" className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200" />
              <input type="number" value={cropH} onChange={(e) => setCropH(Number(e.target.value))} placeholder="H" className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200" />
            </div>
            <Button
              size="sm"
              variant="secondary"
              className="w-full"
              disabled={!activeProject || !activeTileset || busyId === 'crop'}
              onClick={handleCropFromTileset}
              icon={<Plus className="w-3.5 h-3.5" />}
            >
              Crop &amp; Preprocess Prop
            </Button>
          </div>
        )}
      </div>

      {/* Reconstruction Settings */}
      <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 space-y-2">
        <div className="text-[11px] font-semibold text-slate-200">2. TripoSR Colab Settings</div>
        <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-400">
          <label className="flex flex-col gap-1">
            MC Resolution
            <input
              type="number"
              min={64}
              max={320}
              step={32}
              value={mcResolution}
              onChange={(e) => setMcResolution(Number(e.target.value))}
              className="px-2 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200"
            />
          </label>
          <label className="flex flex-col gap-1">
            Seed
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(Number(e.target.value))}
              className="px-2 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200"
            />
          </label>
        </div>
      </div>

      {/* Prop Asset Library */}
      <div className="space-y-2">
        <div className="text-[11px] font-semibold text-slate-200 flex items-center justify-between">
          <span>3. Prop Asset Library ({propsList.length})</span>
          {previewPropId && (
            <button
              onClick={() => setPreviewPropId(null)}
              className="text-[10px] text-cyan-400 hover:underline"
            >
              Exit Prop Preview
            </button>
          )}
        </div>

        <div className="space-y-2 max-h-52 overflow-y-auto pr-1">
          {propsList.map((prop) => (
            <div key={prop.id} className="p-2 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1.5">
              <div className="flex items-center gap-2">
                <img
                  src={prop.source_image_url}
                  alt={prop.name}
                  className="w-9 h-9 rounded bg-slate-950 border border-slate-800 object-contain"
                  style={{ imageRendering: 'pixelated' }}
                />
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-medium text-slate-200 truncate">{prop.name}</div>
                  <div className="flex items-center gap-1.5 mt-0.5 flex-wrap">
                    <span className="text-[10px] text-slate-500">{prop.category}</span>
                    {provenanceBadge(prop)}
                  </div>
                </div>
              </div>

              {prop.availability_status === 'ready' && (
                <div className="space-y-1.5">
                  <div className="text-[10px] text-slate-400">
                    {prop.geometry_stats.triangle_count.toLocaleString()} tris · {prop.geometry_stats.vertex_count.toLocaleString()} verts
                  </div>
                  <div className="flex flex-wrap gap-1">
                    <button
                      onClick={() => handleOptimizeProp(prop.id, 'render_ready', prop.geometry_stats.triangle_count)}
                      disabled={busyId === `opt_${prop.id}`}
                      className="px-1.5 py-0.5 text-[9px] rounded bg-slate-800 hover:bg-slate-700 text-sky-300"
                    >
                      +Normals
                    </button>
                    {[10000, 5000, 1000].map((budget) => (
                      <button
                        key={budget}
                        onClick={() => handleOptimizeProp(prop.id, `lod_${budget}`, budget)}
                        disabled={busyId === `opt_${prop.id}`}
                        className="px-1.5 py-0.5 text-[9px] rounded bg-slate-800 hover:bg-slate-700 text-amber-300"
                      >
                        {budget / 1000}k
                      </button>
                    ))}
                    <div className="flex items-center gap-0.5">
                      <input
                        type="number"
                        min={100}
                        max={100000}
                        value={customBudget}
                        onChange={(e) => setCustomBudget(Number(e.target.value))}
                        className="w-12 px-1 py-0.5 text-[9px] rounded bg-slate-950 border border-slate-800 text-slate-200"
                      />
                      <button
                        onClick={() => handleOptimizeProp(prop.id, 'custom', customBudget)}
                        disabled={busyId === `opt_${prop.id}`}
                        className="px-1 py-0.5 text-[9px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
                      >
                        Custom
                      </button>
                    </div>
                  </div>
                  {(variantsByProp[prop.id] || []).length > 1 && (
                    <div className="text-[9px] text-slate-400 space-y-1 bg-slate-950/70 p-1.5 rounded border border-slate-800">
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-semibold text-cyan-300">Viewport Preview:</span>
                        <select
                          aria-label={`Viewport Preview Variant ${prop.name}`}
                          value={previewPropVariant}
                          onChange={(e) => {
                            setPreviewPropVariant(e.target.value);
                            if (previewPropId !== prop.id) setPreviewPropId(prop.id);
                          }}
                          className="px-1 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-200 text-[9px]"
                        >
                          {(variantsByProp[prop.id] || []).map((v) => (
                            <option key={v.variant_name} value={v.variant_name}>
                              {v.variant_name} ({v.achieved_triangles.toLocaleString()} tris)
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-semibold text-amber-300">Export Variant (GLB):</span>
                        <select
                          aria-label={`Export Variant ${prop.name}`}
                          value={sceneConfig.prop_variants?.[prop.id] || 'original'}
                          onChange={(e) =>
                            handleUpdateSceneCfg({
                              prop_variants: { ...(sceneConfig.prop_variants || {}), [prop.id]: e.target.value },
                            })
                          }
                          className="px-1 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-200 text-[9px]"
                        >
                          {(variantsByProp[prop.id] || []).map((v) => (
                            <option key={v.variant_name} value={v.variant_name}>
                              {v.variant_name} ({v.achieved_triangles.toLocaleString()} tris)
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div className="flex flex-wrap gap-1">
                <button
                  onClick={() => handleExportBundle(prop)}
                  className="px-1.5 py-1 text-[10px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1"
                  title="Export .rfpjob.zip"
                >
                  <DownloadCloud className="w-3 h-3" /> Export Job
                </button>
                <button
                  onClick={() => {
                    setImportTargetPropId(prop.id);
                    resultInputRef.current?.click();
                  }}
                  className="px-1.5 py-1 text-[10px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1"
                  title="Import Result ZIP"
                >
                  <UploadCloud className="w-3 h-3" /> Import
                </button>
                {prop.availability_status === 'ready' && (
                  <>
                    <button
                      onClick={() => setPreviewPropId(previewPropId === prop.id ? null : prop.id)}
                      className={`px-1.5 py-1 text-[10px] rounded flex items-center gap-1 ${previewPropId === prop.id ? 'bg-cyan-500/20 text-cyan-300' : 'bg-slate-800 text-slate-200'}`}
                    >
                      <Eye className="w-3 h-3" /> Preview
                    </button>
                    <button
                      onClick={() => handlePlaceInScene(prop)}
                      className="px-1.5 py-1 text-[10px] rounded bg-emerald-600/20 text-emerald-300 hover:bg-emerald-600/30 flex items-center gap-1"
                    >
                      <Plus className="w-3 h-3" /> Place
                    </button>
                    {prop.mesh_url && (
                      <a
                        href={prop.mesh_url}
                        download={`${prop.id}.glb`}
                        className="px-1.5 py-1 text-[10px] rounded bg-slate-800 text-slate-200 flex items-center gap-1"
                      >
                        <Download className="w-3 h-3" /> GLB
                      </a>
                    )}
                  </>
                )}
                <button onClick={() => handleRename(prop)} className="px-1.5 py-1 text-[10px] rounded bg-slate-800 text-slate-400 hover:text-slate-200">
                  <Edit3 className="w-3 h-3" />
                </button>
                <button onClick={() => handleDeleteProp(prop)} className="px-1.5 py-1 text-[10px] rounded bg-slate-800 text-rose-400 hover:bg-rose-950/50">
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Scene Instances & Transform Inspector */}
      <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 space-y-2">
        <div className="text-[11px] font-semibold text-slate-200">
          4. Placed Scene Props ({propInstances.length})
        </div>
        {collisionInfo?.has_collision && (
          <div className="p-2 rounded bg-amber-950/40 border border-amber-700/50 text-[10px] text-amber-300 space-y-1">
            <div className="font-semibold flex items-center gap-1">
              <AlertTriangle className="w-3 h-3" /> Placement Collision Warning
            </div>
            {(collisionInfo.terrain_collisions || []).map((c: any, idx: number) => (
              <div key={idx}>{c.reason}</div>
            ))}
            {(collisionInfo.prop_collisions || []).map((c: any, idx: number) => (
              <div key={idx}>{c.reason}</div>
            ))}
            {collisionInfo.suggested_placement && selectedInstance && (
              <button
                onClick={() =>
                  handleUpdateInstance({
                    pos_x: collisionInfo.suggested_placement.pos_x,
                    pos_z: collisionInfo.suggested_placement.pos_z,
                    grid_x: collisionInfo.suggested_placement.grid_x,
                    grid_y: collisionInfo.suggested_placement.grid_y,
                  })
                }
                className="underline text-amber-200 hover:text-white"
              >
                Move selected to walkable ({collisionInfo.suggested_placement.grid_x}, {collisionInfo.suggested_placement.grid_y})
              </button>
            )}
          </div>
        )}
        {propInstances.map((inst) => (
          <div
            key={inst.id}
            onClick={() => setSelectedInstanceId(inst.id)}
            className={`p-1.5 rounded text-[11px] flex items-center justify-between cursor-pointer border ${
              selectedInstanceId === inst.id
                ? 'bg-cyan-500/10 border-cyan-500/40 text-cyan-200'
                : 'bg-slate-950/60 border-slate-800 text-slate-300'
            }`}
          >
            <span className="truncate">{inst.label}</span>
            <div className="flex items-center gap-1">
              <button onClick={(e) => { e.stopPropagation(); handleDuplicateInstance(inst); }} title="Duplicate" className="p-1 text-slate-400 hover:text-slate-200">
                <Copy className="w-3 h-3" />
              </button>
              <button onClick={(e) => { e.stopPropagation(); handleDeleteInstance(inst); }} title="Remove" className="p-1 text-rose-400 hover:text-rose-300">
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          </div>
        ))}

        {selectedInstance && (
          <div className="pt-2 border-t border-slate-800 space-y-1.5 text-[10px] text-slate-400">
            <div className="font-medium text-slate-200">Transform: {selectedInstance.label}</div>
            <div className="grid grid-cols-3 gap-1">
              <label>Pos X <input type="number" step="0.5" value={selectedInstance.pos_x} onChange={(e) => handleUpdateInstance({ pos_x: Number(e.target.value) })} className="w-full px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200" /></label>
              <label>Pos Y <input type="number" step="0.5" value={selectedInstance.pos_y} onChange={(e) => handleUpdateInstance({ pos_y: Number(e.target.value) })} className="w-full px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200" /></label>
              <label>Pos Z <input type="number" step="0.5" value={selectedInstance.pos_z} onChange={(e) => handleUpdateInstance({ pos_z: Number(e.target.value) })} className="w-full px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200" /></label>
              <label>Rot Y <input type="number" step="15" value={selectedInstance.rot_y} onChange={(e) => handleUpdateInstance({ rot_y: Number(e.target.value) })} className="w-full px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200" /></label>
              <label>Scale <input type="number" step="0.1" min="0.1" value={selectedInstance.scale_x} onChange={(e) => { const s = Number(e.target.value); handleUpdateInstance({ scale_x: s, scale_y: s, scale_z: s }); }} className="w-full px-1 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-200" /></label>
              <label className="flex items-center gap-1 pt-3"><input type="checkbox" checked={selectedInstance.ground_aligned} onChange={(e) => handleUpdateInstance({ ground_aligned: e.target.checked })} /> Ground</label>
            </div>
          </div>
        )}

        {activeProject && (
          <div className="pt-2 border-t border-slate-800 space-y-2">
            <div className="text-[10px] font-semibold text-slate-300">5. Explicit Scene Export Config</div>
            <div className="grid grid-cols-2 gap-1.5 text-[10px]">
              <select
                value={sceneConfig.base_color_source}
                onChange={(e) => handleUpdateSceneCfg({ base_color_source: e.target.value })}
                className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200"
              >
                <option value="original_tileset">Base: Original</option>
                {sceneConfig.available_sources?.ai_enhanced_tileset && (
                  <option value="ai_enhanced_tileset">Base: AI Diffusion</option>
                )}
              </select>
              <select
                value={sceneConfig.normal_source}
                onChange={(e) => handleUpdateSceneCfg({ normal_source: e.target.value })}
                className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-200"
              >
                <option value="none">Normals: None</option>
                <option value="sobel_pseudo_relief">Normals: Sobel</option>
                {sceneConfig.available_sources?.learned_relative_depth && (
                  <option value="learned_relative_depth">Normals: Learned Depth</option>
                )}
              </select>
            </div>
            <a
              href={api.getConfiguredCompleteSceneUrl(activeProject.id)}
              download={`${activeProject.id}_complete_scene.glb`}
              className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium"
            >
              <Download className="w-3.5 h-3.5" />
              Export Configured Scene GLB
            </a>
          </div>
        )}
      </div>
    </div>
  );
};
