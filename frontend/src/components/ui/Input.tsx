import type { InputHTMLAttributes } from 'react';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: boolean;
}

export function Input({
  label,
  error = false,
  className = '',
  id,
  ...props
}: InputProps) {
  const inputId = id || `input-${label?.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={inputId} className="text-sm text-gray-400">
          {label}
        </label>
      )}
      <input
        id={inputId}
        className={[
          'w-full bg-[#252532] rounded-lg border px-3 py-2 text-base text-gray-100',
          'placeholder:text-gray-500',
          'focus:outline-none focus:ring-2 focus:ring-[#6366f1] focus:border-[#6366f1]',
          error ? 'border-[#f04848] focus:ring-[#f04848]' : 'border-[#2d2d3a]',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          className,
        ].join(' ')}
        {...props}
      />
    </div>
  );
}