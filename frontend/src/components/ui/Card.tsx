import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '../../lib/cn';

export function Card({ className, children, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      {...props}
      className={cn(
        'rounded-xl border border-slate-200 bg-white shadow-sm',
        className,
      )}
    >
      {children}
    </div>
  );
}

interface CardSectionProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

export function CardHeader({ className, children, ...props }: CardSectionProps) {
  return (
    <div
      {...props}
      className={cn('flex items-center justify-between gap-3 border-b border-slate-100 px-5 py-4', className)}
    >
      {children}
    </div>
  );
}

export function CardTitle({ className, children, ...props }: HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h2 {...props} className={cn('text-base font-semibold text-slate-800', className)}>
      {children}
    </h2>
  );
}

export function CardContent({ className, children, ...props }: CardSectionProps) {
  return (
    <div {...props} className={cn('px-5 py-4', className)}>
      {children}
    </div>
  );
}

export function CardFooter({ className, children, ...props }: CardSectionProps) {
  return (
    <div
      {...props}
      className={cn('flex items-center justify-end gap-2 border-t border-slate-100 px-5 py-4', className)}
    >
      {children}
    </div>
  );
}
