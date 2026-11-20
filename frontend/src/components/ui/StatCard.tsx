import type { ReactNode } from 'react';
import { Card, CardContent } from './Card';
import { cn } from '../../lib/cn';

interface StatCardProps {
  label: string;
  valeur: ReactNode;
  accent?: 'neutre' | 'indigo' | 'ambre' | 'rouge' | 'vert';
  aide?: string;
}

const ACCENTS = {
  neutre: 'text-slate-800',
  indigo: 'text-brand-700',
  ambre: 'text-amber-600',
  rouge: 'text-red-600',
  vert: 'text-emerald-600',
};

/** Carte d'indicateur (KPI). */
export function StatCard({ label, valeur, accent = 'neutre', aide }: StatCardProps) {
  return (
    <Card>
      <CardContent className="py-4">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
        <p className={cn('mt-1 text-2xl font-semibold', ACCENTS[accent])}>{valeur}</p>
        {aide && <p className="mt-1 text-xs text-slate-400">{aide}</p>}
      </CardContent>
    </Card>
  );
}
