import { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { RoleBadge } from './RoleBadge';
import type { Role } from '../../types';

interface NavItem {
  to: string;
  label: string;
  roles: Role[];
}

// Menu de navigation, filtré selon le rôle de l'utilisateur connecté.
const NAV_ITEMS: NavItem[] = [
  { to: '/tableau-de-bord', label: 'Tableau de bord', roles: ['ADMIN', 'ANALYST', 'CLIENT'] },
  { to: '/espace-client', label: 'Espace client', roles: ['CLIENT'] },
  { to: '/jeux-de-donnees', label: 'Jeux de données', roles: ['ADMIN', 'ANALYST'] },
  { to: '/modeles', label: 'Modèles', roles: ['ADMIN', 'ANALYST'] },
  { to: '/predictions', label: 'Prédictions', roles: ['ADMIN', 'ANALYST'] },
  { to: '/clients-a-risque', label: 'Clients à risque', roles: ['ADMIN', 'ANALYST'] },
  { to: '/explications', label: 'Explications', roles: ['ADMIN', 'ANALYST'] },
  { to: '/evaluation', label: 'Évaluation', roles: ['ADMIN', 'ANALYST'] },
  { to: '/clients', label: 'Clients', roles: ['ADMIN', 'ANALYST'] },
  { to: '/utilisateurs', label: 'Utilisateurs', roles: ['ADMIN'] },
];

/** Disposition principale : barre latérale, en-tête et menu utilisateur. */
export function AppLayout() {
  const { utilisateur, deconnexion } = useAuth();
  const location = useLocation();
  const [menuOuvert, setMenuOuvert] = useState(false);

  if (!utilisateur) return null;

  const items = NAV_ITEMS.filter((item) => item.roles.includes(utilisateur.role));
  const titreCourant =
    items.find((item) => location.pathname.startsWith(item.to))?.label ?? 'Prédiction du churn';

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Barre latérale */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="flex h-16 items-center gap-2 border-b border-slate-200 px-5">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
            Ch
          </span>
          <span className="text-sm font-semibold text-slate-800">Prédiction Churn</span>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `block rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-800'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* En-tête */}
        <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <span className="md:hidden flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-xs font-bold text-white">
              Ch
            </span>
            <h1 className="truncate text-lg font-semibold text-slate-800">{titreCourant}</h1>
          </div>

          <div className="relative">
            <button
              type="button"
              onClick={() => setMenuOuvert((value) => !value)}
              className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-slate-100"
            >
              <span className="hidden text-right sm:block">
                <span className="block font-medium text-slate-700">{utilisateur.full_name}</span>
                <span className="block text-xs text-slate-400">{utilisateur.email}</span>
              </span>
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-200 text-sm font-semibold text-slate-600">
                {utilisateur.full_name.charAt(0).toUpperCase()}
              </span>
            </button>

            {menuOuvert && (
              <>
                <div
                  className="fixed inset-0 z-10"
                  onClick={() => setMenuOuvert(false)}
                  aria-hidden="true"
                />
                <div className="absolute right-0 z-20 mt-2 w-64 rounded-lg border border-slate-200 bg-white p-3 shadow-lg">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-slate-700">
                      {utilisateur.full_name}
                    </span>
                    <RoleBadge role={utilisateur.role} />
                  </div>
                  <p className="mb-3 truncate text-xs text-slate-400">{utilisateur.email}</p>
                  <button
                    type="button"
                    onClick={() => {
                      setMenuOuvert(false);
                      deconnexion();
                    }}
                    className="w-full rounded-md border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Se déconnecter
                  </button>
                </div>
              </>
            )}
          </div>
        </header>

        {/* Navigation mobile */}
        <nav className="flex gap-1 overflow-x-auto border-b border-slate-200 bg-white px-2 py-2 md:hidden">
          {items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-md px-3 py-1.5 text-xs font-medium ${
                  isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-100'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <main className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
