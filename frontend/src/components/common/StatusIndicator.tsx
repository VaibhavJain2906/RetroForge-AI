import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle, Clock, Loader2 } from 'lucide-react';

export type StatusTone = 'success' | 'warning' | 'error' | 'processing' | 'neutral';

interface StatusIndicatorProps {
  tone: StatusTone;
  label: string;
  compact?: boolean;
}

export const StatusIndicator: React.FC<StatusIndicatorProps> = ({ tone, label, compact = false }) => {
  const styles: Record<StatusTone, { color: string; icon: React.ReactNode }> = {
    success: {
      color: 'text-[#98B4A0]',
      icon: <CheckCircle2 className="w-3.5 h-3.5 text-[#789580] flex-shrink-0" aria-hidden="true" />,
    },
    warning: {
      color: 'text-[#D9A05B]',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-[#D9A05B] flex-shrink-0" aria-hidden="true" />,
    },
    error: {
      color: 'text-[#E07A70]',
      icon: <XCircle className="w-3.5 h-3.5 text-[#E07A70] flex-shrink-0" aria-hidden="true" />,
    },
    processing: {
      color: 'text-[#D6A76A]',
      icon: <Loader2 className="w-3.5 h-3.5 text-[#D6A76A] animate-spin flex-shrink-0" aria-hidden="true" />,
    },
    neutral: {
      color: 'text-[#A8A49B]',
      icon: <Clock className="w-3.5 h-3.5 text-[#A8A49B] flex-shrink-0" aria-hidden="true" />,
    },
  };

  const current = styles[tone];

  return (
    <span className={`inline-flex items-center gap-1.5 font-mono ${compact ? 'text-[11px]' : 'text-xs'} ${current.color}`}>
      {current.icon}
      <span className="truncate">{label}</span>
    </span>
  );
};
