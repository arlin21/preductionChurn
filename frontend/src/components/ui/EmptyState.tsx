import type { ReactNode } from 'react';
import { cn } from '../../lib/cn';

interface EmptyStateProps {
  titre: string;
  description?: string;
  action?: ReactNode;
  className?: string;
}

/** État vide explicite : aucune donnée n'est inventée quand l'API renvoie une liste vide. */
export function EmptyState({ titre, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-slate-300 bg-slate-50/60 px-6 py-10 text-center',
        className,
      )}
    >
      <svg viewBox="0 0 24 24" fill="none" className="h-8 w-8 text-slate-300" aria-hidden="true">
        <path
          d="M4 7.5A2.5 2.5 0 0 1 6.5 5h11A2.5 2.5 0 0 1 20 7.5v9a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 16.5v-9Z"
          stroke="currentColor"
          strokeWidth="1.5"
        />
        <path d="M4 9h16" stroke="currentColor" strokeWidth="1.5" />
      </svg>
      <p className="text-sm font-semibold text-slate-700">{titre}</p>
      {description && <p className="max-w-md text-sm text-slate-500">{description}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}
