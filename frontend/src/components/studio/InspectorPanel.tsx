import React, { useMemo } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Button } from '../common/Button';
import { Layers, Box, Copy, Trash2, ArrowDownToLine } from 'lucide-react';

export const InspectorPanel: React.FC = () => {
  const {
    activeProject,
    activeTileset,
    activeMap,
    currentJob,
    sceneStats,
    depthStatus,
    hasAiScene,
    activeSceneMode,
    normalDerivationMode,
    propsList,
    propInstances,
    previewPropId,
    previewPropVariant,
    selectedEntity,
    setSelectedEntity,
    selectedPropId,
    setSelectedPropId,
    selectedInstanceId,
    setSelectedInstanceId,
    refreshProps,
  } = useStudio();
  const { addToast } = useToast();

  const activeProp = useMemo(
    () => propsList.find((p) => p.id === (previewPropId || selectedPropId)) || null,
    [propsList, previewPropId, selectedPropId]
  );

  const selectedInstance = useMemo(
    () => propInstances.find((i) => i.id === selectedInstanceId) || null,
    [propInstances, selectedInstanceId]
  );

  // Derive real colors from actual tileset when available (zero hardcoded fake swatches)
  const extractedColors = useMemo(() => {
    if (!activeTileset?.tiles) return [];
    const seen = new Set<string>();
    const out: string[] = [];
    for (const t of activeTileset.tiles) {
      if (t.dominant_color && !seen.has(t.dominant_color)) {
        seen.add(t.dominant_color);
        out.push(t.dominant_color);
        if (out.length >= 8) break;
      }
    }
    return out;
  }, [activeTileset]);

  const handleUpdateTransform = async (patch: Record<string, any>) => {
    if (!activeProject || !selectedInstance) return;
    try {
      await api.updatePropInstance(activeProject.id, selectedInstance.id, patch);
      await refreshProps();
    } catch (err: any) {
      addToast({ type: 'error', title: 'Transform update failed', message: err?.message });
    }
  };

  const handleDuplicateInstance = async () => {
    if (!activeProject || !selectedInstance) return;
    try {
      await api.createPropInstance(activeProject.id, {
        prop_id: selectedInstance.prop_id,
        label: `${selectedInstance.label} Copy`,
        pos_x: (selectedInstance.pos_x || 0) + 1.0,
        pos_y: selectedInstance.pos_y || 0.25,
        pos_z: selectedInstance.pos_z || 0,
        rot_y: selectedInstance.rot_y || 0,
        scale_x: selectedInstance.scale_x || 1,
        scale_y: selectedInstance.scale_y || 1,
        scale_z: selectedInstance.scale_z || 1,
      });
      await refreshProps();
      addToast({ type: 'success', title: 'Instance duplicated' });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Duplicate failed', message: err?.message });
    }
  };

  const handleRemoveInstance = async () => {
    if (!activeProject || !selectedInstance) return;
    try {
      await api.deletePropInstance(activeProject.id, selectedInstance.id);
      setSelectedInstanceId(null);
      await refreshProps();
      addToast({ type: 'info', title: 'Instance removed' });
    } catch (err: any) {
      addToast({ type: 'error', title: 'Remove failed', message: err?.message });
    }
  };

  const isPropContext = Boolean(previewPropId) || selectedEntity === 'prop';

  return (
    <div className="w-full h-full bg-[#232624] flex flex-col z-10 select-none overflow-hidden">
      {/* Scene Hierarchy (Real Project Data) */}
      <div className="border-b border-[#323633] p-3 space-y-1.5 max-h-[38%] overflow-y-auto">
        <div className="flex items-center justify-between">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B] flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-[#D6A76A]" aria-hidden="true" />
            <span>Scene Hierarchy</span>
          </h3>
          <button
            type="button"
            onClick={() => {
              setSelectedEntity(null);
              setSelectedInstanceId(null);
            }}
            className="text-[11px] text-[#A8A49B] hover:text-[#E9E6DF]"
          >
            Overview
          </button>
        </div>

        <ul className="space-y-0.5 text-xs">
          <li>
            <button
              type="button"
              onClick={() => {
                setSelectedEntity('terrain');
                setSelectedInstanceId(null);
              }}
              className={`w-full px-2 py-1 rounded flex items-center justify-between text-left transition-colors ${
                selectedEntity === 'terrain' && !previewPropId
                  ? 'bg-[#D6A76A]/15 text-[#E9E6DF]'
                  : 'text-[#A8A49B] hover:bg-[#2C302D] hover:text-[#E9E6DF]'
              }`}
            >
              <span className="truncate font-medium">Terrain</span>
              <span className="font-mono text-[11px] text-[#848078]">
                {activeMap ? `${activeMap.width}×${activeMap.height}` : currentJob?.status === 'completed' ? '10×10' : 'Unbuilt'}
              </span>
            </button>

            {/* Actual map layers */}
            {activeMap?.layers && activeMap.layers.length > 0 && (
              <ul className="pl-4 mt-0.5 space-y-0.5 border-l border-[#323633] ml-2">
                {activeMap.layers.map((layer) => (
                  <li key={layer.name} className="px-2 py-0.5 text-[11px] text-[#A8A49B] flex justify-between">
                    <span className="truncate">{layer.name}</span>
                    <span className="font-mono text-[#848078]">{layer.elevation ?? 0}</span>
                  </li>
                ))}
              </ul>
            )}
          </li>

          {/* Placed Prop Instances */}
          {propInstances.map((inst) => {
            const isInstSelected = selectedInstanceId === inst.id && selectedEntity === 'prop';
            return (
              <li key={inst.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedEntity('prop');
                    setSelectedPropId(inst.prop_id);
                    setSelectedInstanceId(inst.id);
                  }}
                  className={`w-full px-2 py-1 rounded flex items-center justify-between gap-2 text-left transition-colors ${
                    isInstSelected
                      ? 'bg-[#D6A76A]/15 text-[#E9E6DF]'
                      : 'text-[#A8A49B] hover:bg-[#2C302D] hover:text-[#E9E6DF]'
                  }`}
                >
                  <span className="flex items-center gap-1.5 min-w-0">
                    <Box className="w-3 h-3 text-[#D6A76A] flex-shrink-0" aria-hidden="true" />
                    <span className="truncate">{inst.label || inst.prop_id}</span>
                  </span>
                  <span className="font-mono text-[10px] text-[#848078] flex-shrink-0">Prop</span>
                </button>
              </li>
            );
          })}
        </ul>
      </div>

      {/* Context-Sensitive Inspector */}
      <div className="flex-1 overflow-y-auto p-3.5 space-y-4 text-xs">
        {isPropContext && activeProp ? (
          /* PROP CONTEXT */
          <>
            <div className="flex items-center gap-2.5 pb-3 border-b border-[#323633]">
              <img
                src={activeProp.source_image_url}
                alt={activeProp.name}
                className="w-10 h-10 rounded border border-[#323633] bg-[#171918] object-contain [image-rendering:pixelated]"
              />
              <div className="min-w-0">
                <div className="text-[13px] font-semibold text-[#E9E6DF] truncate">{activeProp.name}</div>
                <div className="text-[11px] font-mono text-[#A8A49B]">
                  {activeProp.category} · {activeProp.provenance.replace(/_/g, ' ')}
                </div>
              </div>
            </div>

            <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] font-mono text-[11px] space-y-1">
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Variant</dt>
                <dd className="text-[#E9E6DF]">{previewPropId === activeProp.id ? previewPropVariant : 'original'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Triangles</dt>
                <dd className="text-[#E9E6DF]">
                  {(sceneStats && previewPropId === activeProp.id
                    ? sceneStats.triangles
                    : activeProp.geometry_stats?.triangle_count || 0
                  ).toLocaleString()}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Vertices</dt>
                <dd className="text-[#E9E6DF]">
                  {(sceneStats && previewPropId === activeProp.id
                    ? sceneStats.vertices
                    : activeProp.geometry_stats?.vertex_count || 0
                  ).toLocaleString()}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Material</dt>
                <dd className="text-[#E9E6DF]">
                  {activeProp.geometry_stats?.has_vertex_colors ? 'Vertex COLOR_0' : 'PBR Textured'}
                </dd>
              </div>
            </dl>

            {/* Instance Transform Controls */}
            {selectedInstance && (
              <section className="space-y-2.5 pt-2 border-t border-[#323633]">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
                  Instance Transform
                </div>
                <div className="grid grid-cols-3 gap-1.5 text-[11px] font-mono">
                  <div>
                    <label htmlFor="inst-px" className="block text-[#A8A49B] mb-0.5">Pos X</label>
                    <input
                      id="inst-px"
                      type="number"
                      step={0.25}
                      value={selectedInstance.pos_x}
                      onChange={(e) => handleUpdateTransform({ pos_x: parseFloat(e.target.value) || 0 })}
                      className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] text-[#E9E6DF]"
                    />
                  </div>
                  <div>
                    <label htmlFor="inst-py" className="block text-[#A8A49B] mb-0.5">Pos Y</label>
                    <input
                      id="inst-py"
                      type="number"
                      step={0.25}
                      value={selectedInstance.pos_y}
                      onChange={(e) => handleUpdateTransform({ pos_y: parseFloat(e.target.value) || 0 })}
                      className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] text-[#E9E6DF]"
                    />
                  </div>
                  <div>
                    <label htmlFor="inst-pz" className="block text-[#A8A49B] mb-0.5">Pos Z</label>
                    <input
                      id="inst-pz"
                      type="number"
                      step={0.25}
                      value={selectedInstance.pos_z}
                      onChange={(e) => handleUpdateTransform({ pos_z: parseFloat(e.target.value) || 0 })}
                      className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] text-[#E9E6DF]"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-1.5 text-[11px] font-mono">
                  <div>
                    <label htmlFor="inst-ry" className="block text-[#A8A49B] mb-0.5">Rot Y (°)</label>
                    <input
                      id="inst-ry"
                      type="number"
                      step={15}
                      value={selectedInstance.rot_y}
                      onChange={(e) => handleUpdateTransform({ rot_y: parseFloat(e.target.value) || 0 })}
                      className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] text-[#E9E6DF]"
                    />
                  </div>
                  <div>
                    <label htmlFor="inst-sc" className="block text-[#A8A49B] mb-0.5">Scale</label>
                    <input
                      id="inst-sc"
                      type="number"
                      step={0.1}
                      min={0.1}
                      value={selectedInstance.scale_x}
                      onChange={(e) => {
                        const s = Math.max(0.1, parseFloat(e.target.value) || 1);
                        handleUpdateTransform({ scale_x: s, scale_y: s, scale_z: s });
                      }}
                      className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] text-[#E9E6DF]"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-1.5 pt-1">
                  <Button variant="secondary" size="sm" onClick={() => handleUpdateTransform({ pos_y: 0 })} icon={<ArrowDownToLine className="w-3 h-3" />}>
                    Ground
                  </Button>
                  <Button variant="secondary" size="sm" onClick={handleDuplicateInstance} icon={<Copy className="w-3 h-3" />}>
                    Duplicate
                  </Button>
                  <Button variant="danger" size="sm" onClick={handleRemoveInstance} icon={<Trash2 className="w-3 h-3" />}>
                    Remove
                  </Button>
                </div>
              </section>
            )}
          </>
        ) : selectedEntity === 'terrain' ? (
          /* TERRAIN CONTEXT */
          <>
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
              Terrain Inspector
            </div>

            <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] font-mono text-[11px] space-y-1">
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Map dimensions</dt>
                <dd className="text-[#E9E6DF]">{activeMap ? `${activeMap.width}×${activeMap.height} tiles` : 'Not uploaded'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Terrain triangles</dt>
                <dd className="text-[#E9E6DF]">
                  {sceneStats?.terrainTriangles != null
                    ? sceneStats.terrainTriangles.toLocaleString()
                    : currentJob?.stats?.triangle_count != null
                    ? currentJob.stats.triangle_count.toLocaleString()
                    : 'Not measured'}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Terrain vertices</dt>
                <dd className="text-[#E9E6DF]">
                  {sceneStats?.terrainVertices != null
                    ? sceneStats.terrainVertices.toLocaleString()
                    : currentJob?.stats?.vertex_count != null
                    ? currentJob.stats.vertex_count.toLocaleString()
                    : 'Not measured'}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Material source</dt>
                <dd className="text-[#E9E6DF]">
                  {activeSceneMode === 'ai_enhanced' || (activeSceneMode === 'learned_depth' && hasAiScene)
                    ? 'Diffusion Enhanced'
                    : 'Original Tileset'}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Normal source</dt>
                <dd className="text-[#E9E6DF]">
                  {activeSceneMode === 'learned_depth' && depthStatus?.has_learned_normal
                    ? 'Learned Relative Depth'
                    : `Sobel (${normalDerivationMode === 'tile_aware' ? 'Tile-aware' : 'Atlas-wide'})`}
                </dd>
              </div>
            </dl>

            {/* Surface Channels (only real generated maps) */}
            {(depthStatus?.has_learned_normal || depthStatus?.has_depth_preview || hasAiScene) && (
              <section className="space-y-2 pt-2 border-t border-[#323633]">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
                  Surface Channels
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {activeProject && depthStatus?.has_learned_normal && (
                    <div className="space-y-1">
                      <img
                        src={`${api.getDepthNormalMapUrl(activeProject.id)}?t=${depthStatus.manifest?.job_id || ''}`}
                        alt="Learned Normal Map"
                        className="aspect-square w-full rounded border border-[#323633] bg-[#171918] object-cover [image-rendering:pixelated]"
                      />
                      <span className="block text-[10px] font-mono text-[#A8A49B] text-center">Learned Normal</span>
                    </div>
                  )}
                  {activeProject && depthStatus?.has_depth_preview && (
                    <div className="space-y-1">
                      <img
                        src={`${api.getDepthPreviewUrl(activeProject.id)}?t=${depthStatus.manifest?.job_id || ''}`}
                        alt="Relative Depth Map"
                        className="aspect-square w-full rounded border border-[#323633] bg-[#171918] object-cover [image-rendering:pixelated]"
                      />
                      <span className="block text-[10px] font-mono text-[#A8A49B] text-center">Relative Depth</span>
                    </div>
                  )}
                </div>
              </section>
            )}

            {/* Actual Extracted Tile Colors (only when derived from uploaded tileset) */}
            {extractedColors.length > 0 && (
              <section className="space-y-2 pt-2 border-t border-[#323633]">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
                  Tileset Dominant Colors
                </div>
                <div className="grid grid-cols-4 gap-1.5">
                  {extractedColors.map((hex) => (
                    <div key={hex} className="space-y-0.5 text-center">
                      <div className="h-6 rounded-sm border border-[#323633]" style={{ backgroundColor: hex }} />
                      <span className="block text-[10px] font-mono text-[#A8A49B]">{hex}</span>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </>
        ) : (
          /* SCENE OVERVIEW (Nothing Selected) */
          <div className="space-y-3">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B]">
              Scene Overview
            </div>
            <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] font-mono text-[11px] space-y-1">
              <div className="flex justify-between gap-2">
                <dt className="text-[#A8A49B]">Project</dt>
                <dd className="text-[#E9E6DF] truncate">{activeProject?.name || 'None'}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-[#A8A49B]">Props placed</dt>
                <dd className="text-[#E9E6DF]">{propInstances.length}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Terrain tris</dt>
                <dd className="text-[#E9E6DF]">{sceneStats?.terrainTriangles != null ? sceneStats.terrainTriangles.toLocaleString() : 'Unavailable'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Prop tris</dt>
                <dd className="text-[#E9E6DF]">{sceneStats?.propTriangles != null ? sceneStats.propTriangles.toLocaleString() : '0'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#A8A49B]">Total scene tris</dt>
                <dd className="text-[#D6A76A]">{sceneStats ? sceneStats.triangles.toLocaleString() : 'Unavailable'}</dd>
              </div>
            </dl>
            <p className="text-xs text-[#A8A49B]">
              Select Terrain or a Prop instance in the Scene Hierarchy to inspect geometry, materials, and transforms.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
