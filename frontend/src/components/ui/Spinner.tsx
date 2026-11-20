import { cn } from '../../lib/cn';

interface SpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

const SIZE_CLASSES = {
  sm: 'h-3.5 w-3.5 border-2',
  md: 'h-5 w-5 border-2',
  lg: 'h-8 w-8 border-[3px]',
};

/** Indicateur de chargement. */
export function Spinner({ size = 'md', className }: SpinnerProps) {
  return (
    <span
      role="status"
      aria-label="Chargement"
      className={cn(
        'inline-block animate-spin rounded-full border-current border-t-transparent text-brand-600',
        SIZE_CLASSES[size],
        className,
      )}
    />
  );
}
