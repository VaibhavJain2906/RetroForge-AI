import { useState } from 'react';
import { StudioProvider, useStudio } from './context/StudioContext';
import { ToastProvider } from './context/ToastContext';
import { ToastContainer } from './components/common/ToastContainer';
import { Topbar } from './components/layout/Topbar';
import { StatusBar } from './components/layout/StatusBar';
import { CreateProjectModal } from './components/views/CreateProjectModal';
import { SettingsModal } from './components/views/SettingsModal';
import { JobHistoryDrawer } from './components/studio/JobHistoryDrawer';

// Views
import { DashboardView } from './components/views/DashboardView';
import { AssetImporterView } from './components/views/AssetImporterView';
import { GenerationStudioView } from './components/views/GenerationStudioView';
import { EvaluationView } from './components/views/EvaluationView';
import { ExportView } from './components/views/ExportView';
import { SettingsView } from './components/views/SettingsView';

function StudioLayout() {
  const { view } = useStudio();
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isJobHistoryOpen, setIsJobHistoryOpen] = useState(false);

  return (
    <div className="flex flex-col h-screen w-full bg-[#171918] text-[#E9E6DF] overflow-hidden font-sans">
      {/* Compact Application Toolbar (48px) */}
      <Topbar
        onOpenCreateProject={() => setIsCreateOpen(true)}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />

      {/* Main Studio Workspace */}
      <main className="flex-1 flex min-h-0 overflow-hidden relative bg-[#171918]">
        {view === 'dashboard' && <DashboardView onOpenCreateProject={() => setIsCreateOpen(true)} />}
        {view === 'importer' && <AssetImporterView />}
        {view === 'studio' && <GenerationStudioView />}
        {view === 'evaluation' && <EvaluationView />}
        {view === 'export' && <ExportView />}
        {view === 'settings' && <SettingsView />}
      </main>

      {/* Compact Bottom Status & Job History Bar (28px) */}
      <StatusBar onOpenJobHistory={() => setIsJobHistoryOpen(true)} />

      {/* Global Dialogs, Drawers & Notifications */}
      <CreateProjectModal isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} />
      <SettingsModal isOpen={isSettingsOpen} onClose={() => setIsSettingsOpen(false)} />
      <JobHistoryDrawer isOpen={isJobHistoryOpen} onClose={() => setIsJobHistoryOpen(false)} />
      <ToastContainer />
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <StudioProvider>
        <StudioLayout />
      </StudioProvider>
    </ToastProvider>
  );
}
