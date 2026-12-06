import React, { useMemo, useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Project } from '../../types';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import { EmptyState } from '../common/EmptyState';
import { StatusIndicator, StatusTone } from '../common/StatusIndicator';
import {
  FolderPlus,
  DownloadCloud,
  Search,
  Trash2,
  ArrowRight,
  FolderOpen,
  Grid3X3,
} from 'lucide-react';

interface DashboardViewProps {
  onOpenCreateProject: () => void;
}

type SortKey = 'updated' | 'name' | 'status';

const SAMPLE_ENVIRONMENTS = [
  {
    id: 'demo_stone_crypt',
    name: 'Demo: Stone Crypt',
    dimensions: '16×16 tiles',
    summary: 'Procedural dungeon walls, flagstone floor, and stone relief baseline.',
  },
  {
    id: 'demo_forest_village',
    name: 'Demo: Forest Village',
    dimensions: '24×24 tiles',
    summary: 'Multi-tile terrain with foliage, paths, and village structures.',
  },
  {
    id: 'demo_retro_ruins',
    name: 'Demo: Retro Ruins',
    dimensions: '16×16 tiles',
    summary: 'Weathered masonry tileset and multi-layer elevation layout.',
  },
];

function isDemoProject(proj: Project): boolean {
  return proj.id.startsWith('demo_') || proj.name.startsWith('Demo:') || Boolean(proj.metadata?.is_demo);
}

function getProjectStatus(proj: Project): { tone: StatusTone; label: string } {
  if (proj.status === 'error') return { tone: 'error', label: 'Error' };
  if (proj.status === 'processing') return { tone: 'processing', label: 'Processing' };
  if (proj.status === 'completed') return { tone: 'success', label: 'Terrain ready' };
  if (proj.has_tileset && proj.has_map) return { tone: 'success', label: 'Assets ready' };
  if (proj.has_tileset || proj.has_map) return { tone: 'warning', label: 'Partial assets' };
  return { tone: 'neutral', label: 'Empty' };
}

function formatDimensions(proj: Project): string {
  const md = proj.metadata || {};
  if (md.map_width && md.map_height) return `${md.map_width}×${md.map_height} tiles`;
  if (md.tile_width && md.tile_height) return `${md.tile_width}×${md.tile_height} px`;
  return proj.has_map ? 'Map loaded' : 'No map';
}

const ProjectGridThumb: React.FC<{ project: Project }> = ({ project }) => {
  const [imgFailed, setImgFailed] = useState(false);

  if (project.has_tileset && !imgFailed) {
    return (
      <div
        className="w-12 h-12 rounded border border-[#323633] bg-[#171918] overflow-hidden grid grid-cols-2 grid-rows-2 flex-shrink-0"
        aria-hidden="true"
      >
        {[0, 1, 2, 3].map((idx) => (
          <img
            key={idx}
            src={`/api/tilesets/${project.id}/tiles/${idx}.png`}
            alt=""
            onError={() => setImgFailed(true)}
            className="w-full h-full object-cover [image-rendering:pixelated]"
          />
        ))}
      </div>
    );
  }

  // Fallback restrained tile-grid representation when no tileset is uploaded
  const activeCells = project.has_map ? 6 : 0;
  return (
    <div
      className="w-12 h-12 rounded border border-[#323633] bg-[#171918] p-1 grid grid-cols-4 gap-0.5 flex-shrink-0"
      aria-hidden="true"
    >
      {Array.from({ length: 16 }).map((_, idx) => {
        const filled = idx < activeCells;
        return (
          <span
            key={idx}
            className={filled ? 'rounded-[1px] bg-[#789580]/65' : 'rounded-[1px] bg-[#232624]'}
          />
        );
      })}
    </div>
  );
};

