import React, { useEffect, useState } from 'react';
import { SettingsPanel } from '../studio/SettingsPanel';
import { Viewport3D } from '../studio/Viewport3D';
import { InspectorPanel } from '../studio/InspectorPanel';
import { Drawer } from '../common/Drawer';
import { Button } from '../common/Button';
import { useStudio } from '../../context/StudioContext';
import { PanelLeftClose, PanelLeftOpen, PanelRightClose, PanelRightOpen, SlidersHorizontal, Download } from 'lucide-react';

export const GenerationStudioView: React.FC = () => {
  const { setView } = useStudio();
  const [viewportWidth, setViewportWidth] = useState<number>(() =>
    typeof window !== 'undefined' ? window.innerWidth : 1440
  );
  const [leftOpen, setLeftOpen] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true
  );
  const [rightOpen, setRightOpen] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1320 : false
  );
  const [mobileInspectorOpen, setMobileInspectorOpen] = useState<boolean>(false);

  useEffect(() => {
    const onResize = () => setViewportWidth(window.innerWidth);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  const isMobile = viewportWidth < 768;
  const isExclusiveDrawerWidth = viewportWidth >= 768 && viewportWidth < 1120;

  const toggleLeft = () => {
    const next = !leftOpen;
    setLeftOpen(next);
    if (next && isExclusiveDrawerWidth) setRightOpen(false);
  };

  const toggleRight = () => {
    const next = !rightOpen;
    setRightOpen(next);
    if (next && isExclusiveDrawerWidth) setLeftOpen(false);
  };

  // Mobile (<768px): Inspection-first layout (full-width 3D viewport + read/inspect drawer)
  if (isMobile) {
    return (
      <div className="flex-1 h-full flex flex-col overflow-hidden bg-[#171918]">
        <div className="flex-1 min-h-0 flex flex-col">
          <Viewport3D />
        </div>

        <div className="border-t border-[#323633] bg-[#232624] px-3 py-2 flex items-center justify-between gap-2">
          <span className="text-[11px] text-[#A8A49B] leading-tight">
            Desktop (&ge;1024px) required for full terrain &amp; prop editing.
          </span>
          <div className="flex items-center gap-1.5 flex-shrink-0">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setMobileInspectorOpen(true)}
              icon={<SlidersHorizontal className="w-3.5 h-3.5" />}
            >
              Inspect
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => setView('export')}
              icon={<Download className="w-3.5 h-3.5" />}
            >
              GLB
            </Button>
          </div>
        </div>

        <Drawer
          isOpen={mobileInspectorOpen}
          onClose={() => setMobileInspectorOpen(false)}
          title="Scene inspector"
          side="bottom"
        >
          <div className="[&>*]:w-full [&>*]:border-l-0">
            <InspectorPanel />
          </div>
        </Drawer>
      </div>
    );
  }

  // Desktop & Tablet (>=768px): Dominant central 3D viewport with collapsible side docks
  return (
    <div className="flex-1 h-full flex overflow-hidden bg-[#171918]">
      {/* Left Dock: Pipeline & Generation Controls */}
      {leftOpen ? (
        <div className="flex flex-col h-full w-[272px] flex-shrink-0 border-r border-[#323633] bg-[#232624]">
          <div className="h-7 px-2.5 border-b border-[#323633] flex items-center justify-between text-[11px] font-mono text-[#A8A49B]">
            <span>Pipeline</span>
            <button
              type="button"
              onClick={toggleLeft}
              aria-label="Collapse generation controls"
              title="Collapse generation controls"
              className="p-1 rounded text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D]"
            >
              <PanelLeftClose className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
          </div>
          <div className="flex-1 min-h-0 flex [&>*]:w-full [&>*]:border-r-0">
            <SettingsPanel />
          </div>
        </div>
      ) : (
        <div className="w-8 h-full bg-[#232624] border-r border-[#323633] flex flex-col items-center pt-2 flex-shrink-0">
          <button
            type="button"
            onClick={toggleLeft}
            aria-label="Expand generation controls"
            title="Expand generation controls"
            className="p-1.5 rounded text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D]"
          >
            <PanelLeftOpen className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
      )}

      {/* Center Viewport: Dominant Three.js Canvas */}
      <div className="flex-1 min-w-0 h-full flex overflow-hidden">
        <Viewport3D />
      </div>

      {/* Right Dock: Contextual Inspector */}
      {rightOpen ? (
        <div className="flex flex-col h-full w-[272px] flex-shrink-0 border-l border-[#323633] bg-[#232624]">
          <div className="h-7 px-2.5 border-b border-[#323633] flex items-center justify-between text-[11px] font-mono text-[#A8A49B]">
            <button
              type="button"
              onClick={toggleRight}
              aria-label="Collapse scene inspector"
              title="Collapse scene inspector"
              className="p-1 rounded text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D]"
            >
              <PanelRightClose className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
            <span>Inspector</span>
          </div>
          <div className="flex-1 min-h-0 flex [&>*]:w-full [&>*]:border-l-0">
            <InspectorPanel />
          </div>
        </div>
      ) : (
        <div className="w-8 h-full bg-[#232624] border-l border-[#323633] flex flex-col items-center pt-2 flex-shrink-0">
          <button
            type="button"
            onClick={toggleRight}
            aria-label="Expand scene inspector"
            title="Expand scene inspector"
            className="p-1.5 rounded text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D]"
          >
            <PanelRightOpen className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
      )}
    </div>
  );
};
