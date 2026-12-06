import React from 'react';

interface RetroForgeMarkProps {
  size?: number;
  className?: string;
}

/**
 * Compact geometric mark derived from a tile grid and isometric voxel extrusion.
 */
export const RetroForgeMark: React.FC<RetroForgeMarkProps> = ({ size = 20, className = '' }) => {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <rect x="1" y="1" width="22" height="22" rx="3" fill="#171918" stroke="#323633" strokeWidth="1" />
      <polygon points="12,4 19,8 12,12 5,8" fill="#D6A76A" />
      <polygon points="5,8 12,12 12,20 5,16" fill="#789580" />
      <polygon points="19,8 12,12 12,20 19,16" fill="#2C302D" stroke="#D6A76A" strokeWidth="0.9" />
      <line x1="8.5" y1="6" x2="15.5" y2="10" stroke="#171918" strokeWidth="0.8" strokeOpacity="0.6" />
      <line x1="15.5" y1="6" x2="8.5" y2="10" stroke="#171918" strokeWidth="0.8" strokeOpacity="0.6" />
    </svg>
  );
};
