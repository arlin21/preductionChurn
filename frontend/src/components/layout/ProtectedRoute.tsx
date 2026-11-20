import { Navigate, useLocation } from 'react-router-dom';
import type { ReactNode } from 'react';
import { aUnRole, useAuth } from '../../context/AuthContext';
import { Spinner } from '../ui/Spinner';
import type { Role } from '../../types';

interface ProtectedRouteProps {
  children: ReactNode;
  /** Rôles autorisés. Absent = tout utilisateur connecté. */
  roles?: Role[];
}

/**
 * Protège une route : redirige vers /connexion si non authentifié et vers
 * /non-autorise si le rôle ne correspond pas.
 */
export function ProtectedRoute({ children, roles }: ProtectedRouteProps) {
  const { utilisateur, chargement } = useAuth();
  const location = useLocation();

  if (chargement) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  if (!utilisateur) {
    return <Navigate to="/connexion" state={{ depuis: location.pathname }} replace />;
  }

  if (!aUnRole(utilisateur, roles)) {
    return <Navigate to="/non-autorise" replace />;
  }

  return <>{children}</>;
}
