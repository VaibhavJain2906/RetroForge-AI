import React from 'react';
import { Loader2 } from 'lucide-react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'accent';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
  icon?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  isLoading = false,
  icon,
  className = '',
  disabled,
  ...props
}) => {
  const baseStyles =
    'inline-flex items-center justify-center font-medium rounded transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E9C28D] disabled:opacity-45 disabled:cursor-not-allowed select-none';

  const sizeStyles = {
    sm: 'text-[13px] min-h-[32px] px-2.5 py-1 gap-1.5',
    md: 'text-[13px] min-h-[36px] px-3.5 py-1.5 gap-2',
    lg: 'text-sm min-h-[40px] px-4 py-2 gap-2',
  };

  const variantStyles = {
    primary: 'bg-[#D6A76A] hover:bg-[#E0B57D] text-[#171918] font-semibold border border-[#D6A76A]',
    secondary: 'bg-[#2C302D] hover:bg-[#313633] text-[#E9E6DF] border border-[#4A504C]',
    ghost: 'bg-transparent hover:bg-[#2C302D] text-[#A8A49B] hover:text-[#E9E6DF] border border-transparent',
    danger: 'bg-[#2C302D] hover:bg-[#3A2726] text-[#E07A70] border border-[#E07A70]/60',
    accent: 'bg-[#789580] hover:bg-[#86A38E] text-[#171918] font-semibold border border-[#789580]',
  };

  return (
    <button
      className={`${baseStyles} ${sizeStyles[size]} ${variantStyles[variant]} ${className}`}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? (
        <Loader2 className="w-3.5 h-3.5 animate-spin flex-shrink-0" aria-hidden="true" />
      ) : icon ? (
        <span className="flex-shrink-0" aria-hidden="true">{icon}</span>
      ) : null}
      <span>{children}</span>
    </button>
  );
};
