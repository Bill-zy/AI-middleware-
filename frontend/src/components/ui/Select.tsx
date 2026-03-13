import type { SelectHTMLAttributes } from 'react';

interface Option {
  value: string;
  label: string;
}

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  options: Option[];
}

export function Select({
  label,
  options,
  className = '',
  id,
  ...props
}: SelectProps) {
  const selectId = id || `select-${label?.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={selectId} className="text-sm text-gray-400">
          {label}
        </label>
      )}
      <select
        id={selectId}
        className={[
          'w-full bg-[#252532] rounded-lg border px-3 py-2 text-base text-gray-100',
          'focus:outline-none focus:ring-2 focus:ring-[#6366f1] focus:border-[#6366f1]',
          'border-[#2d2d3a]',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          className,
        ].join(' ')}
        {...props}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}