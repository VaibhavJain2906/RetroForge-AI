import React, { useRef, useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Button } from '../common/Button';
import { ErrorBanner } from '../common/ErrorBanner';
import { StatusIndicator } from '../common/StatusIndicator';
import { Upload, Grid3X3, FileCode, Image as ImageIcon } from 'lucide-react';

export const AssetsPanel: React.FC = () => {
  const { activeProject, activeTileset, setActiveTileset, activeMap, refreshActiveProject } = useStudio();
  const { addToast } = useToast();

  const [tileWidth, setTileWidth] = useState<number>(16);
  const [tileHeight, setTileHeight] = useState<number>(16);
  const [margin, setMargin] = useState<number>(0);
  const [spacing, setSpacing] = useState<number>(0);
  const [isUploadingTileset, setIsUploadingTileset] = useState(false);
  const [isUploadingMap, setIsUploadingMap] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const tilesetInputRef = useRef<HTMLInputElement | null>(null);
  const mapInputRef = useRef<HTMLInputElement | null>(null);

  const handleTilesetUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject) return;
    setUploadError(null);
    if (!file.name.toLowerCase().endsWith('.png')) {
      setUploadError('Tileset must be a PNG image file.');
      return;
    }
    try {
      setIsUploadingTileset(true);
      const data = await api.uploadTileset(activeProject.id, file, tileWidth, tileHeight, margin, spacing);
      setActiveTileset(data);
      await refreshActiveProject();
      addToast({
        type: 'success',
        title: 'Tileset sliced',
        message: `${data.total_tiles} tiles extracted (${data.unique_tiles} unique).`,
      });
    } catch (err: any) {
      setUploadError(err?.message || 'Tileset upload failed.');
    } finally {
      setIsUploadingTileset(false);
      e.target.value = '';
    }
  };

  const handleMapUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !activeProject) return;
    setUploadError(null);
    try {
      setIsUploadingMap(true);
      const format = file.name.endsWith('.tmx') ? 'tmx' : file.name.endsWith('.json') || file.name.endsWith('.tmj') ? 'tiled_json' : 'auto';
      const res = await api.uploadMap(activeProject.id, file, format);
      await refreshActiveProject();
      addToast({
        type: 'success',
        title: 'Map imported',
        message: `${res.width}×${res.height} finite orthogonal map loaded.`,
      });
    } catch (err: any) {
      setUploadError(err?.message || 'Map parsing failed. Ensure a finite orthogonal Tiled JSON or TMX file.');
    } finally {
      setIsUploadingMap(false);
      e.target.value = '';
    }
  };

  if (!activeProject) {
    return (
      <div className="p-3 text-xs text-[#A8A49B]">
        Select or create a project to import tilesets and Tiled maps.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {uploadError && (
        <ErrorBanner
          title="Import error"
          message={uploadError}
          action={
            <Button variant="secondary" size="sm" onClick={() => setUploadError(null)}>
              Dismiss
            </Button>
          }
        />
      )}

      {/* Tileset Slicing Configuration */}
      <section className="space-y-2.5 pb-3 border-b border-[#323633]">
        <div className="flex items-center justify-between">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B] flex items-center gap-1.5">
            <Grid3X3 className="w-3.5 h-3.5 text-[#D6A76A]" aria-hidden="true" />
            <span>Tileset (PNG)</span>
          </h3>
          <StatusIndicator
            tone={activeTileset ? 'success' : 'neutral'}
            label={activeTileset ? 'Ready' : 'Not configured'}
            compact
          />
        </div>

        <div className="grid grid-cols-4 gap-1.5 text-[11px]">
          <div>
            <label htmlFor="ts-w" className="block text-[#A8A49B] mb-0.5">W (px)</label>
            <input
              id="ts-w"
              type="number"
              min={4}
              max={256}
              value={tileWidth}
              onChange={(e) => setTileWidth(Math.max(4, parseInt(e.target.value) || 16))}
              className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] font-mono text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="ts-h" className="block text-[#A8A49B] mb-0.5">H (px)</label>
            <input
              id="ts-h"
              type="number"
              min={4}
              max={256}
              value={tileHeight}
              onChange={(e) => setTileHeight(Math.max(4, parseInt(e.target.value) || 16))}
              className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] font-mono text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="ts-margin" className="block text-[#A8A49B] mb-0.5">Margin</label>
            <input
              id="ts-margin"
              type="number"
              min={0}
              max={64}
              value={margin}
              onChange={(e) => setMargin(Math.max(0, parseInt(e.target.value) || 0))}
              className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] font-mono text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="ts-spacing" className="block text-[#A8A49B] mb-0.5">Spacing</label>
            <input
              id="ts-spacing"
              type="number"
              min={0}
              max={64}
              value={spacing}
              onChange={(e) => setSpacing(Math.max(0, parseInt(e.target.value) || 0))}
              className="w-full h-7 px-1.5 rounded bg-[#171918] border border-[#323633] font-mono text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none"
            />
          </div>
        </div>

        <input
          ref={tilesetInputRef}
          type="file"
          accept=".png,image/png"
          onChange={handleTilesetUpload}
          className="hidden"
          aria-label="Upload tileset PNG"
        />
        <Button
          variant="secondary"
          size="sm"
          className="w-full"
          onClick={() => tilesetInputRef.current?.click()}
          isLoading={isUploadingTileset}
          icon={<Upload className="w-3.5 h-3.5" />}
        >
          {activeTileset ? 'Replace tileset PNG' : 'Import tileset PNG'}
        </Button>

        {activeTileset ? (
          <div className="space-y-2 pt-1">
            <div className="flex items-center justify-between text-[11px] font-mono text-[#A8A49B]">
              <span className="truncate" title={activeTileset.filename}>{activeTileset.filename}</span>
              <span>{activeTileset.width}×{activeTileset.height}px</span>
            </div>
            <div className="grid grid-cols-6 gap-1 p-1.5 rounded bg-[#171918] border border-[#323633] max-h-36 overflow-y-auto">
              {activeTileset.tiles.slice(0, 24).map((t) => (
                <div
                  key={t.index}
                  title={`Tile #${t.index} (${t.width}×${t.height}px)`}
                  className="aspect-square rounded-[2px] border border-[#323633] bg-[#232624] overflow-hidden"
                >
                  <img
                    src={t.url}
                    alt={`Tile ${t.index}`}
                    className="w-full h-full object-contain [image-rendering:pixelated]"
                  />
                </div>
              ))}
            </div>
            <div className="text-[11px] font-mono text-[#A8A49B] flex justify-between">
              <span>{activeTileset.total_tiles} tiles</span>
              <span>{activeTileset.unique_tiles} unique</span>
            </div>
          </div>
        ) : (
          <div className="p-2.5 rounded border border-dashed border-[#323633] bg-[#171918] flex items-center gap-2 text-xs text-[#A8A49B]">
            <ImageIcon className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
            <span>No tileset uploaded yet.</span>
          </div>
        )}
      </section>

      {/* Tiled Map Import */}
      <section className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#A8A49B] flex items-center gap-1.5">
            <FileCode className="w-3.5 h-3.5 text-[#D6A76A]" aria-hidden="true" />
            <span>Tiled Map (.json / .tmj / .tmx)</span>
          </h3>
          <StatusIndicator
            tone={activeMap ? 'success' : 'neutral'}
            label={activeMap ? 'Ready' : 'Not configured'}
            compact
          />
        </div>

        <input
          ref={mapInputRef}
          type="file"
          accept=".json,.tmj,.tmx"
          onChange={handleMapUpload}
          className="hidden"
          aria-label="Upload Tiled map"
        />
        <Button
          variant="secondary"
          size="sm"
          className="w-full"
          onClick={() => mapInputRef.current?.click()}
          isLoading={isUploadingMap}
          icon={<Upload className="w-3.5 h-3.5" />}
        >
          {activeMap ? 'Replace Tiled map' : 'Import Tiled map'}
        </Button>

        {activeMap ? (
          <dl className="p-2.5 rounded bg-[#171918] border border-[#323633] text-[11px] font-mono space-y-1">
            <div className="flex justify-between gap-2">
              <dt className="text-[#A8A49B]">File</dt>
              <dd className="text-[#E9E6DF] truncate">{activeMap.filename}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-[#A8A49B]">Dimensions</dt>
              <dd className="text-[#E9E6DF]">{activeMap.width}×{activeMap.height} tiles</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-[#A8A49B]">Layers</dt>
              <dd className="text-[#E9E6DF]">{activeMap.layers?.length || 0}</dd>
            </div>
          </dl>
        ) : (
          <p className="text-xs text-[#A8A49B]">
            Finite orthogonal Tiled maps supported. Isometric and infinite maps are rejected.
          </p>
        )}
      </section>
    </div>
  );
};
