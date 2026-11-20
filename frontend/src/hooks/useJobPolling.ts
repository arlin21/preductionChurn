import { useCallback, useEffect, useRef, useState } from 'react';
import { messageErreur } from '../lib/api';
import type { JobStatus } from '../types';

/**
 * Suivi par interrogation périodique (« polling ») d'une tâche longue.
 *
 * - Interroge la fonction `fetchStatus` toutes les `intervalMs` millisecondes.
 * - S'arrête automatiquement lorsque le statut vaut `SUCCEEDED` ou `FAILED`.
 * - Expose la progression (`progress`, `message`, `status`) et une éventuelle erreur.
 */
export function useJobPolling(
  fetchStatus: (jobId: string) => Promise<JobStatus>,
  intervalMs = 1500,
): {
  job: JobStatus | null;
  enCours: boolean;
  erreur: string | null;
  demarrer: (jobId: string) => void;
  reinitialiser: () => void;
} {
  const [job, setJob] = useState<JobStatus | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [enCours, setEnCours] = useState(false);
  const [erreur, setErreur] = useState<string | null>(null);

  const fetchRef = useRef(fetchStatus);
  fetchRef.current = fetchStatus;

  const demarrer = useCallback((id: string) => {
    setErreur(null);
    setJob(null);
    setEnCours(true);
    setJobId(id);
  }, []);

  const reinitialiser = useCallback(() => {
    setJob(null);
    setJobId(null);
    setEnCours(false);
    setErreur(null);
  }, []);

  useEffect(() => {
    if (!jobId) return;
    let actif = true;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const interroger = async () => {
      try {
        const resultat = await fetchRef.current(jobId);
        if (!actif) return;
        setJob(resultat);
        if (resultat.status === 'SUCCEEDED' || resultat.status === 'FAILED') {
          setEnCours(false);
          return;
        }
      } catch (error: unknown) {
        if (!actif) return;
        setErreur(messageErreur(error));
        setEnCours(false);
        return;
      }
      timer = setTimeout(interroger, intervalMs);
    };

    void interroger();
    return () => {
      actif = false;
      if (timer) clearTimeout(timer);
    };
  }, [jobId, intervalMs]);

  return { job, enCours, erreur, demarrer, reinitialiser };
}
