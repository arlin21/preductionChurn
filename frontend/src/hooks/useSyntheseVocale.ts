import { useCallback, useEffect, useState } from 'react';

export interface SyntheseVocale {
  /** Le navigateur prend-il en charge la synthèse vocale ? */
  supporte: boolean;
  /** Nom de la voix sélectionnée. */
  voix: string;
  setVoix: (nom: string) => void;
  /** Voix françaises proposées par le navigateur. */
  voixDisponibles: SpeechSynthesisVoice[];
  /** Une lecture est-elle en cours ? */
  enLecture: boolean;
  /** Lit un texte à voix haute. */
  parler: (texte: string) => void;
  /** Interrompt la lecture en cours. */
  arreter: () => void;
}

/**
 * Lecture vocale d'un texte (API Web Speech « speechSynthesis »).
 * Les voix sont filtrées sur le français et l'utilisateur peut la choisir.
 */
export function useSyntheseVocale(): SyntheseVocale {
  const supporte =
    typeof window !== 'undefined' && 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;

  const [voixDisponibles, setVoixDisponibles] = useState<SpeechSynthesisVoice[]>([]);
  const [voix, setVoix] = useState('');
  const [enLecture, setEnLecture] = useState(false);

  useEffect(() => {
    if (!supporte) return;

    const chargerVoix = () => {
      const toutes = window.speechSynthesis.getVoices();
      const francaises = toutes.filter((item) => item.lang?.toLowerCase().startsWith('fr'));
      const liste = francaises.length > 0 ? francaises : toutes;
      setVoixDisponibles(liste);
      setVoix((precedent) => precedent || liste[0]?.name || '');
    };

    chargerVoix();
    window.speechSynthesis.addEventListener('voiceschanged', chargerVoix);
    return () => {
      window.speechSynthesis.removeEventListener('voiceschanged', chargerVoix);
      window.speechSynthesis.cancel();
    };
  }, [supporte]);

  const arreter = useCallback(() => {
    if (!supporte) return;
    window.speechSynthesis.cancel();
    setEnLecture(false);
  }, [supporte]);

  const parler = useCallback(
    (texte: string) => {
      if (!supporte || !texte.trim()) return;
      window.speechSynthesis.cancel();
      const enonce = new SpeechSynthesisUtterance(texte);
      enonce.lang = 'fr-FR';
      const selectionnee = window.speechSynthesis.getVoices().find((item) => item.name === voix);
      if (selectionnee) enonce.voice = selectionnee;
      enonce.onend = () => setEnLecture(false);
      enonce.onerror = () => setEnLecture(false);
      setEnLecture(true);
      window.speechSynthesis.speak(enonce);
    },
    [supporte, voix],
  );

  return { supporte, voix, setVoix, voixDisponibles, enLecture, parler, arreter };
}
