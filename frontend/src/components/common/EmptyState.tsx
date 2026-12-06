import React from 'react';

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ icon, title, description, action }) => {
  return (
    <div className="border border-dashed border-[#323633] bg-[#171918]/60 rounded-md p-8 text-center flex flex-col items-center justify-center gap-3">
      {icon && (
        <div className="w-10 h-10 rounded bg-[#232624] border border-[#323633] flex items-center justify-center text-[#A8A49B]" aria-hidden="true">
          {icon}
        </div>
      )}
      <div className="max-w-md space-y-1">
        <h3 className="text-[15px] font-semibold text-[#E9E6DF]">{title}</h3>
        <p className="text-[13px] text-[#A8A49B] leading-relaxed">{description}</p>
      </div>
      {action && <div className="pt-1">{action}</div>}
    </div>
  );
};
