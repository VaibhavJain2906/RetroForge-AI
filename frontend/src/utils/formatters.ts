/**
 * Shared strict metric formatting utilities for Research Evaluation,
 * Scene Inspector, and Export summaries.
 *
 * Rules:
 * - Finite `0` renders as `"0"` (or `"0.00"` with fixed decimals), never `"—"`.
 * - `null` / `undefined` renders as `"Not measured"` (or `"N/A"` when marked inapplicable).
 * - `NaN` / `±Infinity` / non-numeric objects render as `"Unavailable"`, never `"NaN"`.
 */

export type MetricFallback = 'Not measured' | 'N/A' | 'Unavailable';

export interface FormatMetricOptions {
  decimals?: number;
  suffix?: string;
  notApplicable?: boolean;
  localeInteger?: boolean;
}

export function formatMetric(
  value: unknown,
  options: FormatMetricOptions = {}
): string {
  const { decimals, suffix = '', notApplicable = false, localeInteger = false } = options;
  if (notApplicable) return 'N/A';
  if (value === null || value === undefined || value === '') return 'Not measured';
  if (typeof value === 'object') return 'Unavailable';

  const num = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(num)) return 'Unavailable';

  let formatted: string;
  if (localeInteger) {
    formatted = Math.round(num).toLocaleString();
  } else if (typeof decimals === 'number') {
    formatted = num.toFixed(decimals);
  } else {
    formatted = String(num);
  }
  return suffix ? `${formatted}${suffix}` : formatted;
}

export function formatBytes(bytes: unknown): string {
  if (bytes === null || bytes === undefined || bytes === '') return 'Not measured';
  const num = typeof bytes === 'number' ? bytes : Number(bytes);
  if (!Number.isFinite(num) || num < 0) return 'Unavailable';
  if (num === 0) return '0 B';
  if (num < 1024) return `${Math.round(num)} B`;
  if (num < 1024 * 1024) return `${(num / 1024).toFixed(1)} KB`;
  return `${(num / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatDepthMethodLabel(method: string | null | undefined): string {
  if (!method || method === 'none') return 'No normal map';
  const map: Record<string, string> = {
    sobel_pseudo_relief: 'Sobel Pseudo-Relief (CPU)',
    depth_anything_v2_small: 'Depth Anything V2 Small',
    depth_anything_v2_base: 'Depth Anything V2 Base',
    midas_v21_small: 'MiDaS v2.1 Small',
  };
  return map[method] || method.replace(/_/g, ' ');
}
