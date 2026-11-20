/**
 * Client HTTP unique de l'application.
 *
 * - Toutes les requêtes passent par `request<T>()`.
 * - Le jeton JWT est lu/écrit dans le localStorage et transmis via l'en-tête
 *   `Authorization: Bearer <token>`.
 * - Les erreurs du backend (`{ detail }` ou `{ detail, erreurs }`) sont
 *   converties en `ApiError` avec `detail` affichable.
 * - En cas de 401, le jeton est effacé et un gestionnaire d'événement est
 *   déclenché (déconnexion + redirection gérées par le contexte d'auth).
 */
import type {
  AdminDashboard,
  AnalystDashboard,
  ClientDashboard,
  ClientProfile,
  ClientSubscription,
  Customer,
  CustomerText,
  CustomerTextPayload,
  CostComparisonResponse,
  Dataset,
  DatasetTemplate,
  DatasetValidationReport,
  EvaluationResponse,
  ExplanationSet,
  GlobalImportance,
  ImportResult,
  JobAccepted,
  JobStatus,
  LoginResponse,
  MessageResponse,
  MetaResponse,
  ModelListResponse,
  ModelRecord,
  OrderBy,
  Page,
  PredictPayload,
  Prediction,
  PredictionDetail,
  PredictionRunResult,
  RiskCustomerRow,
  Role,
  TrainFusionPayload,
  TrainPayload,
  User,
  UserCreatePayload,
  UserUpdatePayload,
} from '../types';

// L'URL de base est unique et centralisée ici. Valeur par défaut si absente.
const RAW_BASE_URL = import.meta.env.VITE_API_BASE_URL as string | undefined;
export const API_BASE_URL = (RAW_BASE_URL ?? 'http://localhost:8000/api').replace(/\/+$/, '');

const TOKEN_STORAGE_KEY = 'churn.access_token';

// --------------------------------------------------------------------
// Gestion du jeton
// --------------------------------------------------------------------
export function getToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

// Gestionnaire appelé lors d'une réponse 401 (déconnexion + redirection).
let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

// --------------------------------------------------------------------
// Erreurs
// --------------------------------------------------------------------
export interface FieldError {
  champ: string;
  message: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly erreurs: FieldError[];

  constructor(status: number, message: string, erreurs: FieldError[] = []) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.erreurs = erreurs;
  }
}

/** Extrait un message affichable à l'utilisateur depuis une erreur quelconque. */
export function messageErreur(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) {
      return error.message || "Vous n'avez pas les droits nécessaires pour cette action.";
    }
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return 'Une erreur inattendue est survenue.';
}

// --------------------------------------------------------------------
// Construction des requêtes
// --------------------------------------------------------------------
type QueryValue = string | number | boolean | null | undefined;

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  formData?: FormData;
  query?: Record<string, QueryValue>;
  /** Défaut : true. Mettre false pour les routes publiques (login, meta). */
  auth?: boolean;
}

function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const base = API_BASE_URL.startsWith('http')
    ? API_BASE_URL
    : `${window.location.origin}${API_BASE_URL}`;
  const url = new URL(`${base}${path}`);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value === undefined || value === null || value === '') continue;
      url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, formData, query, auth = true } = options;

  const headers: Record<string, string> = {};
  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let payload: BodyInit | undefined;
  if (formData) {
    // Ne pas définir Content-Type : le navigateur ajoute la frontière multipart.
    payload = formData;
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), { method, headers, body: payload });
  } catch {
    throw new ApiError(
      0,
      "Impossible de contacter le serveur. Vérifiez que l'API est démarrée et accessible.",
    );
  }

  if (response.status === 401 && auth) {
    setToken(null);
    onUnauthorized?.();
  }

  if (!response.ok) {
    let detail = `Erreur ${response.status}.`;
    let erreurs: FieldError[] = [];
    try {
      const data = (await response.json()) as { detail?: unknown; erreurs?: FieldError[] };
      if (typeof data.detail === 'string') detail = data.detail;
      if (Array.isArray(data.erreurs)) {
        erreurs = data.erreurs.filter(
          (item): item is FieldError =>
            typeof item === 'object' && item !== null && 'champ' in item && 'message' in item,
        );
      }
    } catch {
      // Corps non JSON : on conserve le message générique.
    }
    throw new ApiError(response.status, detail, erreurs);
  }

  if (response.status === 204) return undefined as T;
  const text = await response.text();
  if (!text) return undefined as T;
  return JSON.parse(text) as T;
}

