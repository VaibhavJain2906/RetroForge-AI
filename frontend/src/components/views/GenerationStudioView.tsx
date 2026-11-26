import React from 'react';
import { SettingsPanel } from '../studio/SettingsPanel';
import { Viewport3D } from '../studio/Viewport3D';
import { InspectorPanel } from '../studio/InspectorPanel';

export const GenerationStudioView: React.FC = () => {
  return (
    <div className="flex-1 h-full flex overflow-hidden">
      {/* Left Dock: Generator & Pipeline Settings */}
      <SettingsPanel />

      {/* Center Viewport: Interactive Three.js 3D Canvas */}
      <Viewport3D />

      {/* Right Dock: Properties & Geometric Inspector */}
      <InspectorPanel />
    </div>
  );
};
