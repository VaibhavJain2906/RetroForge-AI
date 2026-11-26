import { useState } from 'react';
import { StudioProvider, useStudio } from './context/StudioContext';
import { ToastProvider } from './context/ToastContext';
import { ToastContainer } from './components/common/ToastContainer';
import { Sidebar } from './components/layout/Sidebar';
import { Topbar } from './components/layout/Topbar';
import { StatusBar } from './components/layout/StatusBar';
import { CreateProjectModal } from './components/views/CreateProjectModal';

// Views
import { DashboardView } from './components/views/DashboardView';
import { AssetImporterView } from './components/views/AssetImporterView';
import { GenerationStudioView } from './components/views/GenerationStudioView';
import { EvaluationView } from './components/views/EvaluationView';
import { ExportView } from './components/views/ExportView';
import { SettingsView } from './components/views/SettingsView';

function StudioLayout() {
  const { view } = useStudio();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [isCreateOpen, setIsCreateOpen] = useState(false);

  return (
    <div className="flex h-screen w-screen bg-[#070b14] text-slate-100 overflow-hidden font-sans selection:bg-sky-500/30 selection:text-sky-200">
      {/* Collapsible Left Navigation Dock */}
      <Sidebar collapsed={sidebarCollapsed} setCollapsed={setSidebarCollapsed} />

      {/* Main Studio Core Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Global Studio Topbar */}
        <Topbar onOpenCreateProject={() => setIsCreateOpen(true)} />

        {/* Dynamic Studio View Container */}
        <main className="flex-1 flex overflow-hidden relative">
          {view === 'dashboard' && <DashboardView onOpenCreateProject={() => setIsCreateOpen(true)} />}
          {view === 'importer' && <AssetImporterView />}
          {view === 'studio' && <GenerationStudioView />}
          {view === 'evaluation' && <EvaluationView />}
          {view === 'export' && <ExportView />}
          {view === 'settings' && <SettingsView />}
        </main>

        {/* Bottom Status & Hardware Telemetry Dock */}
        <StatusBar />
      </div>

      {/* Global Modals & Notifications */}
      <CreateProjectModal isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} />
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
