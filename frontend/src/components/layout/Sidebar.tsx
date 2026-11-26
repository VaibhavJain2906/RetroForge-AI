import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { StudioView } from '../../types';
import { 
  LayoutGrid, 
  UploadCloud, 
  Box, 
  Scale, 
  Download, 
  Settings, 
  ChevronLeft, 
  ChevronRight, 
  Sparkles,
  Layers
} from 'lucide-react';

interface SidebarProps {
  collapsed: boolean;
  setCollapsed: (val: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ collapsed, setCollapsed }) => {
  const { view, setView } = useStudio();

  const navItems: { id: StudioView; label: string; icon: React.ReactNode; badge?: string }[] = [
    { id: 'dashboard', label: 'Dashboard', icon: <LayoutGrid className="w-4 h-4" /> },
    { id: 'importer', label: 'Asset Importer', icon: <UploadCloud className="w-4 h-4" /> },
    { id: 'studio', label: 'Generation Studio', icon: <Box className="w-4 h-4" />, badge: 'Core' },
    { id: 'evaluation', label: 'Research Evaluation', icon: <Scale className="w-4 h-4" />, badge: 'RQ1-4' },
    { id: 'export', label: 'Export Manager', icon: <Download className="w-4 h-4" /> },
    { id: 'settings', label: 'Settings', icon: <Settings className="w-4 h-4" /> },
  ];

  return (
    <aside
      className={`h-full bg-slate-950 border-r border-slate-800/80 flex flex-col transition-all duration-300 z-30 select-none ${
        collapsed ? 'w-16' : 'w-60'
      }`}
    >
      {/* Brand logo */}
      <div className="h-14 border-b border-slate-800/80 flex items-center justify-between px-4">
        {!collapsed && (
          <div className="flex items-center space-x-2.5">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-tr from-sky-500 via-indigo-500 to-purple-600 flex items-center justify-center shadow-md shadow-sky-500/20">
              <Box className="w-4 h-4 text-white" />
            </div>
            <div>
              <span className="text-sm font-bold tracking-tight bg-gradient-to-r from-sky-400 to-purple-400 bg-clip-text text-transparent">
                RetroForge AI
              </span>
              <span className="block text-[9px] text-slate-500 font-mono -mt-0.5">STUDIO v1.0</span>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-8 h-8 mx-auto rounded-lg bg-gradient-to-tr from-sky-500 to-purple-600 flex items-center justify-center shadow-md">
            <Box className="w-4 h-4 text-white" />
          </div>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className={`p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800/60 transition-colors ${
            collapsed ? 'hidden' : 'block'
          }`}
          title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
      </div>

      {/* Navigation items */}
      <nav className="flex-1 py-4 px-2 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const isActive = view === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setView(item.id)}
              className={`w-full flex items-center px-3 py-2.5 rounded-xl text-xs font-medium transition-all group ${
                isActive
                  ? 'bg-sky-600/15 text-sky-400 border border-sky-500/30 shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
              } ${collapsed ? 'justify-center' : 'justify-between'}`}
              title={collapsed ? item.label : undefined}
            >
              <div className="flex items-center space-x-3">
                <span className={`${isActive ? 'text-sky-400' : 'text-slate-400 group-hover:text-slate-200'}`}>
                  {item.icon}
                </span>
                {!collapsed && <span>{item.label}</span>}
              </div>

              {!collapsed && item.badge && (
                <span
                  className={`text-[10px] font-mono px-1.5 py-0.2 rounded-md ${
                    item.badge === 'Core'
                      ? 'bg-sky-950 text-sky-400 border border-sky-800/80 font-semibold'
                      : 'bg-purple-950 text-purple-400 border border-purple-800/80'
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Collapse button when collapsed */}
      {collapsed && (
        <div className="p-2 border-t border-slate-800/80 flex justify-center">
          <button
            onClick={() => setCollapsed(false)}
            className="p-2 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Bottom version pill */}
      {!collapsed && (
        <div className="p-3 border-t border-slate-800/80 bg-slate-950/60">
          <div className="flex items-center justify-between text-[11px] text-slate-500">
            <span>Stage 02 Studio</span>
            <span className="font-mono text-emerald-400">Verified</span>
          </div>
        </div>
      )}
    </aside>
  );
};
