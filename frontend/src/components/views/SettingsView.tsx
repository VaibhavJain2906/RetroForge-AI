import React from 'react';
import { SettingsContent } from './SettingsModal';

export const SettingsView: React.FC = () => {
  return (
    <div className="flex-1 overflow-y-auto p-6 sm:p-8 max-w-3xl mx-auto w-full space-y-6">
      <div className="pb-4 border-b border-[#323633]">
        <h1 className="text-2xl font-semibold text-[#E9E6DF] tracking-tight">Application settings</h1>
        <p className="text-[13px] text-[#A8A49B] mt-1">
          Runtime connection status and verified workstation controls.
        </p>
      </div>
      <SettingsContent />
    </div>
  );
};
