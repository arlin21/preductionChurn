import { cn } from '../../lib/cn';

interface ProgressBarProps {
  /** Progression entre 0 et 100. */
  value: number;
  className?: string;
  label?: string;
}

export function ProgressBar({ value, className, label }: ProgressBarProps) {
  const borne = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div className={cn('w-full', className)}>
      {label && (
        <div className="mb-1 flex items-center justify-between text-xs text-slate-500">
          <span>{label}</span>
          <span>{borne} %</span>
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={borne}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2 w-full overflow-hidden rounded-full bg-slate-200"
      >
        <div
          className="h-full rounded-full bg-brand-600 transition-all"
          style={{ width: `${borne}%` }}
        />
      </div>
    </div>
  );
}
