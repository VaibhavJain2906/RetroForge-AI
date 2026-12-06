import React from 'react';
import { useToast } from '../../context/ToastContext';
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from 'lucide-react';

export const ToastContainer: React.FC = () => {
  const { toasts, removeToast } = useToast();

  if (toasts.length === 0) return null;

  return (
    <div
      className="fixed bottom-24 sm:bottom-10 right-3 sm:right-4 z-50 flex flex-col gap-2 pointer-events-none max-w-[calc(100vw-1.5rem)]"
      aria-live="polite"
      aria-relevant="additions"
    >
      {toasts.map((toast) => {
        let Icon = Info;
        let accentBorder = 'border-l-[#D6A76A]';
        let iconClass = 'text-[#D6A76A]';

        if (toast.type === 'success') {
          Icon = CheckCircle2;
          accentBorder = 'border-l-[#789580]';
          iconClass = 'text-[#789580]';
        } else if (toast.type === 'error') {
          Icon = AlertCircle;
          accentBorder = 'border-l-[#E07A70]';
          iconClass = 'text-[#E07A70]';
        } else if (toast.type === 'warning') {
          Icon = AlertTriangle;
          accentBorder = 'border-l-[#D9A05B]';
          iconClass = 'text-[#D9A05B]';
        }

        return (
          <div
            key={toast.id}
            role={toast.type === 'error' ? 'alert' : 'status'}
            className={`pointer-events-auto flex items-start gap-2.5 p-3 rounded border border-[#323633] border-l-4 ${accentBorder} bg-[#232624] shadow-xl max-w-sm`}
          >
            <Icon className={`w-4 h-4 flex-shrink-0 mt-0.5 ${iconClass}`} aria-hidden="true" />
            <div className="flex-1 min-w-0">
              <h4 className="text-[13px] font-semibold text-[#E9E6DF]">{toast.title}</h4>
              {toast.message && (
                <p className="text-xs text-[#A8A49B] mt-0.5 leading-snug break-words">{toast.message}</p>
              )}
            </div>
            <button
              type="button"
              onClick={() => removeToast(toast.id)}
              aria-label={`Dismiss ${toast.title}`}
              className="p-1 rounded text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D] transition-colors flex-shrink-0"
            >
              <X className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
          </div>
        );
      })}
    </div>
  );
};
