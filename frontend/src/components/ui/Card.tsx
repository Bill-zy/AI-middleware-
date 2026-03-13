import type { ReactNode } from 'react';

interface CardProps {
  title?: string;
  children: ReactNode;
  hover?: boolean;
  className?: string;
  onClick?: () => void;
}

export function Card({
  title,
  children,
  hover = false,
  className = '',
  onClick,
}: CardProps) {
  return (
    <div
      className={[
        'bg-[#1a1a24] rounded-xl border border-[#2d2d3a] p-4',
        hover && 'hover:bg-[#252532] cursor-pointer transition-colors',
        onClick && 'cursor-pointer',
        className,
      ].join(' ')}
      onClick={onClick}
    >
      {title && (
        <h3 className="text-lg font-semibold text-gray-100 mb-3">
          {title}
        </h3>
      )}
      {children}
    </div>
  );
}