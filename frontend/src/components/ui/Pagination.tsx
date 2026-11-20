import { Button } from './Button';
import { formatEntier } from '../../lib/format';
import type { PageMeta } from '../../types';

interface PaginationProps {
  meta: PageMeta;
  onChange: (page: number) => void;
}

/** Barre de pagination basée sur les métadonnées renvoyées par l'API. */
export function Pagination({ meta, onChange }: PaginationProps) {
  if (meta.total_pages <= 1) return null;

  const page = meta.page;
  const totalPages = meta.total_pages;

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 px-5 py-3 text-sm text-slate-600">
      <span>
        {formatEntier(meta.total)} résultat(s) — page {page} sur {totalPages}
      </span>
      <div className="flex items-center gap-2">
        <Button
          variant="outline"
          size="sm"
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
        >
          Précédent
        </Button>
        <Button
          variant="outline"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onChange(page + 1)}
        >
          Suivant
        </Button>
      </div>
    </div>
  );
}
