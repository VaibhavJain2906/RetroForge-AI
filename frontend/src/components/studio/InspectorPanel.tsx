import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import { Badge } from '../common/Badge';
import { 
  BarChart3, 
  Layers, 
  Box, 
  Palette, 
  Compass, 
  CheckCircle2, 
  Eye,
  SlidersHorizontal,
  Info,
  Sparkles
} from 'lucide-react';

export const InspectorPanel: React.FC = () => {
  const { activeProject, activeTileset, currentJob, sceneStats, depthStatus, previewPropId, activeSceneMode } = useStudio();

  // Synthetic or live palette swatches
  const paletteSwatches = [
    '#64748b', '#475569', '#334155', '#0d9488', 
    '#0f766e', '#b45309', '#0284c7', '#1e293b'
  ];

  const isLevelGenerated = currentJob?.status === 'completed';

  const trianglesDisplay = sceneStats 
    ? sceneStats.triangles.toLocaleString()
    : isLevelGenerated && currentJob?.stats?.triangle_count
    ? currentJob.stats.triangle_count.toLocaleString()
    : '480';

  const verticesDisplay = sceneStats
    ? sceneStats.vertices.toLocaleString()
    : isLevelGenerated && currentJob?.stats?.vertex_count
    ? currentJob.stats.vertex_count.toLocaleString()
    : '960';

  return (
    <div className="w-80 h-full bg-slate-900 border-l border-slate-800 flex flex-col z-10 select-none overflow-hidden">
      {/* Header */}
      <div className="h-12 border-b border-slate-800 px-4 flex items-center justify-between bg-slate-950/60">
        <div className="flex items-center space-x-2">
          <SlidersHorizontal className="w-4 h-4 text-sky-400" />
          <h3 className="text-xs font-bold text-slate-200 tracking-tight">Inspector &amp; Properties</h3>
        </div>
        <Badge variant={sceneStats ? 'healthy' : isLevelGenerated ? 'implemented' : 'planned'}>
          {sceneStats ? 'GLTFLoader Scene' : isLevelGenerated ? 'scene.glb Ready' : 'Demo Scene'}
        </Badge>
      </div>

      {/* Inspector Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-5 text-xs">
        {/* Geometric Statistics */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-300 flex items-center space-x-1.5">
              <Box className="w-3.5 h-3.5 text-sky-400" />
              <span>Geometric Mesh Provenance</span>
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block">Triangles</span>
              <span className="text-sm font-bold font-mono text-amber-400 mt-0.5 block">
                {trianglesDisplay}
              </span>
              <span className="text-[9px] text-slate-500">
                {previewPropId
                  ? 'Individual Prop Preview'
                  : sceneStats?.propTriangles
                  ? `Terrain: ${sceneStats.terrainTriangles?.toLocaleString()} + Props: ${sceneStats.propTriangles.toLocaleString()}`
                  : sceneStats
                  ? `Measured from ${activeSceneMode === 'learned_depth' ? 'scene_learned_depth.glb' : activeSceneMode === 'ai_enhanced' ? 'scene_ai_enhanced.glb' : 'scene.glb'}`
                  : 'Viewport demo voxels'}
              </span>
            </div>

            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block">Indexed Vertices</span>
              <span className="text-sm font-bold font-mono text-purple-400 mt-0.5 block">
                {verticesDisplay}
              </span>
              <span className="text-[9px] text-slate-500">
                {sceneStats ? 'BufferGeometry positions' : 'Viewport demo positions'}
              </span>
            </div>
          </div>

          <div className="p-2 rounded bg-slate-950 border border-slate-800/80 text-[10px] text-slate-400 flex items-start space-x-2">
            <Info className="w-3.5 h-3.5 text-sky-400 flex-shrink-0 mt-0.5" />
            <span>
              <strong>Mesh Source:</strong>{' '}
              {sceneStats
                ? 'Parsed & loaded directly from backend BinaryGLTF (scene.glb via Three.js GLTFLoader).'
                : isLevelGenerated
                ? 'Backend GLB ready for export; loading into viewport...'
                : 'Synthesized in browser canvas for interactive demonstration.'}
            </span>
          </div>
        </div>

        {/* Normal & Depth Relief Preview */}
        <div className="space-y-2.5 pt-2 border-t border-slate-800">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-300 flex items-center space-x-1.5">
              <Compass className="w-3.5 h-3.5 text-purple-400" />
              <span>Surface Relief Channels</span>
            </span>
            <span className="text-[10px] text-slate-500 font-mono">
              {activeSceneMode === 'learned_depth' && depthStatus?.has_learned_normal
                ? 'Active: Learned Depth'
                : 'Active: Sobel Pseudo'}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div className="space-y-1">
              <div className="aspect-square bg-slate-950 rounded-lg border border-slate-800 p-1 flex items-center justify-center relative overflow-hidden">
                {activeProject && depthStatus?.has_learned_normal ? (
                  <img
                    src={`${api.getDepthNormalMapUrl(activeProject.id)}?t=${depthStatus.manifest?.job_id || ''}`}
                    alt="Learned Normal Map"
                    className="w-full h-full object-cover rounded [image-rendering:pixelated]"
                  />
                ) : (
                  <div className="w-full h-full rounded bg-slate-950 flex flex-col items-center justify-center text-[10px] text-slate-500 font-mono border border-slate-800/60">
                    <span>Not generated</span>
                  </div>
                )}
              </div>
              <span className="text-[10px] text-slate-400 text-center block font-mono">
                {depthStatus?.has_learned_normal ? 'Learned Normal (RGB)' : 'Normal Channel'}
              </span>
            </div>

            <div className="space-y-1">
              <div className="aspect-square bg-slate-950 rounded-lg border border-slate-800 p-1 flex items-center justify-center relative overflow-hidden">
                {activeProject && depthStatus?.has_depth_preview ? (
                  <img
                    src={`${api.getDepthPreviewUrl(activeProject.id)}?t=${depthStatus.manifest?.job_id || ''}`}
                    alt="Learned Relative Depth Map"
                    className="w-full h-full object-cover rounded [image-rendering:pixelated]"
                  />
                ) : (
                  <div className="w-full h-full rounded bg-slate-950 flex flex-col items-center justify-center text-[10px] text-slate-500 font-mono border border-slate-800/60">
                    <span>Not generated</span>
                  </div>
                )}
              </div>
              <span className="text-[10px] text-slate-400 text-center block font-mono">
                {depthStatus?.has_depth_preview ? 'Relative Depth (L)' : 'Depth Channel'}
              </span>
            </div>
          </div>
        </div>

        {/* Layer Elevation Hierarchy */}
        <div className="space-y-2.5 pt-2 border-t border-slate-800">
          <span className="text-xs font-bold text-slate-300 flex items-center space-x-1.5">
            <Layers className="w-3.5 h-3.5 text-emerald-400" />
            <span>Layer Elevation Hierarchy</span>
          </span>

          <div className="bg-slate-950 rounded-lg border border-slate-800 p-2 space-y-1.5 font-mono text-[11px]">
            <div className="flex items-center justify-between p-1.5 rounded bg-slate-900/60 border border-slate-800/60">
              <span className="text-slate-300">Walls Layer</span>
              <span className="text-sky-400 font-bold">+1.2 Y</span>
            </div>

            <div className="flex items-center justify-between p-1.5 rounded bg-slate-900/40">
              <span className="text-slate-400">Ground Floor</span>
              <span className="text-slate-500">0.0 Y</span>
            </div>
          </div>
        </div>

        {/* Quantized Palette Swatches */}
        <div className="space-y-2.5 pt-2 border-t border-slate-800">
          <span className="text-xs font-bold text-slate-300 flex items-center space-x-1.5">
            <Palette className="w-3.5 h-3.5 text-amber-400" />
            <span>Extracted Palette Swatches</span>
          </span>

          <div className="grid grid-cols-4 gap-2">
            {paletteSwatches.map((color, idx) => (
              <div key={idx} className="group relative">
                <div
                  className="w-full aspect-square rounded-lg border border-slate-700/60 shadow-inner cursor-pointer hover:scale-105 transition-transform"
                  style={{ backgroundColor: color }}
                  title={color}
                />
                <span className="text-[9px] font-mono text-slate-400 truncate block text-center mt-1">
                  {color}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Bottom Checksum */}
      <div className="p-3 border-t border-slate-800 bg-slate-950/60 text-[10px] text-slate-500 font-mono truncate">
        Manifest: {activeProject?.id || 'none'} • {isLevelGenerated ? 'GLB Verified' : 'Awaiting Generation'}
      </div>
    </div>
  );
};
