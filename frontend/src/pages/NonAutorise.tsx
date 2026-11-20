import { Link } from 'react-router-dom';

/** Page 403 : accès refusé pour le rôle courant. */
export function NonAutorise() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-100 p-6 text-center">
      <p className="text-5xl font-bold text-slate-300">403</p>
      <h1 className="text-xl font-semibold text-slate-800">Accès non autorisé</h1>
      <p className="max-w-md text-sm text-slate-500">
        Votre compte ne dispose pas des droits nécessaires pour consulter cette page.
        Contactez un administrateur si vous pensez qu'il s'agit d'une erreur.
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
