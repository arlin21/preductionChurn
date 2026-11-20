import { Link } from 'react-router-dom';

/** Page 404 : route inexistante. */
export function Introuvable() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-100 p-6 text-center">
      <p className="text-5xl font-bold text-slate-300">404</p>
      <h1 className="text-xl font-semibold text-slate-800">Page introuvable</h1>
      <p className="max-w-md text-sm text-slate-500">
        La page demandée n'existe pas ou a été déplacée.
      </p>
      <Link
        to="/tableau-de-bord"
        className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
      >
        Retour au tableau de bord
      </Link>
    </div>
  );
}
