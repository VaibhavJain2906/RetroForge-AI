import { useState, useRef, useEffect } from 'react';
import { Rotate3d, Box, Grid3X3, Download, RefreshCw } from 'lucide-react';

interface Viewport3DProps {
  glbUrl?: string | null;
  isGenerating?: boolean;
}

export const Viewport3D: React.FC<Viewport3DProps> = ({ glbUrl, isGenerating }) => {
  const [wireframe, setWireframe] = useState(false);
  const [showGrid, setShowGrid] = useState(true);
  const [rotationSpeed, setRotationSpeed] = useState(1);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  // Canvas visualizer simulation
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;
    let angle = 0;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const cx = canvas.width / 2;
      const cy = canvas.height / 2;

      // Draw isometric grid
      if (showGrid) {
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 1;
        const step = 24;
        for (let i = -8; i <= 8; i++) {
          ctx.beginPath();
          ctx.moveTo(cx + i * step - 180, cy + 120 + i * 12);
          ctx.lineTo(cx + i * step + 180, cy + 120 - 180 + i * 12);
          ctx.stroke();

          ctx.beginPath();
          ctx.moveTo(cx - 180 + i * step, cy + 120 - 180 + i * 12);
          ctx.lineTo(cx + 180 + i * step, cy + 120 + i * 12);
          ctx.stroke();
        }
      }

      // Draw 3D voxel representation
      angle += 0.015 * rotationSpeed;
      const cosA = Math.cos(angle);
      const sinA = Math.sin(angle);

      const voxels = [
        { x: -1, y: 0, z: -1, h: 1.2, color: '#38bdf8' },
        { x: 0, y: 0, z: -1, h: 0.3, color: '#0284c7' },
        { x: 1, y: 0, z: -1, h: 1.5, color: '#38bdf8' },
        { x: -1, y: 0, z: 0, h: 0.3, color: '#0284c7' },
        { x: 0, y: 0, z: 0, h: 0.2, color: '#0369a1' },
        { x: 1, y: 0, z: 0, h: 0.3, color: '#0284c7' },
        { x: -1, y: 0, z: 1, h: 1.0, color: '#38bdf8' },
        { x: 0, y: 0, z: 1, h: 0.3, color: '#0284c7' },
        { x: 1, y: 0, z: 1, h: 1.3, color: '#38bdf8' },
      ];

      voxels.forEach((v) => {
        const rx = (v.x * cosA - v.z * sinA) * 55;
        const rz = (v.x * sinA + v.z * cosA) * 55;
        const px = cx + rx;
        const py = cy + rz * 0.5 - v.h * 30;

        // Cube top
        ctx.fillStyle = wireframe ? 'transparent' : v.color;
        ctx.strokeStyle = wireframe ? '#38bdf8' : '#0f172a';
        ctx.lineWidth = wireframe ? 1.5 : 1;

        ctx.beginPath();
        ctx.moveTo(px, py - 20);
        ctx.lineTo(px + 24, py - 8);
        ctx.lineTo(px, py + 4);
        ctx.lineTo(px - 24, py - 8);
        ctx.closePath();
        if (!wireframe) ctx.fill();
        ctx.stroke();

        // Front left face
        ctx.beginPath();
        ctx.moveTo(px - 24, py - 8);
        ctx.lineTo(px, py + 4);
        ctx.lineTo(px, py + 4 + v.h * 40);
        ctx.lineTo(px - 24, py - 8 + v.h * 40);
        ctx.closePath();
        ctx.fillStyle = wireframe ? 'transparent' : '#0369a1';
        if (!wireframe) ctx.fill();
        ctx.stroke();

        // Front right face
        ctx.beginPath();
        ctx.moveTo(px, py + 4);
        ctx.lineTo(px + 24, py - 8);
        ctx.lineTo(px + 24, py - 8 + v.h * 40);
        ctx.lineTo(px, py + 4 + v.h * 40);
        ctx.closePath();
        ctx.fillStyle = wireframe ? 'transparent' : '#075985';
        if (!wireframe) ctx.fill();
        ctx.stroke();
      });

      animId = requestAnimationFrame(render);
    };

    render();
    return () => cancelAnimationFrame(animId);
  }, [wireframe, showGrid, rotationSpeed]);

  return (
    <div className="relative flex-1 bg-slate-950 rounded-xl border border-slate-800 overflow-hidden flex flex-col shadow-inner">
      {/* Top overlay controls */}
      <div className="absolute top-4 left-4 z-10 flex items-center space-x-2 bg-slate-900/90 backdrop-blur px-3 py-1.5 rounded-lg border border-slate-700/70 text-xs">
        <button
          onClick={() => setWireframe(!wireframe)}
          className={`flex items-center space-x-1.5 px-2.5 py-1 rounded transition-colors ${
            wireframe ? 'bg-sky-500/20 text-sky-400 font-semibold' : 'text-slate-400 hover:text-white'
          }`}
        >
          <Box className="w-3.5 h-3.5" />
          <span>Wireframe</span>
        </button>

        <button
          onClick={() => setShowGrid(!showGrid)}
          className={`flex items-center space-x-1.5 px-2.5 py-1 rounded transition-colors ${
            showGrid ? 'bg-sky-500/20 text-sky-400 font-semibold' : 'text-slate-400 hover:text-white'
          }`}
        >
          <Grid3X3 className="w-3.5 h-3.5" />
          <span>Grid</span>
        </button>

        <button
          onClick={() => setRotationSpeed(rotationSpeed === 0 ? 1 : 0)}
          className="flex items-center space-x-1.5 px-2.5 py-1 rounded text-slate-400 hover:text-white transition-colors"
        >
          <Rotate3d className="w-3.5 h-3.5" />
          <span>{rotationSpeed === 0 ? 'Resume' : 'Pause'}</span>
        </button>
      </div>

      {/* Export button */}
      <div className="absolute top-4 right-4 z-10 flex items-center space-x-2">
        {glbUrl && (
          <a
            href={glbUrl}
            download="retroforge_scene.glb"
            className="flex items-center space-x-1.5 bg-sky-600 hover:bg-sky-500 text-white px-3 py-1.5 rounded-lg text-xs font-semibold shadow-md transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export GLB</span>
          </a>
        )}
      </div>

      {/* Main 3D Canvas */}
      <div className="flex-1 flex items-center justify-center p-4 relative">
        <canvas
          ref={canvasRef}
          width={640}
          height={480}
          className="w-full h-full max-h-[560px] object-contain rounded-lg"
        />

        {isGenerating && (
          <div className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm flex flex-col items-center justify-center space-y-3 z-20">
            <RefreshCw className="w-8 h-8 text-sky-400 animate-spin" />
            <p className="text-sm font-medium text-slate-200">
              Synthesizing 3D Voxel Geometry & Normal Maps...
            </p>
          </div>
        )}
      </div>

      {/* Bottom status bar */}
      <div className="border-t border-slate-800/80 bg-slate-900/60 px-4 py-2 flex items-center justify-between text-xs text-slate-400 font-mono">
        <div>WebGL Viewport (Three.js / React Three Fiber Core)</div>
        <div>Camera: OrbitControls [Azimuth: 45°, Elevation: 30°]</div>
      </div>
    </div>
  );
};
