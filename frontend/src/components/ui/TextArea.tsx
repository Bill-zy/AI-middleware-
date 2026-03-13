import type { TextareaHTMLAttributes } from 'react';

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
}

export function TextArea({
  label,
  className = '',
  id,
  rows = 4,
  ...props
}: TextAreaProps) {
  const textareaId = id || `textarea-${label?.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={textareaId} className="text-sm text-gray-400">
          {label}
        </label>
      )}
      <textarea
        id={textareaId}
        rows={rows}
        className={[
          'w-full bg-[#252532] rounded-lg border px-3 py-2 text-base text-gray-100',
          'placeholder:text-gray-500 resize-y',
          'focus:outline-none focus:ring-2 focus:ring-[#6366f1] focus:border-[#6366f1]',
          'border-[#2d2d3a]',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          className,
        ].join(' ')}
        {...props}
      />
    </div>
  );
}