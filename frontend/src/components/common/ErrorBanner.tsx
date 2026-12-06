import React from 'react';
import { AlertCircle } from 'lucide-react';

interface ErrorBannerProps {
  title?: string;
  message: string;
  action?: React.ReactNode;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({ title = 'Error', message, action }) => {
  return (
    <div
      role="alert"
      className="flex items-start justify-between gap-3 p-3 rounded border border-[#E07A70]/50 bg-[#E07A70]/10 text-[#E9E6DF]"
    >
      <div className="flex items-start gap-2.5 min-w-0">
        <AlertCircle className="w-4 h-4 text-[#E07A70] flex-shrink-0 mt-0.5" aria-hidden="true" />
        <div className="min-w-0">
          <div className="text-[13px] font-semibold text-[#E07A70]">{title}</div>
          <p className="text-xs text-[#E9E6DF] mt-0.5 break-words">{message}</p>
        </div>
      </div>
      {action && <div className="flex-shrink-0">{action}</div>}
    </div>
  );
};
