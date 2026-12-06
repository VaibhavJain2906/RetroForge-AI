import React, { useId } from 'react';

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
  const inputId = useId();
  return (
    <div className={`space-y-1.5 ${disabled ? 'opacity-45 pointer-events-none' : ''}`}>
      <div className="flex items-center justify-between text-xs gap-2">
        <label htmlFor={inputId} className="text-[#E9E6DF] font-medium">
          {label}
        </label>
        <span className="font-mono tabular-nums text-[#D6A76A] bg-[#171918] px-1.5 py-0.5 rounded border border-[#323633] text-xs">
          {value.toFixed(step < 1 ? (step <= 0.01 ? 2 : 1) : 0)}
          {unit}
        </span>
      </div>
      <input
        id={inputId}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        disabled={disabled}
        className="w-full accent-[#D6A76A] bg-[#323633] h-1.5 rounded-sm appearance-none cursor-pointer"
      />
      {description && <p className="text-[11px] text-[#A8A49B] leading-snug">{description}</p>}
    </div>
  );
};
