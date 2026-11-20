/**
 * Formatage des valeurs pour l'affichage (locale fr-FR).
 *
 * Règle absolue : une valeur `null`/`undefined` est affichée « Non disponible »,
 * jamais 0 ni une chaîne vide (aucune donnée inventée).
 */
export const NON_DISPONIBLE = 'Non disponible';

/** Pourcentage : 0.123 -> « 12,3 % ». */
export function formatPourcentage(
  value: number | null | undefined,
  digits = 1,
  options: { fromRatio?: boolean } = { fromRatio: true },
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NON_DISPONIBLE;
  const ratio = options.fromRatio === false ? value / 100 : value;
  return new Intl.NumberFormat('fr-FR', {
    style: 'percent',
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(ratio);
}

/** Nombre décimal : 1234.5 -> « 1 234,5 ». */
export function formatNombre(
  value: number | null | undefined,
  digits = 2,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NON_DISPONIBLE;
  return new Intl.NumberFormat('fr-FR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

/** Entier : 1234 -> « 1 234 ». */
export function formatEntier(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NON_DISPONIBLE;
  return new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(value);
}

/** Date : « 20/11/2026 ». */
export function formatDate(value: string | null | undefined): string {
  if (!value) return NON_DISPONIBLE;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return NON_DISPONIBLE;
  return new Intl.DateTimeFormat('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(date);
}

/** Date et heure : « 20/11/2026 14:35 ». */
export function formatDateHeure(value: string | null | undefined): string {
  if (!value) return NON_DISPONIBLE;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return NON_DISPONIBLE;
  return new Intl.DateTimeFormat('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

/** Durée exprimée en secondes -> « 12,4 s » ou « 2 min 5 s ». */
export function formatDuree(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || Number.isNaN(seconds)) return NON_DISPONIBLE;
  if (seconds < 60) return `${formatNombre(seconds, 2)} s`;
  const minutes = Math.floor(seconds / 60);
  const rest = Math.round(seconds - minutes * 60);
  return `${minutes} min ${rest} s`;
}

/** Taille en octets -> « 1,2 Mo ». */
export function formatOctets(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || Number.isNaN(bytes)) return NON_DISPONIBLE;
  const units = ['o', 'Ko', 'Mo', 'Go', 'To'];
  let value = bytes;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${formatNombre(value, index === 0 ? 0 : 1)} ${units[index]}`;
}

/** Mémoire exprimée en Mo (unité renvoyée par le backend) -> « 512 Mo ». */
export function formatMemoire(megabytes: number | null | undefined): string {
  if (megabytes === null || megabytes === undefined || Number.isNaN(megabytes)) {
    return NON_DISPONIBLE;
  }
  return `${formatNombre(megabytes, 1)} Mo`;
}

/** Booléen -> « Oui » / « Non » / « Non disponible ». */
export function formatBooleen(value: boolean | null | undefined): string {
  if (value === null || value === undefined) return NON_DISPONIBLE;
  return value ? 'Oui' : 'Non';
}

/** Texte libre : renvoie « Non disponible » si vide. */
export function formatTexte(value: string | null | undefined): string {
  if (value === null || value === undefined || value.trim() === '') return NON_DISPONIBLE;
  return value;
}
