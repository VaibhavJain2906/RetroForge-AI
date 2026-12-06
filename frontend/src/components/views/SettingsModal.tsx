import React, { useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { StatusIndicator } from '../common/StatusIndicator';
import { Server, Keyboard, Info, RefreshCw } from 'lucide-react';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const SettingsContent: React.FC = () => {
  const { health, refreshProjects } = useStudio();
  const { addToast } = useToast();
  const [isTesting, setIsTesting] = useState(false);
  const [lastCheckError, setLastCheckError] = useState<string | null>(null);

  const handleTestConnection = async () => {
    try {
      setIsTesting(true);
      setLastCheckError(null);
      await api.getHealth();
      await refreshProjects();
      addToast({
        type: 'success',
        title: 'Backend connected',
        message: 'FastAPI health check succeeded.',
      });
    } catch (err: any) {
      const msg = err?.message || 'Could not reach FastAPI backend.';
      setLastCheckError(msg);
      addToast({
        type: 'error',
        title: 'Connection failed',
        message: msg,
      });
    } finally {
      setIsTesting(false);
    }
  };

  const isHealthy = health?.status === 'healthy';
  const implementedControls = [
    { input: 'Left-click + drag', action: 'Orbit 3D viewport camera' },
    { input: 'Right-click + drag', action: 'Pan 3D viewport camera' },
    { input: 'Scroll wheel', action: 'Zoom 3D viewport camera' },
    { input: 'Esc', action: 'Close active dialog or drawer' },
    { input: 'Tab / Shift+Tab', action: 'Move keyboard focus across controls' },
  ];

  return (
    <div className="space-y-5">
      {/* Backend Connection & Runtime */}
      <section className="space-y-3 pb-4 border-b border-[#323633]">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Server className="w-4 h-4 text-[#D6A76A]" aria-hidden="true" />
            <h3 className="text-[15px] font-semibold text-[#E9E6DF]">Backend connection</h3>
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={handleTestConnection}
            isLoading={isTesting}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Test connection
          </Button>
        </div>

        <dl className="grid grid-cols-1 sm:grid-cols-2 gap-2 p-3 rounded border border-[#323633] bg-[#171918] text-xs font-mono">
          <div className="flex items-center justify-between gap-2">
            <dt className="text-[#A8A49B]">Status</dt>
            <dd>
              <StatusIndicator
                tone={isHealthy ? 'success' : 'warning'}
                label={isHealthy ? 'Healthy' : 'Offline'}
                compact
              />
            </dd>
          </div>
          <div className="flex items-center justify-between gap-2">
            <dt className="text-[#A8A49B]">Compute device</dt>
            <dd className="text-[#E9E6DF]">
              {health?.hardware?.device ? health.hardware.device.toUpperCase() : 'Unavailable'}
            </dd>
          </div>
          <div className="flex items-center justify-between gap-2">
            <dt className="text-[#A8A49B]">Python runtime</dt>
            <dd className="text-[#E9E6DF]">{health?.hardware?.python_version || 'Unavailable'}</dd>
          </div>
          <div className="flex items-center justify-between gap-2">
            <dt className="text-[#A8A49B]">API proxy</dt>
            <dd className="text-[#E9E6DF]">/api</dd>
          </div>
        </dl>

        {lastCheckError && (
          <p role="alert" className="text-xs text-[#E07A70]">
            {lastCheckError}
          </p>
        )}
      </section>

      {/* Verified Controls */}
      <section className="space-y-2.5 pb-4 border-b border-[#323633]">
        <div className="flex items-center gap-2">
          <Keyboard className="w-4 h-4 text-[#D6A76A]" aria-hidden="true" />
          <h3 className="text-[15px] font-semibold text-[#E9E6DF]">Verified controls</h3>
        </div>
        <div className="border border-[#323633] rounded bg-[#171918] divide-y divide-[#323633]">
          {implementedControls.map((item) => (
            <div key={item.input} className="px-3 py-2 flex items-center justify-between gap-4 text-xs">
              <span className="text-[#E9E6DF]">{item.action}</span>
              <kbd className="font-mono text-[11px] px-1.5 py-0.5 rounded-sm bg-[#232624] border border-[#4A504C] text-[#D6A76A]">
                {item.input}
              </kbd>
            </div>
          ))}
        </div>
      </section>

      {/* Removed Unwired Placeholders Notice */}
      <section className="flex items-start gap-2.5 p-3 rounded border border-[#323633] bg-[#171918] text-xs text-[#A8A49B]">
        <Info className="w-4 h-4 text-[#A8A49B] flex-shrink-0 mt-0.5" aria-hidden="true" />
        <p className="leading-relaxed">
          GPU inference (Stable Diffusion, Depth Anything V2, and TripoSR) runs externally via Google Colab job bundles rather than local host preferences. Unwired render-quality, FPS-cap, and custom API-URL placeholders were removed during Stage 10B.
        </p>
      </section>
    </div>
  );
};

export const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose }) => {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Application settings"
      description="Runtime connection status and verified workstation controls."
      maxWidth="md"
    >
      <SettingsContent />
    </Modal>
  );
};
