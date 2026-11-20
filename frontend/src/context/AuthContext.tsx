import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { api, getToken, setToken, setUnauthorizedHandler } from '../lib/api';
import type { Role, User } from '../types';

interface AuthContextValue {
  utilisateur: User | null;
  jeton: string | null;
  chargement: boolean;
  connexion: (email: string, password: string) => Promise<User>;
  deconnexion: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [jeton, setJeton] = useState<string | null>(() => getToken());
  const [utilisateur, setUtilisateur] = useState<User | null>(null);
  const [chargement, setChargement] = useState(true);

  const deconnexion = useCallback(() => {
    setToken(null);
    setJeton(null);
    setUtilisateur(null);
  }, []);

  // Au démarrage : si un jeton existe, on recharge le profil via GET /auth/me.
  useEffect(() => {
    let actif = true;
    const jetonCourant = getToken();
    if (!jetonCourant) {
      setChargement(false);
      return;
    }
    setJeton(jetonCourant);
    api
      .currentUser()
      .then((profil) => {
        if (actif) setUtilisateur(profil);
      })
      .catch(() => {
        if (actif) deconnexion();
      })
      .finally(() => {
        if (actif) setChargement(false);
      });
    return () => {
      actif = false;
    };
  }, [deconnexion]);

  // Toute réponse 401 déclenche la déconnexion (le routeur redirige alors vers /connexion).
  useEffect(() => {
    setUnauthorizedHandler(deconnexion);
    return () => setUnauthorizedHandler(null);
  }, [deconnexion]);

  const connexion = useCallback(async (email: string, password: string) => {
    const reponse = await api.login(email, password);
    setToken(reponse.access_token);
    setJeton(reponse.access_token);
    const profil = await api.currentUser();
    setUtilisateur(profil);
    return profil;
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ utilisateur, jeton, chargement, connexion, deconnexion }),
    [utilisateur, jeton, chargement, connexion, deconnexion],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const contexte = useContext(AuthContext);
  if (!contexte) {
    throw new Error("useAuth doit être utilisé à l'intérieur d'un AuthProvider.");
  }
  return contexte;
}

/** Indique si l'utilisateur courant dispose de l'un des rôles fournis. */
export function aUnRole(utilisateur: User | null, roles?: Role[]): boolean {
  if (!roles || roles.length === 0) return utilisateur !== null;
  if (!utilisateur) return false;
  return roles.includes(utilisateur.role);
}
