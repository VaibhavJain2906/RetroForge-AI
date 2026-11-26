import React from 'react';

interface BadgeProps {
  variant?: 'healthy' | 'planned' | 'implemented' | 'processing' | 'warning' | 'neutral';
  children: React.ReactNode;
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({ variant = 'neutral', children, size = 'sm' }) => {
  const sizeStyles = size === 'sm' ? 'text-[10px] px-2 py-0.5' : 'text-xs px-2.5 py-1';

  const variantStyles = {
    healthy: 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/80',
    implemented: 'bg-sky-950/80 text-sky-400 border border-sky-800/80',
    planned: 'bg-purple-950/80 text-purple-400 border border-purple-800/80',
    processing: 'bg-amber-950/80 text-amber-400 border border-amber-800/80 animate-pulse',
    warning: 'bg-rose-950/80 text-rose-400 border border-rose-800/80',
    neutral: 'bg-slate-800 text-slate-300 border border-slate-700',
  };

  return (
    <span className={`inline-flex items-center font-mono font-medium rounded-full ${sizeStyles} ${variantStyles[variant]}`}>
      {children}
    </span>
  );
};
