import { forwardRef, type InputHTMLAttributes } from 'react';
import { cn } from '../../lib/cn';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  aide?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { label, error, aide, className, id, ...props },
  ref,
) {
  const inputId = id ?? props.name;
  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label htmlFor={inputId} className="text-sm font-medium text-slate-700">
          {label}
        </label>
      )}
      <input
        ref={ref}
        id={inputId}
        {...props}
        className={cn(
          'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100 disabled:bg-slate-50 disabled:text-slate-400',
          error && 'border-red-400 focus:border-red-500 focus:ring-red-100',
          className,
        )}
      />
      {aide && !error && <span className="text-xs text-slate-500">{aide}</span>}
      {error && <span className="text-xs text-red-600">{error}</span>}
    </div>
  );
});
