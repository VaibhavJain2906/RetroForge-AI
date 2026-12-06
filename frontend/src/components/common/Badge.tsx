import React from 'react';

interface BadgeProps {
  variant?: 'healthy' | 'planned' | 'implemented' | 'processing' | 'warning' | 'neutral';
  children: React.ReactNode;
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({ variant = 'neutral', children, size = 'sm' }) => {
  const sizeStyles = size === 'sm' ? 'text-[11px] px-1.5 py-0.5' : 'text-xs px-2 py-0.5';

  const variantStyles = {
    healthy: 'bg-[#789580]/15 text-[#98B4A0] border border-[#789580]/40',
    implemented: 'bg-[#D6A76A]/15 text-[#D6A76A] border border-[#D6A76A]/40',
    planned: 'bg-[#2C302D] text-[#A8A49B] border border-[#4A504C]',
    processing: 'bg-[#D9A05B]/15 text-[#D9A05B] border border-[#D9A05B]/40',
    warning: 'bg-[#E07A70]/15 text-[#E07A70] border border-[#E07A70]/40',
    neutral: 'bg-[#2C302D] text-[#A8A49B] border border-[#323633]',
  };

  return (
    <span className={`inline-flex items-center gap-1 font-mono font-medium rounded-sm ${sizeStyles} ${variantStyles[variant]}`}>
      {children}
    </span>
  );
};
