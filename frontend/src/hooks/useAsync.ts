import { useCallback, useEffect, useRef, useState } from 'react';
import { messageErreur } from '../lib/api';

/**
 * Hook de chargement de données asynchrone.
 * Gère les états `chargement`, `erreur` et `donnees` pour les listes et les
 * détails, avec une fonction `recharger` pour relancer la requête.
 */
export function useAsync<T>(
  fn: () => Promise<T>,
  deps: unknown[],
): {
  donnees: T | null;
  chargement: boolean;
  erreur: string | null;
  recharger: () => void;
} {
  const [donnees, setDonnees] = useState<T | null>(null);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState<string | null>(null);
  const [compteur, setCompteur] = useState(0);

  // fn est recréée à chaque rendu : on la conserve dans une ref pour éviter
  // de relancer la requête à chaque rendu.
  const fnRef = useRef(fn);
  fnRef.current = fn;

  useEffect(() => {
    let actif = true;
    setChargement(true);
    setErreur(null);
    fnRef
      .current()
      .then((resultat) => {
        if (actif) setDonnees(resultat);
      })
      .catch((error: unknown) => {
        if (actif) setErreur(messageErreur(error));
      })
      .finally(() => {
        if (actif) setChargement(false);
      });
    return () => {
      actif = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, compteur]);

  const recharger = useCallback(() => setCompteur((value) => value + 1), []);

  return { donnees, chargement, erreur, recharger };
}
