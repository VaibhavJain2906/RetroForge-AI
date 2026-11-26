import React from 'react';

interface SliderProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  onChange: (value: number) => void;
  description?: string;
  disabled?: boolean;
}

export const Slider: React.FC<SliderProps> = ({
  label,
  value,
  min,
  max,
  step = 0.1,
  unit = '',
  onChange,
  description,
  disabled = false,
}) => {
  return (
    <div className={`space-y-1.5 ${disabled ? 'opacity-50 pointer-events-none' : ''}`}>
      <div className="flex items-center justify-between text-xs">
        <label className="text-slate-300 font-medium">{label}</label>
        <span className="font-mono text-sky-400 bg-slate-950 px-2 py-0.5 rounded border border-slate-800 text-[11px]">
          {value.toFixed(step < 1 ? (step <= 0.01 ? 2 : 1) : 0)}
          {unit}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        disabled={disabled}
        className="w-full accent-sky-500 bg-slate-800 h-1.5 rounded-lg appearance-none cursor-pointer focus:outline-none"
      />
      {description && <p className="text-[10px] text-slate-500 leading-tight">{description}</p>}
    </div>
  );
};
