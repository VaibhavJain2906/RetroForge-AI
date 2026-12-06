import React, { useEffect, useState, useCallback } from 'react';
import { useStudio } from '../../context/StudioContext';
import { useToast } from '../../context/ToastContext';
import { api } from '../../services/api';
import { Drawer } from '../common/Drawer';
import { Button } from '../common/Button';
import { StatusIndicator, StatusTone } from '../common/StatusIndicator';
import { EmptyState } from '../common/EmptyState';
import { ErrorBanner } from '../common/ErrorBanner';
import { RefreshCw, RotateCcw, History } from 'lucide-react';

interface JobRecord {
  id: string;
  job_type?: string;
  mode?: string;
  stage?: string;
  status: string;
  error_message?: string | null;
  retry_of_job_id?: string | null;
  created_at?: string;
  completed_at?: string | null;
  updated_at?: string;
  result?: Record<string, any> | null;
  stats?: Record<string, any> | null;
}

function getJobTypeTitle(job: JobRecord): string {
  const m = (job.mode || job.job_type || '').toLowerCase();
  if (m === 'baseline' || m === 'terrain') return 'Terrain generation';
  if (m === 'genai' || m === 'diffusion') return 'Diffusion job';
  if (m === 'learned_depth' || m === 'depth') return 'Depth job';
  if (m.startsWith('prop') || m === 'prop_reconstruction') return 'Prop reconstruction';
  if (m === 'mesh_simplification' || m === 'optimization') return 'Mesh optimization';
  if (m === 'complete_scene') return 'Complete scene export';
  return job.mode || job.job_type || 'Job';
}

interface JobHistoryDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

function mapJobStatus(job: JobRecord): { tone: StatusTone; label: string } {
  const s = (job.status || '').toLowerCase();
  if (s === 'safety_filtered' || job.result?.safety_filter_triggered) {
    return { tone: 'warning', label: 'Safety-filtered output' };
  }
  if (s === 'awaiting_result' || s === 'exported' || s === 'bundle_exported') {
    return { tone: 'warning', label: 'Awaiting external Colab result' };
  }
  if (s === 'completed') {
    return { tone: 'success', label: 'Completed' };
  }
  if (s === 'failed' || s === 'error') {
    return { tone: 'error', label: 'Failed' };
  }
  if (s === 'processing' || s === 'running' || s === 'pending') {
    return { tone: 'processing', label: s === 'pending' ? 'Queued' : 'Running' };
  }
  return { tone: 'neutral', label: job.status || 'Unknown' };
}

export const JobHistoryDrawer: React.FC<JobHistoryDrawerProps> = ({ isOpen, onClose }) => {
  const { activeProject, refreshActiveProject } = useStudio();
  const { addToast } = useToast();
  const [jobs, setJobs] = useState<JobRecord[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryingId, setRetryingId] = useState<string | null>(null);

  const loadJobs = useCallback(async () => {
    if (!activeProject) {
      setJobs([]);
      return;
    }
    try {
      setIsLoading(true);
      setError(null);
      const list = await api.listJobs(activeProject.id);
      setJobs(Array.isArray(list) ? list : []);
    } catch (err: any) {
      setError(err.message || 'Failed to load job history.');
    } finally {
      setIsLoading(false);
    }
  }, [activeProject]);

  useEffect(() => {
    if (isOpen) {
      loadJobs();
    }
  }, [isOpen, loadJobs]);

  const handleRetry = async (jobId: string) => {
    if (!activeProject) return;
    try {
      setRetryingId(jobId);
      await api.retryJob(activeProject.id, jobId);
      addToast({
        type: 'success',
        title: 'Job retried',
        message: `Created traceable retry for job ${jobId}.`,
      });
      await Promise.all([loadJobs(), refreshActiveProject()]);
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Retry failed',
        message: err.message || 'Could not retry this job.',
      });
    } finally {
      setRetryingId(null);
    }
  };

  return (
    <Drawer
      isOpen={isOpen}
      onClose={onClose}
      title="Job history"
      subtitle={activeProject ? `Project: ${activeProject.name}` : 'No active project'}
      side="right"
    >
      <div className="space-y-3">
        <div className="flex items-center justify-between gap-2 pb-2 border-b border-[#323633]">
          <span className="text-xs font-mono text-[#A8A49B]">
            {jobs.length} {jobs.length === 1 ? 'record' : 'records'}
          </span>
          <Button
            variant="secondary"
            size="sm"
            onClick={loadJobs}
            isLoading={isLoading}
            disabled={!activeProject}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Refresh
          </Button>
        </div>

        {!activeProject ? (
          <EmptyState
            icon={<History className="w-5 h-5" />}
            title="No project selected"
            description="Open a project from the library to inspect its generation and Colab job history."
          />
        ) : error ? (
          <ErrorBanner
            title="Unable to fetch job history"
            message={error}
            action={
              <Button variant="secondary" size="sm" onClick={loadJobs}>
                Retry fetch
              </Button>
            }
          />
        ) : isLoading && jobs.length === 0 ? (
          <div className="space-y-2" aria-busy="true" aria-label="Loading job history">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 rounded border border-[#323633] bg-[#171918]/70 animate-pulse" />
            ))}
          </div>
        ) : jobs.length === 0 ? (
          <EmptyState
            icon={<History className="w-5 h-5" />}
            title="No jobs recorded"
            description="Run procedural terrain generation, export a Colab bundle, or optimize a prop mesh to record traceable jobs here."
          />
        ) : (
          <ul className="space-y-2">
            {jobs.map((job) => {
              const statusInfo = mapJobStatus(job);
              const canRetry = ['failed', 'error', 'safety_filtered'].includes((job.status || '').toLowerCase());
              const label = getJobTypeTitle(job);
              const runtimeMs = job.stats?.duration_ms ?? job.result?.stats?.duration_ms ?? job.result?.runtime_ms;
              const timestamp = job.created_at
                ? new Date(job.created_at).toLocaleString(undefined, {
                    month: 'short',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  })
                : '';

              return (
                <li
                  key={job.id}
                  className="p-3 rounded border border-[#323633] bg-[#171918] space-y-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-[13px] font-medium text-[#E9E6DF] truncate" title={label}>
                        {label}
                      </div>
                      <div className="text-[11px] font-mono text-[#A8A49B] flex flex-wrap items-center gap-x-2 gap-y-0.5 mt-0.5">
                        <span className="truncate">{job.id}</span>
                        {timestamp && <span>· {timestamp}</span>}
                        {runtimeMs != null && <span>· {Number(runtimeMs).toFixed(1)} ms</span>}
                      </div>
                    </div>
                    <StatusIndicator tone={statusInfo.tone} label={statusInfo.label} compact />
                  </div>

                  {job.retry_of_job_id && (
                    <div className="text-[11px] font-mono text-[#A8A49B]">
                      Retry of <span className="text-[#E9E6DF]">{job.retry_of_job_id}</span>
                    </div>
                  )}

                  {job.error_message && (
                    <p className="text-xs text-[#E07A70] bg-[#E07A70]/10 border border-[#E07A70]/30 rounded px-2 py-1 break-words">
                      {job.error_message}
                    </p>
                  )}

                  {canRetry && (
                    <div className="flex justify-end pt-1">
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => handleRetry(job.id)}
                        isLoading={retryingId === job.id}
                        icon={<RotateCcw className="w-3 h-3" />}
                      >
                        Retry job
                      </Button>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </Drawer>
  );
};
