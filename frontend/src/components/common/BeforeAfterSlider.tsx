import React, { useState, useRef, useCallback } from 'react';
import { Columns2 } from 'lucide-react';

interface BeforeAfterSliderProps {
  beforeLabel?: string;
  afterLabel?: string;
  beforeContent: React.ReactNode;
  afterContent: React.ReactNode;
  aspectRatio?: string;
}

export const BeforeAfterSlider: React.FC<BeforeAfterSliderProps> = ({
  beforeLabel = 'Original 2D Pixel Art',
  afterLabel = 'Synthesized 3D Surface Relief',
  beforeContent,
  afterContent,
  aspectRatio = 'aspect-[16/10]',
}) => {
  const [sliderPos, setSliderPos] = useState<number>(50);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const isDragging = useRef<boolean>(false);

  const handleMove = useCallback((clientX: number) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = Math.max(0, Math.min(clientX - rect.left, rect.width));
    const percentage = Math.max(5, Math.min(95, (x / rect.width) * 100));
    setSliderPos(percentage);
  }, []);

  const handleMouseDown = () => {
    isDragging.current = true;
  };

  const handleMouseUp = () => {
    isDragging.current = false;
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (isDragging.current) {
      handleMove(e.clientX);
    }
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    if (e.touches[0]) {
      handleMove(e.touches[0].clientX);
    }
  };

  return (
    <div
      ref={containerRef}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseUp}
      onTouchMove={handleTouchMove}
      className={`relative ${aspectRatio} w-full select-none rounded-xl overflow-hidden border border-slate-800 bg-slate-950 shadow-inner cursor-col-resize`}
    >
      {/* "After" layer (full width background) */}
      <div className="absolute inset-0 w-full h-full">
        {afterContent}
        <div className="absolute top-3 right-3 bg-slate-950/80 backdrop-blur px-2.5 py-1 rounded-md border border-slate-700/60 text-[10px] font-mono text-purple-300 pointer-events-none">
          {afterLabel}
        </div>
      </div>

      {/* "Before" layer (clipped by slider position) */}
      <div
        className="absolute inset-0 h-full overflow-hidden"
        style={{ width: `${sliderPos}%` }}
      >
        <div className="absolute inset-0 w-full h-full min-w-[500px]">
          {beforeContent}
        </div>
        <div className="absolute top-3 left-3 bg-slate-950/80 backdrop-blur px-2.5 py-1 rounded-md border border-slate-700/60 text-[10px] font-mono text-sky-300 pointer-events-none">
          {beforeLabel}
        </div>
      </div>

      {/* Divider bar */}
      <div
        className="absolute top-0 bottom-0 w-0.5 bg-gradient-to-b from-sky-400 via-white to-purple-400 shadow-[0_0_10px_rgba(56,189,248,0.5)] z-20"
        style={{ left: `${sliderPos}%` }}
        onMouseDown={handleMouseDown}
      >
        <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-7 h-7 rounded-full bg-slate-900 border-2 border-white/80 shadow-lg flex items-center justify-center text-slate-200">
          <Columns2 className="w-3.5 h-3.5" />
        </div>
      </div>
    </div>
  );
};