export const DashboardView: React.FC<DashboardViewProps> = ({ onOpenCreateProject }) => {
  const {
    projects,
    activeProject,
    setActiveProject,
    setView,
    deleteProject,
    refreshProjects,
    isLoadingProjects,
  } = useStudio();
  const { addToast } = useToast();

  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<SortKey>('updated');
  const [isDemoModalOpen, setIsDemoModalOpen] = useState(false);
  const [isImportingDemos, setIsImportingDemos] = useState(false);
  const [projectToDelete, setProjectToDelete] = useState<Project | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const filteredProjects = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = projects.filter(
      (p) =>
        !q ||
        p.name.toLowerCase().includes(q) ||
        p.id.toLowerCase().includes(q) ||
        (p.description || '').toLowerCase().includes(q)
    );
    return [...list].sort((a, b) => {
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      if (sortBy === 'status') return (a.status || '').localeCompare(b.status || '');
      return new Date(b.updated_at || b.created_at).getTime() - new Date(a.updated_at || a.created_at).getTime();
    });
  }, [projects, searchQuery, sortBy]);

  const handleImportDemos = async () => {
    try {
      setIsImportingDemos(true);
      const res = await api.importDemoProjects();
      await refreshProjects();
      setIsDemoModalOpen(false);
      const count = Array.isArray(res?.imported) ? res.imported.length : 3;
      addToast({
        type: 'success',
        title: 'Sample projects ready',
        message: `Verified ${count} sample environments (Stone Crypt, Forest Village, Retro Ruins).`,
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Sample import failed',
        message: err?.message || 'Could not import sample projects.',
      });
    } finally {
      setIsImportingDemos(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!projectToDelete) return;
    try {
      setIsDeleting(true);
      await deleteProject(projectToDelete.id);
      setProjectToDelete(null);
    } finally {
      setIsDeleting(false);
    }
  };

  const openInStudio = (proj: Project) => {
    setActiveProject(proj);
    setView(proj.has_tileset || proj.has_map ? 'studio' : 'importer');
  };

  return (
    <div className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8 max-w-6xl mx-auto w-full space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[#323633]">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#E9E6DF]">Projects</h1>
          <p className="text-[13px] text-[#A8A49B] mt-1">
            Open an existing level workspace, create a new project, or import verified sample environments.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            onClick={() => setIsDemoModalOpen(true)}
            icon={<DownloadCloud className="w-4 h-4" />}
          >
            Import sample project
          </Button>
          <Button
            variant="primary"
            onClick={onOpenCreateProject}
            icon={<FolderPlus className="w-4 h-4" />}
          >
            New project
          </Button>
        </div>
      </div>

      {/* Search & Sort Toolbar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <label htmlFor="project-search" className="sr-only">
            Search projects
          </label>
          <Search
            className="w-4 h-4 text-[#A8A49B] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
            aria-hidden="true"
          />
          <input
            id="project-search"
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search projects by name or ID..."
            className="w-full h-9 pl-9 pr-3 rounded bg-[#232624] border border-[#323633] text-[13px] text-[#E9E6DF] placeholder-[#848078] focus:border-[#D6A76A] focus:outline-none"
          />
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="project-sort" className="text-xs text-[#A8A49B]">
            Sort by
          </label>
          <select
            id="project-sort"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as SortKey)}
            className="h-9 px-2.5 rounded bg-[#232624] border border-[#323633] text-[13px] text-[#E9E6DF] focus:border-[#D6A76A] focus:outline-none cursor-pointer"
          >
            <option value="updated">Last modified</option>
            <option value="name">Name (A–Z)</option>
            <option value="status">Status</option>
          </select>
        </div>
      </div>

      {/* Project Library List */}
      {isLoadingProjects ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3" aria-busy="true" aria-label="Loading projects">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded bg-[#232624] border border-[#323633] animate-pulse" />
          ))}
        </div>
      ) : filteredProjects.length === 0 ? (
        <EmptyState
          icon={<Grid3X3 className="w-5 h-5" />}
          title={searchQuery ? 'No matching projects' : 'No projects in library'}
          description={
            searchQuery
              ? `No projects match "${searchQuery}". Clear your search or create a new project.`
              : 'Create a project to upload your own 2D tileset and Tiled map, or import the verified sample environments.'
          }
          action={
            searchQuery ? (
              <Button variant="secondary" onClick={() => setSearchQuery('')}>
                Clear search
              </Button>
            ) : (
              <div className="flex items-center gap-2">
                <Button variant="secondary" onClick={() => setIsDemoModalOpen(true)}>
                  Import sample project
                </Button>
                <Button variant="primary" onClick={onOpenCreateProject}>
                  New project
                </Button>
              </div>
            )
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {filteredProjects.map((proj) => {
            const isSelected = activeProject?.id === proj.id;
            const status = getProjectStatus(proj);
            const demo = isDemoProject(proj);
            const modified = proj.updated_at || proj.created_at;

            return (
              <article
                key={proj.id}
                className={`rounded border p-4 bg-[#232624] flex flex-col justify-between gap-3 transition-colors ${
                  isSelected ? 'border-[#D6A76A]' : 'border-[#323633] hover:border-[#4A504C]'
                }`}
              >
                <div className="flex items-start gap-3 min-w-0">
                  <ProjectGridThumb project={proj} />
                  <div className="flex-1 min-w-0">
                    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
                      <div className="flex items-start sm:items-center gap-2 min-w-0">
                        <h2
                          className="text-[15px] font-semibold text-[#E9E6DF] break-words sm:truncate"
                          title={`${proj.name} (${proj.id})`}
                        >
                          {proj.name}
                        </h2>
                        {demo && (
                          <span className="text-[11px] font-mono px-1.5 py-0.5 rounded-sm bg-[#171918] border border-[#4A504C] text-[#D6A76A] flex-shrink-0">
                            Sample
                          </span>
                        )}
                      </div>
                      <div className="flex-shrink-0">
                        <StatusIndicator tone={status.tone} label={status.label} compact />
                      </div>
                    </div>

                    <p className="text-xs text-[#A8A49B] mt-1 line-clamp-2">
                      {proj.description || 'No description provided.'}
                    </p>
                  </div>
                </div>

                {/* Metadata & Actions */}
                <div className="pt-2.5 border-t border-[#323633] flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 font-mono text-[11px] text-[#A8A49B] min-w-0">
                    <span>{formatDimensions(proj)}</span>
                    <span>
                      · {proj.has_tileset ? 'Tileset' : 'No tileset'} / {proj.has_map ? 'Map' : 'No map'}
                    </span>
                    {modified && (
                      <span>· {new Date(modified).toLocaleDateString()}</span>
                    )}
                  </div>

                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <button
                      type="button"
                      onClick={() => setProjectToDelete(proj)}
                      aria-label={`Delete project ${proj.name}`}
                      title={`Delete ${proj.name}`}
                      className="p-1.5 min-w-[32px] min-h-[32px] rounded border border-transparent text-[#A8A49B] hover:text-[#E07A70] hover:bg-[#171918] hover:border-[#323633] flex items-center justify-center transition-colors"
                    >
                      <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                    </button>

                    <Button
                      variant={isSelected ? 'primary' : 'secondary'}
                      size="sm"
                      onClick={() => openInStudio(proj)}
                      icon={proj.has_tileset ? <ArrowRight className="w-3.5 h-3.5" /> : <FolderOpen className="w-3.5 h-3.5" />}
                    >
                      {proj.has_tileset ? 'Open studio' : 'Import assets'}
                    </Button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Sample Project Import Dialog */}
      <Modal
        isOpen={isDemoModalOpen}
        onClose={() => setIsDemoModalOpen(false)}
        title="Import sample projects"
        description="Import three sample environments. Existing samples won't be duplicated."
        maxWidth="md"
      >
        <div className="space-y-4">
          <div className="divide-y divide-[#323633] border border-[#323633] rounded bg-[#171918]">
            {SAMPLE_ENVIRONMENTS.map((sample) => (
              <div key={sample.id} className="p-3 flex items-start justify-between gap-3">
                <div>
                  <div className="text-[13px] font-semibold text-[#E9E6DF]">{sample.name}</div>
                  <p className="text-xs text-[#A8A49B] mt-0.5">{sample.summary}</p>
                </div>
                <span className="font-mono text-[11px] text-[#D6A76A] bg-[#232624] border border-[#323633] px-1.5 py-0.5 rounded-sm flex-shrink-0">
                  {sample.dimensions}
                </span>
              </div>
            ))}
          </div>

          <p className="text-xs text-[#A8A49B]">
            Sample environments use deterministic CPU procedural terrain and Sobel normals by default and will not duplicate existing demo records.
          </p>

          <div className="flex items-center justify-end gap-2 pt-2 border-t border-[#323633]">
            <Button variant="ghost" onClick={() => setIsDemoModalOpen(false)} disabled={isImportingDemos}>
              Cancel
            </Button>
            <Button
              variant="primary"
              onClick={handleImportDemos}
              isLoading={isImportingDemos}
              icon={<DownloadCloud className="w-4 h-4" />}
            >
              Import sample environments
            </Button>
          </div>
        </div>
      </Modal>

      {/* Delete Confirmation Dialog */}
      <Modal
        isOpen={Boolean(projectToDelete)}
        onClose={() => setProjectToDelete(null)}
        title="Delete project"
        description="This permanently removes the project record and its generated files from local storage."
        maxWidth="sm"
      >
        {projectToDelete && (
          <div className="space-y-4">
            <p className="text-[13px] text-[#E9E6DF]">
              Delete <strong className="font-semibold">{projectToDelete.name}</strong>{' '}
              <span className="font-mono text-xs text-[#A8A49B]">({projectToDelete.id})</span>?
            </p>
            <div className="flex items-center justify-end gap-2 pt-2 border-t border-[#323633]">
              <Button variant="ghost" onClick={() => setProjectToDelete(null)} disabled={isDeleting}>
                Cancel
              </Button>
              <Button variant="danger" onClick={handleConfirmDelete} isLoading={isDeleting}>
                Delete project
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
