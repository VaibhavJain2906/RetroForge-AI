import React, { useState, useRef } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { 
  UploadCloud, 
  Image as ImageIcon, 
  Grid3X3, 
  Layers, 
  CheckCircle2, 
  AlertCircle, 
  ArrowRight,
  FileCode,
  Sparkles,
  RefreshCw
} from 'lucide-react';
import { TileInfo } from '../../types';

export const AssetImporterView: React.FC = () => {
  const { activeProject, activeTileset, setActiveTileset, refreshActiveProject, setView } = useStudio();
  const { addToast } = useToast();

  const [tileWidth, setTileWidth] = useState<number>(16);
  const [tileHeight, setTileHeight] = useState<number>(16);
  const [margin, setMargin] = useState<number>(0);
  const [spacing, setSpacing] = useState<number>(0);
  const [isUploadingTileset, setIsUploadingTileset] = useState<boolean>(false);
  const [isUploadingMap, setIsUploadingMap] = useState<boolean>(false);
  const [selectedTile, setSelectedTile] = useState<TileInfo | null>(null);

  const tilesetInputRef = useRef<HTMLInputElement | null>(null);
  const mapInputRef = useRef<HTMLInputElement | null>(null);

  const handleTilesetFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject) return;

    if (!file.name.toLowerCase().endsWith('.png')) {
      addToast({
        type: 'error',
        title: 'Invalid Format',
        message: 'Tileset must be a valid PNG image file.',
      });
      return;
    }

    try {
      setIsUploadingTileset(true);
      const data = await api.uploadTileset(activeProject.id, file, tileWidth, tileHeight, margin, spacing);
      setActiveTileset(data);
      if (data.tiles.length > 0) {
        setSelectedTile(data.tiles.find((t) => !t.is_empty) || data.tiles[0]);
      }
      await refreshActiveProject();
      addToast({
        type: 'success',
        title: 'Tileset Sliced Successfully',
        message: `Extracted ${data.total_tiles} tiles (${data.unique_tiles} unique hashes).`,
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Slicing Error',
        message: err.message,
      });
    } finally {
      setIsUploadingTileset(false);
      if (e.target) e.target.value = '';
    }
  };

  const handleMapFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject) return;

    try {
      setIsUploadingMap(true);
      const format = file.name.endsWith('.tmx') ? 'tmx' : file.name.endsWith('.json') ? 'tiled_json' : 'auto';
      const res = await api.uploadMap(activeProject.id, file, format);
      await refreshActiveProject();
      addToast({
        type: 'success',
        title: 'Map Layout Uploaded',
        message: `Parsed finite orthogonal map (${res.width}x${res.height}, ${res.layers_count} layers).`,
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Map Parsing Error',
        message: err.message,
      });
    } finally {
      setIsUploadingMap(false);
      if (e.target) e.target.value = '';
    }
  };

  // Create demo synthetic tileset if user wants instant preview
  const handleLoadDemoTileset = async () => {
    if (!activeProject) return;
    try {
      setIsUploadingTileset(true);
      // Create small synthetic PNG canvas
      const canvas = document.createElement('canvas');
      canvas.width = 64;
      canvas.height = 64;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        // Draw 4 distinct 16x16 tiles
        ctx.fillStyle = '#64748b'; // stone wall
        ctx.fillRect(0, 0, 32, 32);
        ctx.fillStyle = '#475569';
        ctx.strokeRect(2, 2, 28, 28);

        ctx.fillStyle = '#0d9488'; // mossy stone
        ctx.fillRect(32, 0, 32, 32);

        ctx.fillStyle = '#b45309'; // wood chest
        ctx.fillRect(0, 32, 32, 32);

        ctx.fillStyle = '#0284c7'; // water
        ctx.fillRect(32, 32, 32, 32);
      }

      canvas.toBlob(async (blob) => {
        if (blob) {
          const file = new File([blob], 'demo_dungeon_tiles.png', { type: 'image/png' });
          const data = await api.uploadTileset(activeProject.id, file, 16, 16, 0, 0);
          setActiveTileset(data);
          if (data.tiles.length > 0) setSelectedTile(data.tiles[0]);
          await refreshActiveProject();
          addToast({
            type: 'success',
            title: 'Sample Tiles Loaded',
            message: 'Synthetic 4-tile dungeon set uploaded & verified.',
          });
        }
      }, 'image/png');
    } catch (err: any) {
      addToast({ type: 'error', title: 'Demo Failed', message: err.message });
    } finally {
      setIsUploadingTileset(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-6 max-w-7xl mx-auto w-full">
      {/* Header */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-xl font-black text-white tracking-tight">
            2D Asset Importer & Tile Slicer
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Ingest pixel-art sprite sheets and Tiled map manifests into discrete spatial components.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <Button
            variant="secondary"
            size="sm"
            onClick={handleLoadDemoTileset}
            isLoading={isUploadingTileset}
            icon={<Sparkles className="w-3.5 h-3.5 text-sky-400" />}
          >
            Load Sample Tileset
          </Button>

          <Button
            variant="primary"
            size="sm"
            onClick={() => setView('studio')}
            icon={<ArrowRight className="w-3.5 h-3.5" />}
          >
            Proceed to Generation Studio
          </Button>
        </div>
      </div>

      {/* Grid Configuration Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4 text-xs">
          <div className="flex items-center space-x-2">
            <span className="font-semibold text-slate-300">Tile Pitch:</span>
            {[8, 16, 24, 32, 64].map((size) => (
              <button
                key={size}
                onClick={() => {
                  setTileWidth(size);
                  setTileHeight(size);
                }}
                className={`px-2.5 py-1 rounded-lg font-mono text-xs transition-all ${
                  tileWidth === size
                    ? 'bg-sky-600 text-white font-bold shadow'
                    : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'
                }`}
              >
                {size}x{size}
              </button>
            ))}
          </div>

          <div className="flex items-center space-x-3 pl-2 border-l border-slate-800 font-mono">
            <label className="flex items-center space-x-1 text-slate-400">
              <span className="text-[11px]">Margin:</span>
              <input
                type="number"
                min="0"
                max="64"
                value={margin}
                onChange={(e) => setMargin(Math.max(0, parseInt(e.target.value) || 0))}
                className="w-12 bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 text-slate-200 text-center text-xs"
              />
            </label>
            <label className="flex items-center space-x-1 text-slate-400">
              <span className="text-[11px]">Spacing:</span>
              <input
                type="number"
                min="0"
                max="32"
                value={spacing}
                onChange={(e) => setSpacing(Math.max(0, parseInt(e.target.value) || 0))}
                className="w-12 bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 text-slate-200 text-center text-xs"
              />
            </label>
          </div>
        </div>

        <div className="text-xs text-slate-400 flex items-center space-x-2">
          <span>Active Project:</span>
          <span className="font-semibold text-slate-200">
            {activeProject ? activeProject.name : 'Select or create a project first'}
          </span>
        </div>
      </div>

      {/* Main Import Zones */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Tileset Upload Dropzone */}
        <div
          onClick={() => tilesetInputRef.current?.click()}
          className="group relative border-2 border-dashed border-slate-800 hover:border-sky-500/50 bg-slate-900/50 rounded-2xl p-8 flex flex-col items-center justify-center text-center cursor-pointer transition-all shadow-sm"
        >
          <input
            ref={tilesetInputRef}
            type="file"
            accept=".png"
            className="hidden"
            onChange={handleTilesetFileChange}
          />
          <div className="w-12 h-12 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-center text-sky-400 mb-3 group-hover:scale-105 transition-transform shadow-inner">
            <ImageIcon className="w-6 h-6" />
          </div>
          <h3 className="text-xs font-bold text-slate-200">
            {isUploadingTileset ? 'Slicing Tileset...' : 'Upload 2D Tileset (PNG)'}
          </h3>
          <p className="text-[11px] text-slate-400 max-w-xs mt-1 leading-relaxed">
            Drag & drop your sprite sheet or click to browse. Automatically extracts transparency masks and computes MD5 hashes.
          </p>
          <span className="text-[10px] font-mono text-slate-500 mt-3">
            PNG format only • Max 4096 x 4096
          </span>
        </div>

        {/* Map Layout Dropzone */}
        <div
          onClick={() => mapInputRef.current?.click()}
          className="group relative border-2 border-dashed border-slate-800 hover:border-purple-500/50 bg-slate-900/50 rounded-2xl p-8 flex flex-col items-center justify-center text-center cursor-pointer transition-all shadow-sm"
        >
          <input
            ref={mapInputRef}
            type="file"
            accept=".json,.tmx,.png"
            className="hidden"
            onChange={handleMapFileChange}
          />
          <div className="w-12 h-12 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-center text-purple-400 mb-3 group-hover:scale-105 transition-transform shadow-inner">
            <FileCode className="w-6 h-6" />
          </div>
          <h3 className="text-xs font-bold text-slate-200">
            {isUploadingMap ? 'Ingesting Map...' : 'Upload Map Layout (JSON / TMX)'}
          </h3>
          <p className="text-[11px] text-slate-400 max-w-xs mt-1 leading-relaxed">
            Standard Tiled Map Editor export or color-coded 2D layout. Ingests layer matrices and per-layer elevations.
          </p>
          <span className="text-[10px] font-mono text-slate-500 mt-3">
            JSON / TMX / Image Layout
          </span>
        </div>
      </div>

      {/* Sliced Tiles Grid & Tile Details Inspector */}
      {activeTileset ? (
        <div className="space-y-4 pt-4 border-t border-slate-800">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-200 tracking-tight flex items-center space-x-2">
                <span>Extracted Tile Matrix</span>
                <Badge variant="implemented">
                  {activeTileset.total_tiles} Tiles ({activeTileset.unique_tiles} Unique)
                </Badge>
              </h2>
              <p className="text-[11px] text-slate-400 mt-0.5">
                Source: {activeTileset.filename} ({activeTileset.width}x{activeTileset.height}px)
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Tile Matrix Grid */}
            <div className="lg:col-span-3 bg-slate-900/80 border border-slate-800 rounded-xl p-4 max-h-96 overflow-y-auto">
              <div className="grid grid-cols-6 sm:grid-cols-8 md:grid-cols-12 gap-2">
                {activeTileset.tiles.map((tile) => {
                  const isSelected = selectedTile?.index === tile.index;
                  return (
                    <div
                      key={tile.index}
                      onClick={() => setSelectedTile(tile)}
                      className={`relative aspect-square rounded-lg border p-1 flex items-center justify-center cursor-pointer transition-all ${
                        isSelected
                          ? 'border-sky-400 bg-sky-500/10 ring-2 ring-sky-400/30'
                          : tile.is_empty
                          ? 'border-slate-800/40 bg-slate-950/40 opacity-40'
                          : 'border-slate-800 bg-slate-950 hover:border-slate-700'
                      }`}
                      title={`Tile #${tile.index} (${tile.x}, ${tile.y})`}
                    >
                      <img
                        src={tile.url}
                        alt={`Tile ${tile.index}`}
                        className="w-full h-full object-contain pixelated"
                        style={{ imageRendering: 'pixelated' }}
                      />
                      <span className="absolute bottom-0.5 right-1 text-[8px] font-mono text-slate-500">
                        {tile.index}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Selected Tile Inspector */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-4">
              <h3 className="text-xs font-bold text-slate-200 border-b border-slate-800 pb-2">
                Tile Inspector
              </h3>

              {selectedTile ? (
                <div className="space-y-3 text-xs">
                  <div className="flex items-center space-x-3">
                    <div className="w-16 h-16 rounded-lg bg-slate-950 border border-slate-800 p-2 flex items-center justify-center shadow-inner">
                      <img
                        src={selectedTile.url}
                        alt={`Tile ${selectedTile.index}`}
                        className="w-full h-full object-contain pixelated"
                        style={{ imageRendering: 'pixelated' }}
                      />
                    </div>
                    <div>
                      <span className="font-bold text-slate-200">Tile #{selectedTile.index}</span>
                      <span className="block text-[10px] text-slate-400 font-mono mt-0.5">
                        {selectedTile.width}x{selectedTile.height} pixels
                      </span>
                      <span className="block text-[10px] text-slate-500 font-mono">
                        Coord: ({selectedTile.x}, {selectedTile.y})
                      </span>
                    </div>
                  </div>

                  <div className="space-y-1.5 pt-2 border-t border-slate-800 text-[11px]">
                    <div className="flex justify-between text-slate-400">
                      <span>Occupancy:</span>
                      <span className={selectedTile.is_empty ? 'text-amber-400' : 'text-emerald-400 font-medium'}>
                        {selectedTile.is_empty ? 'Empty / Transparent' : 'Solid Texture'}
                      </span>
                    </div>
                    <div className="flex justify-between text-slate-400">
                      <span>Perceptual Hash:</span>
                      <span className="font-mono text-slate-300 text-[10px] truncate max-w-[120px]">
                        {selectedTile.hash.substring(0, 12)}...
                      </span>
                    </div>
                    {selectedTile.dominant_color && (
                      <div className="flex justify-between items-center text-slate-400">
                        <span>Dominant Color:</span>
                        <div className="flex items-center space-x-1.5 font-mono text-slate-300">
                          <span
                            className="w-3 h-3 rounded-sm border border-slate-700"
                            style={{ backgroundColor: selectedTile.dominant_color }}
                          />
                          <span>{selectedTile.dominant_color}</span>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-500">Select any tile from the matrix to inspect properties.</p>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-slate-800/80 bg-slate-900/30 p-6 text-center text-xs text-slate-500">
          Upload a tileset or load the sample set above to inspect extracted tile matrices.
        </div>
      )}
    </div>
  );
};
