import { Layers } from 'lucide-react';

export const TileInspector: React.FC = () => {
  // Sample 2D tile demo cells
  const sampleTiles = [
    { id: 0, name: 'Stone Floor', color: '#64748b', isWall: false },
    { id: 1, name: 'Mossy Wall', color: '#0d9488', isWall: true },
    { id: 2, name: 'Wood Planks', color: '#b45309', isWall: false },
    { id: 3, name: 'Water Tile', color: '#0284c7', isWall: false },
    { id: 4, name: 'Brick Wall', color: '#991b1b', isWall: true },
    { id: 5, name: 'Gold Chest', color: '#eab308', isWall: true },
    { id: 6, name: 'Torch Pillar', color: '#f97316', isWall: true },
    { id: 7, name: 'Dungeon Gate', color: '#475569', isWall: true },
  ];

  return (
    <div className="w-80 bg-slate-900 rounded-xl border border-slate-800 p-4 flex flex-col space-y-4">
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center space-x-2">
          <Layers className="w-4 h-4 text-sky-400" />
          <h2 className="text-sm font-semibold text-slate-200">2D Tile & Map Inspector</h2>
        </div>
        <span className="text-[11px] bg-slate-800 px-2 py-0.5 rounded text-slate-400 font-mono">
          16x16 px
        </span>
      </div>

      <div>
        <p className="text-xs text-slate-400 mb-2">Extracted Tile Palette & Geometry Relinquish:</p>
        <div className="grid grid-cols-4 gap-2">
          {sampleTiles.map((t) => (
            <div
              key={t.id}
              className="group relative flex flex-col items-center justify-center p-2 rounded-lg bg-slate-950 border border-slate-800 hover:border-sky-500/60 cursor-pointer transition-all"
            >
              <div
                className="w-10 h-10 rounded border border-slate-700 shadow-inner flex items-center justify-center text-[10px] font-bold text-white/90"
                style={{ backgroundColor: t.color }}
              >
                #{t.id}
              </div>
              <span className="text-[10px] text-slate-400 mt-1 truncate w-full text-center">
                {t.name}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-slate-950/70 p-3 rounded-lg border border-slate-800/80 space-y-2 text-xs">
        <div className="flex justify-between text-slate-400">
          <span>Map Format:</span>
          <span className="text-slate-200 font-mono">Tiled JSON / PNG</span>
        </div>
        <div className="flex justify-between text-slate-400">
          <span>Dimensions:</span>
          <span className="text-slate-200 font-mono">20 x 20 tiles</span>
        </div>
        <div className="flex justify-between text-slate-400">
          <span>Layer Slices:</span>
          <span className="text-slate-200 font-mono">Ground (0), Walls (1)</span>
        </div>
      </div>
    </div>
  );
};