// --------------------------------------------------------------------
// Points d'accès de l'API
// --------------------------------------------------------------------
export const api = {
  // --- Authentification -------------------------------------------------
  login: (email: string, password: string) =>
    request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: { email, password },
      auth: false,
    }),
  currentUser: () => request<User>('/auth/me'),
  logout: () => request<MessageResponse>('/auth/logout', { method: 'POST' }),

  // --- Utilisateurs (ADMIN) --------------------------------------------
  listUsers: (params: { page?: number; page_size?: number; role?: Role | ''; search?: string }) =>
    request<Page<User>>('/users', { query: params }),
  userStats: () => request<Record<string, number>>('/users/stats'),
  getUser: (id: number) => request<User>(`/users/${id}`),
  createUser: (payload: UserCreatePayload) =>
    request<User>('/users', { method: 'POST', body: payload }),
  updateUser: (id: number, payload: UserUpdatePayload) =>
    request<User>(`/users/${id}`, { method: 'PATCH', body: payload }),
  deleteUser: (id: number) => request<MessageResponse>(`/users/${id}`, { method: 'DELETE' }),

  // --- Clients (ANALYST / ADMIN) ---------------------------------------
  listCustomers: (params: {
    page?: number;
    page_size?: number;
    search?: string;
    with_texts_only?: boolean;
  }) => request<Page<Customer>>('/customers', { query: params }),
  getCustomer: (id: string) => request<Customer>(`/customers/${encodeURIComponent(id)}`),
  listCustomerTexts: (id: string) =>
    request<CustomerText[]>(`/customers/${encodeURIComponent(id)}/texts`),
  addCustomerText: (id: string, payload: CustomerTextPayload) =>
    request<CustomerText>(`/customers/${encodeURIComponent(id)}/texts`, {
      method: 'POST',
      body: payload,
    }),

  // --- Espace client (CLIENT) ------------------------------------------
  clientDashboard: () => request<ClientDashboard>('/client/dashboard'),
  clientProfile: () => request<ClientProfile>('/client/profile'),
  updateClientProfile: (payload: Partial<ClientProfile>) =>
    request<ClientProfile>('/client/profile', { method: 'PUT', body: payload }),
  clientTexts: () => request<CustomerText[]>('/client/texts'),
  createClientText: (payload: CustomerTextPayload) =>
    request<CustomerText>('/client/texts', { method: 'POST', body: payload }),

  // --- Jeux de données (ANALYST / ADMIN) -------------------------------
  listDatasets: (params: {
    page?: number;
    page_size?: number;
    dataset_type?: string;
    status?: string;
  }) => request<Page<Dataset>>('/datasets', { query: params }),
  datasetTemplates: () => request<DatasetTemplate[]>('/datasets/templates'),
  getDataset: (id: number) => request<Dataset>(`/datasets/${id}`),
  previewDataset: (id: number, limit = 20) =>
    request<Array<Record<string, unknown>>>(`/datasets/${id}/preview`, { query: { limit } }),
  importDataset: (formData: FormData) =>
    request<ImportResult>('/datasets/import', { method: 'POST', formData }),
  validateDataset: (id: number) =>
    request<DatasetValidationReport>(`/datasets/${id}/validate`, { method: 'POST' }),
  preprocess: () => request<JobAccepted>('/datasets/preprocess', { method: 'POST' }),
  preprocessStatus: (jobId: string) =>
    request<JobStatus>(`/datasets/preprocess/${encodeURIComponent(jobId)}`),

  // --- Modèles (ANALYST / ADMIN) ---------------------------------------
  listModels: (params: { page?: number; page_size?: number; model_type?: string }) =>
    request<ModelListResponse>('/models', { query: params }),
  listJobs: (limit = 50) => request<JobStatus[]>('/models/jobs', { query: { limit } }),
  getJob: (jobId: string) => request<JobStatus>(`/models/jobs/${encodeURIComponent(jobId)}`),
  trainMl: (payload: TrainPayload) =>
    request<JobAccepted>('/models/ml/train', { method: 'POST', body: payload }),
  trainDl: (payload: TrainPayload) =>
    request<JobAccepted>('/models/dl/train', { method: 'POST', body: payload }),
  trainFusion: (payload: TrainFusionPayload) =>
    request<JobAccepted>('/models/fusion/train', { method: 'POST', body: payload }),
  getModel: (id: number) => request<ModelRecord>(`/models/${id}`),
  activateModel: (id: number) => request<ModelRecord>(`/models/${id}/activate`, { method: 'POST' }),
  deleteModel: (id: number) => request<MessageResponse>(`/models/${id}`, { method: 'DELETE' }),

  // --- Prédictions (ANALYST / ADMIN) -----------------------------------
  predictMl: (payload: PredictPayload) =>
    request<PredictionRunResult>('/predictions/ml', { method: 'POST', body: payload }),
  predictDl: (payload: PredictPayload) =>
    request<PredictionRunResult>('/predictions/dl', { method: 'POST', body: payload }),
  predictFusion: (payload: PredictPayload) =>
    request<PredictionRunResult>('/predictions/fusion', { method: 'POST', body: payload }),
  listPredictions: (params: {
    page?: number;
    page_size?: number;
    risk_level?: string;
    search?: string;
    order_by?: OrderBy;
  }) => request<Page<Prediction>>('/predictions', { query: params }),
  listRiskCustomers: (params: {
    page?: number;
    page_size?: number;
    risk_level?: string;
    search?: string;
    order_by?: OrderBy;
  }) => request<Page<RiskCustomerRow>>('/predictions/risk-customers', { query: params }),
  getPrediction: (id: number) => request<PredictionDetail>(`/predictions/${id}`),
  deletePredictions: () => request<MessageResponse>('/predictions', { method: 'DELETE' }),

  // --- Explicabilité (ANALYST / ADMIN) ---------------------------------
  globalImportance: (maxRows = 200) =>
    request<GlobalImportance>('/explanations/global-importance', { query: { max_rows: maxRows } }),
  getExplanations: (predictionId: number) =>
    request<ExplanationSet>(`/explanations/predictions/${predictionId}`),
  generateExplanations: (predictionId: number, topK = 15) =>
    request<ExplanationSet>(`/explanations/predictions/${predictionId}`, {
      method: 'POST',
      query: { top_k: topK },
    }),

  // --- Évaluation (ANALYST / ADMIN) ------------------------------------
  evaluationComparison: (params: {
    ml_model_id?: number;
    dl_model_id?: number;
    fusion_model_id?: number;
  }) => request<EvaluationResponse>('/evaluation/comparison', { query: params }),
  evaluationCosts: () => request<CostComparisonResponse>('/evaluation/costs'),

  // --- Tableaux de bord -------------------------------------------------
  analystDashboard: () => request<AnalystDashboard>('/dashboards/analyst'),
  adminDashboard: () => request<AdminDashboard>('/dashboards/admin'),

  // --- Métadonnées ------------------------------------------------------
  meta: () => request<MetaResponse>('/meta', { auth: false }),
};

export type { ClientSubscription };
