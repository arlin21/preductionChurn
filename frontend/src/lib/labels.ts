/**
 * Traduction des codes du backend en libellés français affichables.
 * Les valeurs inconnues sont renvoyées telles quelles (jamais inventées).
 */
import type {
  Approach,
  DatasetType,
  ModelType,
  RiskLevel,
  Role,
  TextType,
} from '../types';

export const ROLE_LABELS: Record<Role, string> = {
  ADMIN: 'Administrateur',
  ANALYST: 'Analyste',
  CLIENT: 'Client',
};

export const RISK_LABELS: Record<RiskLevel, string> = {
  LOW: 'Risque faible',
  MEDIUM: 'Risque moyen',
  HIGH: 'Risque élevé',
};

export const TEXT_TYPE_LABELS: Record<TextType, string> = {
  REVIEW: 'Avis',
  COMPLAINT: 'Réclamation',
  SUPPORT_TICKET: 'Ticket de support',
};

export const DATASET_TYPE_LABELS: Record<DatasetType, string> = {
  TABULAR: 'Données structurées',
  TEXT: 'Données textuelles',
};

export const DATASET_STATUS_LABELS: Record<string, string> = {
  IMPORTED: 'Importé',
  VALIDATED: 'Validé',
  PREPROCESSED: 'Prétraité',
  REJECTED: 'Rejeté',
};

export const MODEL_TYPE_LABELS: Record<ModelType, string> = {
  ML: 'Machine Learning',
  DL: 'Deep Learning',
  FUSION: 'Fusion ML + DL',
};

export const APPROACH_LABELS: Record<Approach, string> = {
  ML: 'Machine Learning',
  DL: 'Deep Learning',
  FUSION: 'Fusion ML + DL',
};

export const MODEL_STATUS_LABELS: Record<string, string> = {
  TRAINING: 'Entraînement en cours',
  TRAINED: 'Entraîné',
  ACTIVE: 'Actif',
  FAILED: 'Échec',
  ARCHIVED: 'Archivé',
};

export const JOB_STATUS_LABELS: Record<string, string> = {
  PENDING: 'En attente',
  RUNNING: 'En cours',
  SUCCEEDED: 'Terminé',
  FAILED: 'Échec',
};

export const JOB_TYPE_LABELS: Record<string, string> = {
  ML_TRAINING: 'Entraînement ML',
  DL_TRAINING: 'Entraînement Deep Learning',
  FUSION_TRAINING: 'Entraînement de la fusion',
  DATA_PREPROCESSING: 'Préparation des données',
};

export const ML_ALGORITHM_LABELS: Record<string, string> = {
  logistic_regression: 'Régression logistique',
  random_forest: 'Forêt aléatoire (Random Forest)',
  xgboost: 'XGBoost',
  auto: 'Automatique',
  bilstm: 'BiLSTM',
  transformer: 'Transformer',
  weighted: 'Moyenne pondérée',
  stacking: 'Empilement (stacking)',
};

export const DIRECTION_LABELS: Record<string, string> = {
  hausse: 'augmente le risque',
  baisse: 'diminue le risque',
};

export const ORDER_BY_LABELS: Record<string, string> = {
  fusion_desc: 'Score de fusion décroissant',
  fusion_asc: 'Score de fusion croissant',
  ml_desc: 'Score ML décroissant',
  dl_desc: 'Score DL décroissant',
  recent: 'Plus récentes',
};

/** Recherche un libellé dans une table, sinon renvoie la valeur brute. */
export function label(map: Record<string, string>, value: string | null | undefined): string {
  if (value === null || value === undefined || value === '') return 'Non disponible';
  return map[value] ?? value;
}

/** Variante de couleur associée à un niveau de risque (vert / ambre / rouge). */
export type VarianteRisque = 'success' | 'warning' | 'danger' | 'neutral';

export function varianteRisque(niveau: RiskLevel | null | undefined): VarianteRisque {
  if (niveau === 'LOW') return 'success';
  if (niveau === 'MEDIUM') return 'warning';
  if (niveau === 'HIGH') return 'danger';
  return 'neutral';
}
