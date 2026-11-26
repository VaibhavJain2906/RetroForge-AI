import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { 
  Download, 
  Box, 
  Image as ImageIcon, 
  FileCode, 
  Layers, 
  ExternalLink,
  FolderArchive,
  CheckCircle2,
  Sparkles
} from 'lucide-react';

export const ExportView: React.FC = () => {
  const { activeProject, currentJob, hasAiScene } = useStudio();
  const isGenerated = currentJob?.status === 'completed';
  const glbUrl = isGenerated && activeProject ? api.getGlbDownloadUrl(activeProject.id) : null;
  const aiGlbUrl = hasAiScene && activeProject ? api.getAiGlbDownloadUrl(activeProject.id) : null;

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-7xl mx-auto w-full">
      {/* Header */}
      <div className="pb-4 border-b border-slate-800">
        <h1 className="text-xl font-black text-white tracking-tight">
          Multi-Engine Export Manager
        </h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Download standards-compliant 3D formats (.glb) and target engine bundles for Unity, Godot, and Blender.
        </p>
      </div>

      {/* Primary Asset Packages */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Binary GLB */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between space-y-4 shadow-sm hover:border-sky-500/50 transition-all">
          <div className="space-y-3">
            <div className="w-12 h-12 rounded-xl bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
              <Box className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-sm font-bold text-slate-100">Binary GLTF Level (.glb)</h3>
                <Badge variant={isGenerated ? 'healthy' : 'warning'}>
                  {isGenerated ? 'Level Ready' : 'Ungenerated'}
                </Badge>
              </div>
              <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                Single binary archive containing complete indexed geometry, UV coordinates, and embedded PBR materials.
              </p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 text-[10px] font-mono text-slate-400 space-y-1">
              <div className="flex justify-between">
                <span>Specification:</span>
                <span className="text-sky-400">GLTF 2.0 Binary</span>
              </div>
              <div className="flex justify-between">
                <span>File Provenance:</span>
                <span className="text-slate-300">
                  {isGenerated ? 'backend/storage/generated' : 'Awaiting baseline generation'}
                </span>
              </div>
            </div>
          </div>

          <div className="space-y-2">
            {glbUrl ? (
              <a
                href={glbUrl}
                download={`${activeProject?.name || 'retroforge'}_scene.glb`}
                className="w-full flex items-center justify-center space-x-2 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-semibold text-xs transition-colors shadow-sm"
              >
                <Download className="w-4 h-4" />
                <span>Download Scene GLB</span>
              </a>
            ) : (
              <Button disabled variant="secondary" className="w-full">
                Generate 3D Baseline First
              </Button>
            )}

            {aiGlbUrl ? (
              <a
                href={aiGlbUrl}
                download={`${activeProject?.name || 'retroforge'}_scene_ai_enhanced.glb`}
                className="w-full flex items-center justify-center space-x-2 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-semibold text-xs transition-colors shadow-sm"
              >
                <Sparkles className="w-4 h-4" />
                <span>Download AI-Enhanced GLB</span>
              </a>
            ) : (
              <Button disabled variant="ghost" className="w-full text-slate-500 text-[11px]">
                AI Model Not Yet Imported
              </Button>
            )}
          </div>
        </div>

        {/* Texture Atlas & Normal Maps */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between space-y-4 shadow-sm hover:border-purple-500/50 transition-all">
          <div className="space-y-3">
            <div className="w-12 h-12 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
              <ImageIcon className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-sm font-bold text-slate-100">Textures &amp; Normal Maps</h3>
                <Badge variant="planned">Phase 3-4</Badge>
              </div>
              <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                Extracted sliced tile atlas, tangent-space Sobel normal maps, and grayscale luminance depth maps.
              </p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 text-[10px] font-mono text-slate-400 space-y-1">
              <div className="flex justify-between">
                <span>Color Space:</span>
                <span className="text-purple-400">sRGB + Linear Tangent</span>
              </div>
              <div className="flex justify-between">
                <span>Channels:</span>
                <span className="text-slate-300">Albedo, Normal, Depth</span>
              </div>
            </div>
          </div>

          <Button
            variant="secondary"
            disabled
            className="w-full"
            icon={<Download className="w-4 h-4" />}
          >
            Atlas Packager (Phase 3)
          </Button>
        </div>

        {/* Engine Integration Manifests */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between space-y-4 shadow-sm hover:border-emerald-500/50 transition-all">
          <div className="space-y-3">
            <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <FolderArchive className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-sm font-bold text-slate-100">Engine Package Presets</h3>
                <Badge variant="planned">Phase 5</Badge>
              </div>
              <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                Automated scene descriptors for Godot 4.x (.tscn), Unity Prefab package, and Blender scene script.
              </p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 text-[10px] font-mono text-slate-400 space-y-1">
              <div className="flex justify-between">
                <span>Godot 4.x:</span>
                <span className="text-emerald-400">MeshInstance3D Scene</span>
              </div>
              <div className="flex justify-between">
                <span>Unity 2023+:</span>
                <span className="text-slate-300">URP Prefab Pack</span>
              </div>
            </div>
          </div>

          <Button
            variant="secondary"
            disabled
            className="w-full"
            icon={<Download className="w-4 h-4" />}
          >
            Engine Bundle (Phase 5)
          </Button>
        </div>
      </div>
    </div>
  );
};
