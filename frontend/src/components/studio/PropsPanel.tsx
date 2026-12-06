import React, { useRef, useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { PropCategory, PropRecord } from '../../types';
import { Button } from '../common/Button';
import { StatusIndicator } from '../common/StatusIndicator';
import { EmptyState } from '../common/EmptyState';
import {
  Box,
  DownloadCloud,
  UploadCloud,
  Plus,
  Trash2,
  Eye,
  Download,
  Edit3,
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

function getMethodLabel(prop: PropRecord): string {
  if (prop.model_id?.includes('billboard')) return 'Billboard';
  if (prop.model_id?.includes('extrusion')) return 'Silhouette extrusion';
  if (prop.provenance === 'ai_reconstructed_prop') return 'TripoSR';
  return 'Unbuilt';
}

export const PropsPanel: React.FC = () => {
  const {
    activeProject,
    activeTileset,
    propsList,
    previewPropId,
    setPreviewPropId,
    setPreviewPropVariant,
    selectedPropId,
    setSelectedPropId,
    setSelectedEntity,
    refreshProps,
  } = useStudio();
  const { addToast } = useToast();

  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const resultInputRef = useRef<HTMLInputElement | null>(null);

  const [showAddForm, setShowAddForm] = useState(false);
  const [inputMode, setInputMode] = useState<'upload' | 'crop'>('upload');
  const [propName, setPropName] = useState('Dungeon Chest');
  const [category, setCategory] = useState<PropCategory>('Treasure chest');
  const [cropX, setCropX] = useState(0);
  const [cropY, setCropY] = useState(0);
  const [cropW, setCropW] = useState(16);
  const [cropH, setCropH] = useState(16);

  // TripoSR preprocessing & parameters (Nearest-neighbor 4x as suggested starting point)
  const [tripoPreproc, setTripoPreproc] = useState<'native' | 'nearest_4x' | 'bicubic_4x'>('nearest_4x');
  const [mcResolution, setMcResolution] = useState(192);
  const [seed, setSeed] = useState(42);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState('');

  const selectedProp = propsList.find((p) => p.id === selectedPropId) || propsList[0] || null;

  const handleUploadFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject) return;
    try {
      setBusyAction('upload');
      const fd = new FormData();
      fd.append('file', file);
      fd.append('name', propName.trim() || file.name.replace(/\.png$/i, ''));
      fd.append('category', category);
      fd.append('preserve_transparency', 'true');
      fd.append('center_object', 'true');
      fd.append('padding_px', '8');
      fd.append('upscale_factor', tripoPreproc === 'native' ? '1' : '4');
      const created = await api.uploadProp(activeProject.id, fd);
      await refreshProps();
      setSelectedPropId(created.id);
      setSelectedEntity('prop');
      setShowAddForm(false);
      addToast({ type: 'success', title: 'Prop sprite added', message: created.name });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Upload failed', message: err?.message || 'Could not upload sprite.' });
    } finally {
      setBusyAction(null);
      e.target.value = '';
    }
  };

  const handleCropFromTileset = async () => {
    if (!activeProject) return;
    try {
      setBusyAction('crop');
      const created = await api.cropPropFromTileset(activeProject.id, {
        name: propName.trim() || 'Cropped Prop',
        category,
        source_kind: 'original_tileset',
        x: cropX,
        y: cropY,
        width: cropW,
        height: cropH,
        preserve_transparency: true,
        center_object: true,
        padding_px: 8,
        upscale_factor: tripoPreproc === 'native' ? 1 : 4,
      });
      await refreshProps();
      setSelectedPropId(created.id);
      setSelectedEntity('prop');
      setShowAddForm(false);
      addToast({ type: 'success', title: 'Prop cropped', message: created.name });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Crop failed', message: err?.message || 'Could not crop prop.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleGenerateBaseline = async (prop: PropRecord, method: 'billboard' | 'extrusion') => {
    if (!activeProject) return;
    try {
      setBusyAction(method);
      await api.generatePropBaseline(activeProject.id, prop.id, method);
      await refreshProps();
      setPreviewPropId(prop.id);
      setPreviewPropVariant('original');
      addToast({ type: 'success', title: `${method === 'billboard' ? 'Billboard' : 'Extrusion'} built`, message: prop.name });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Generation failed', message: err?.message || 'Baseline prop failed.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleExportTripo = async (prop: PropRecord) => {
    if (!activeProject) return;
    try {
      setBusyAction('export');
      const { blob, filename } = await api.exportPropBundle(activeProject.id, prop.id, {
        mc_resolution: mcResolution,
        seed,
        preprocessing_mode: tripoPreproc,
        upscale_factor: tripoPreproc === 'native' ? 1 : 4,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      addToast({ type: 'success', title: 'TripoSR job exported', message: filename });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Export failed', message: err?.message || 'Could not export TripoSR job.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleImportTripo = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject || !selectedProp) return;
    try {
      setBusyAction('import');
      await api.importPropBundle(activeProject.id, selectedProp.id, file);
      await refreshProps();
      setPreviewPropId(selectedProp.id);
      setPreviewPropVariant('original');
      addToast({ type: 'success', title: 'TripoSR mesh imported', message: selectedProp.name });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Import failed', message: err?.message || 'Invalid TripoSR result bundle.' });
    } finally {
      setBusyAction(null);
      e.target.value = '';
    }
  };

  const handlePlace = async (prop: PropRecord) => {
    if (!activeProject) return;
    try {
      setBusyAction('place');
      await api.createPropInstance(activeProject.id, {
        prop_id: prop.id,
        label: prop.name,
        pos_x: 3.5,
        pos_y: 0.25,
        pos_z: 3.5,
      });
      await refreshProps();
      addToast({ type: 'success', title: 'Prop placed in scene', message: prop.name });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Placement failed', message: err?.message || 'Could not place prop.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleRenameSubmit = async (prop: PropRecord) => {
    if (!activeProject || !renameValue.trim()) {
      setRenamingId(null);
      return;
    }
    try {
      await api.renameProp(activeProject.id, prop.id, renameValue.trim());
      await refreshProps();
      setRenamingId(null);
    } catch (err: any) {
      addToast({ type: 'error', title: 'Rename failed', message: err?.message });
    }
  };

  const handleDelete = async (prop: PropRecord) => {
    if (!activeProject) return;
    try {
      setBusyAction('delete');
      await api.deleteProp(activeProject.id, prop.id);
      if (previewPropId === prop.id) setPreviewPropId(null);
      if (selectedPropId === prop.id) setSelectedPropId(null);
      await refreshProps();
      addToast({ type: 'info', title: 'Prop removed', message: prop.name });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Delete failed', message: err?.message });
    } finally {
      setBusyAction(null);
    }
  };

  if (!activeProject) {
    return <div className="text-xs text-[#A8A49B]">Select a project to manage props.</div>;
  }

  return (
    <div className="space-y-3.5">
      {/* Header + Add Prop Toggle */}
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
          Prop Asset Library ({propsList.length})
        </h3>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => setShowAddForm(!showAddForm)}
          icon={<Plus className="w-3.5 h-3.5" />}
        >
          {showAddForm ? 'Close' : 'Add prop'}
        </Button>
      </div>

      {/* Add Prop Drawer/Section */}
      {showAddForm && (
        <div className="p-2.5 rounded border border-[#4A504C] bg-[#171918] space-y-2.5">
          <div className="grid grid-cols-2 gap-1 bg-[#232624] p-0.5 rounded border border-[#323633]">
            <button
              type="button"
              onClick={() => setInputMode('upload')}
              className={`py-1 text-[11px] rounded font-medium ${
                inputMode === 'upload' ? 'bg-[#2C302D] text-[#D6A76A]' : 'text-[#A8A49B]'
              }`}
            >
              PNG upload
            </button>
            <button
              type="button"
              onClick={() => setInputMode('crop')}
              disabled={!activeTileset}
              className={`py-1 text-[11px] rounded font-medium ${
                inputMode === 'crop' ? 'bg-[#2C302D] text-[#D6A76A]' : !activeTileset ? 'text-[#5F5C55]' : 'text-[#A8A49B]'
              }`}
            >
              Tileset crop
            </button>
          </div>

          <div className="grid grid-cols-2 gap-1.5">
            <input
              type="text"
              aria-label="Prop name"
              value={propName}
              onChange={(e) => setPropName(e.target.value)}
              placeholder="Prop name"
              className="h-7 px-2 rounded bg-[#232624] border border-[#323633] text-xs text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
            />
            <select
              aria-label="Prop category"
              value={category}
              onChange={(e) => setCategory(e.target.value as PropCategory)}
              className="h-7 px-1.5 rounded bg-[#232624] border border-[#323633] text-xs text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c} className="bg-[#232624]">{c}</option>
              ))}
            </select>
          </div>

          {inputMode === 'upload' ? (
            <>
              <input ref={uploadInputRef} type="file" accept=".png,image/png" onChange={handleUploadFile} className="hidden" aria-label="Upload isolated prop PNG" />
              <Button
                variant="primary"
                size="sm"
                className="w-full"
                isLoading={busyAction === 'upload'}
                onClick={() => uploadInputRef.current?.click()}
                icon={<UploadCloud className="w-3.5 h-3.5" />}
              >
                Select sprite PNG
              </Button>
            </>
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-4 gap-1 text-[11px] font-mono">
                <input type="number" aria-label="Crop X" value={cropX} onChange={(e) => setCropX(+e.target.value || 0)} className="h-7 px-1.5 rounded bg-[#232624] border border-[#323633] text-[#E9E6DF]" placeholder="X" />
                <input type="number" aria-label="Crop Y" value={cropY} onChange={(e) => setCropY(+e.target.value || 0)} className="h-7 px-1.5 rounded bg-[#232624] border border-[#323633] text-[#E9E6DF]" placeholder="Y" />
                <input type="number" aria-label="Crop Width" value={cropW} onChange={(e) => setCropW(+e.target.value || 16)} className="h-7 px-1.5 rounded bg-[#232624] border border-[#323633] text-[#E9E6DF]" placeholder="W" />
                <input type="number" aria-label="Crop Height" value={cropH} onChange={(e) => setCropH(+e.target.value || 16)} className="h-7 px-1.5 rounded bg-[#232624] border border-[#323633] text-[#E9E6DF]" placeholder="H" />
              </div>
              <Button variant="primary" size="sm" className="w-full" isLoading={busyAction === 'crop'} onClick={handleCropFromTileset}>
                Crop from tileset
              </Button>
            </div>
          )}
        </div>
      )}

      {/* Compact Prop Asset Browser */}
      {propsList.length === 0 ? (
        <EmptyState
          icon={<Box className="w-5 h-5" />}
          title="No props in project"
          description="Upload an isolated sprite PNG or crop a tile to build billboard, extruded, or TripoSR props."
        />
      ) : (
        <ul className="divide-y divide-[#323633] border border-[#323633] rounded bg-[#171918] overflow-hidden">
          {propsList.map((prop) => {
            const isSelected = selectedProp?.id === prop.id;
            const isPreviewing = previewPropId === prop.id;
            const tris = prop.geometry_stats?.triangle_count || 0;
            return (
              <li key={prop.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedPropId(prop.id);
                    setSelectedEntity('prop');
                  }}
                  className={`w-full p-2 flex items-center gap-2.5 text-left transition-colors ${
                    isSelected ? 'bg-[#D6A76A]/15' : 'hover:bg-[#232624]'
                  }`}
                >
                  <img
                    src={prop.source_image_url}
                    alt={prop.name}
                    className="w-8 h-8 rounded-sm border border-[#323633] bg-[#232624] object-contain [image-rendering:pixelated] flex-shrink-0"
                  />
                  <div className="flex-1 min-w-0">
                    <div className="text-xs font-medium text-[#E9E6DF] truncate">{prop.name}</div>
                    <div className="text-[11px] font-mono text-[#A8A49B] flex items-center gap-1.5 truncate">
                      <span>{getMethodLabel(prop)}</span>
                      {tris > 0 && <span>· {tris.toLocaleString()} tris</span>}
                    </div>
                  </div>
                  <StatusIndicator
                    tone={isPreviewing ? 'warning' : prop.mesh_url ? 'success' : 'neutral'}
                    label={isPreviewing ? 'Preview' : prop.mesh_url ? 'Ready' : 'Sprite'}
                    compact
                  />
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {/* Contextual Actions & Reconstruction for Selected Prop */}
      {selectedProp && (
        <div className="pt-3 border-t border-[#323633] space-y-3">
          <div className="flex items-center justify-between gap-2">
            {renamingId === selectedProp.id ? (
              <div className="flex-1 flex gap-1">
                <input
                  type="text"
                  aria-label="New prop name"
                  value={renameValue}
                  onChange={(e) => setRenameValue(e.target.value)}
                  className="flex-1 h-7 px-2 rounded bg-[#171918] border border-[#D6A76A] text-xs text-[#E9E6DF]"
                />
                <Button variant="primary" size="sm" onClick={() => handleRenameSubmit(selectedProp)}>Save</Button>
              </div>
            ) : (
              <>
                <div className="text-xs font-semibold text-[#E9E6DF] truncate">{selectedProp.name}</div>
                <div className="flex items-center gap-1 flex-shrink-0">
                  <button
                    type="button"
                    aria-label={`Rename ${selectedProp.name}`}
                    onClick={() => {
                      setRenamingId(selectedProp.id);
                      setRenameValue(selectedProp.name);
                    }}
                    className="p-1.5 rounded text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#171918]"
                  >
                    <Edit3 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${selectedProp.name}`}
                    onClick={() => handleDelete(selectedProp)}
                    className="p-1.5 rounded text-[#A8A49B] hover:text-[#E07A70] hover:bg-[#171918]"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </>
            )}
          </div>

          {/* Primary Prop Actions */}
          <div className="grid grid-cols-3 gap-1.5">
            <Button
              variant={previewPropId === selectedProp.id ? 'primary' : 'secondary'}
              size="sm"
              disabled={!selectedProp.mesh_url}
              onClick={() => {
                if (previewPropId === selectedProp.id) setPreviewPropId(null);
                else {
                  setPreviewPropId(selectedProp.id);
                  setPreviewPropVariant('original');
                }
              }}
              icon={<Eye className="w-3.5 h-3.5" />}
            >
              {previewPropId === selectedProp.id ? 'Exit' : 'Preview'}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={!selectedProp.mesh_url || busyAction === 'place'}
              onClick={() => handlePlace(selectedProp)}
            >
              Place
            </Button>
            {selectedProp.mesh_url ? (
              <a
                href={api.getPropMeshUrl(activeProject.id, selectedProp.id)}
                download={`${selectedProp.name.replace(/\s+/g, '_')}.glb`}
                className="inline-flex items-center justify-center gap-1 text-xs min-h-[32px] px-2 rounded bg-[#2C302D] hover:bg-[#313633] text-[#E9E6DF] border border-[#4A504C]"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" />
                <span>GLB</span>
              </a>
            ) : (
              <Button variant="secondary" size="sm" disabled>GLB</Button>
            )}
          </div>

          {/* Reconstruction Methods */}
          <div className="space-y-2 pt-2 border-t border-[#323633]">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
              Reconstruction Methods
            </div>
            <p className="text-[11px] text-[#A8A49B] leading-snug">
              Billboards &amp; extrusions preserve crisp 2D silhouettes locally; TripoSR estimates full 3D volume from a single sprite via Colab (quality depends on source sprite).
            </p>
            <div className="grid grid-cols-2 gap-1.5">
              <Button
                variant="secondary"
                size="sm"
                isLoading={busyAction === 'billboard'}
                onClick={() => handleGenerateBaseline(selectedProp, 'billboard')}
              >
                Billboard
              </Button>
              <Button
                variant="secondary"
                size="sm"
                isLoading={busyAction === 'extrusion'}
                onClick={() => handleGenerateBaseline(selectedProp, 'extrusion')}
              >
                Extrusion
              </Button>
            </div>

            {/* TripoSR Settings */}
            <div className="p-2.5 rounded border border-[#323633] bg-[#171918] space-y-2">
              <div className="text-[11px] font-medium text-[#E9E6DF]">TripoSR (Colab GPU)</div>
              <div className="grid grid-cols-3 gap-1">
                {([
                  { id: 'nearest_4x', label: 'Nearest 4x *' },
                  { id: 'native', label: 'Native' },
                  { id: 'bicubic_4x', label: 'Bicubic 4x' },
                ] as const).map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setTripoPreproc(opt.id)}
                    className={`py-1 px-1 rounded text-[10px] font-mono ${
                      tripoPreproc === opt.id
                        ? 'bg-[#2C302D] text-[#D6A76A] border border-[#4A504C]'
                        : 'text-[#A8A49B] hover:text-[#E9E6DF]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
              <p className="text-[10px] text-[#848078]">* Nearest 4x suggested starting point for pixel art.</p>

              <div className="grid grid-cols-2 gap-1.5 text-[11px]">
                <div>
                  <label htmlFor="tripo-mc" className="block text-[#A8A49B] mb-0.5">MC Res</label>
                  <input
                    id="tripo-mc"
                    type="number"
                    value={mcResolution}
                    onChange={(e) => setMcResolution(parseInt(e.target.value) || 192)}
                    className="w-full h-7 px-2 rounded bg-[#232624] border border-[#323633] font-mono text-[#E9E6DF]"
                  />
                </div>
                <div>
                  <label htmlFor="tripo-seed" className="block text-[#A8A49B] mb-0.5">Seed</label>
                  <input
                    id="tripo-seed"
                    type="number"
                    value={seed}
                    onChange={(e) => setSeed(parseInt(e.target.value) || 42)}
                    className="w-full h-7 px-2 rounded bg-[#232624] border border-[#323633] font-mono text-[#E9E6DF]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-1.5 pt-1">
                <Button
                  variant="secondary"
                  size="sm"
                  isLoading={busyAction === 'export'}
                  onClick={() => handleExportTripo(selectedProp)}
                  icon={<DownloadCloud className="w-3.5 h-3.5" />}
                >
                  Export job
                </Button>
                <input ref={resultInputRef} type="file" accept=".zip" onChange={handleImportTripo} className="hidden" aria-label="Import TripoSR result bundle" />
                <Button
                  variant="secondary"
                  size="sm"
                  isLoading={busyAction === 'import'}
                  onClick={() => resultInputRef.current?.click()}
                  icon={<UploadCloud className="w-3.5 h-3.5" />}
                >
                  Import result
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
