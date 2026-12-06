/**
 * Types partagés — miroir exact des schémas Pydantic du backend.
 * (voir backend/app/schemas/*.py)
 */

// --------------------------------------------------------------------
// Énumérations métier (backend/app/core/constants.py)
// --------------------------------------------------------------------
export type Role = 'ADMIN' | 'ANALYST' | 'CLIENT';
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH';
export type TextType = 'REVIEW' | 'COMPLAINT' | 'SUPPORT_TICKET';
export type DatasetType = 'TABULAR' | 'TEXT';
export type ModelType = 'ML' | 'DL' | 'FUSION';
export type Approach = 'ML' | 'DL' | 'FUSION';
export type JobStatusValue = 'PENDING' | 'RUNNING' | 'SUCCEEDED' | 'FAILED';
export type OrderBy = 'fusion_desc' | 'fusion_asc' | 'ml_desc' | 'dl_desc' | 'recent';

// --------------------------------------------------------------------
// Génériques
// --------------------------------------------------------------------
export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface Page<T> {
  items: T[];
  meta: PageMeta;
}

export interface MessageResponse {
  detail: string;
}

// --------------------------------------------------------------------
// Authentification et utilisateurs
// --------------------------------------------------------------------
export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user_id: number;
  full_name: string;
  email: string;
  role: Role;
}

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserCreatePayload {
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
  password: string;
}

export interface UserUpdatePayload {
  full_name?: string;
  email?: string;
  role?: Role;
  is_active?: boolean;
  password?: string;
}

// --------------------------------------------------------------------
// Clients et textes
// --------------------------------------------------------------------
export interface Customer {
  id: number;
  customer_id: string;
  user_id: number | null;
  age: number | null;
  gender: string | null;
  tenure: number | null;
  monthly_charges: number | null;
  total_charges: number | null;
  contract_type: string | null;
  payment_method: string | null;
  internet_service: string | null;
  number_of_complaints: number | null;
  churn_label: boolean | null;
  created_at: string;
}

export interface CustomerText {
  id: number;
  customer_id: string;
  text_content: string;
  text_type: TextType;
  created_at: string;
}

export interface CustomerTextPayload {
  text_content: string;
  text_type: TextType;
}

export interface ClientSubscription {
  contrat: string | null;
  moyen_de_paiement: string | null;
  service_internet: string | null;
  anciennete_mois: number | null;
  facture_mensuelle: number | null;
  facture_totale: number | null;
  nombre_de_reclamations: number | null;
}

export interface ClientProfile {
  customer_id: string;
  age: number | null;
  gender: string | null;
  tenure: number | null;
  monthly_charges: number | null;
  total_charges: number | null;
  contract_type: string | null;
  payment_method: string | null;
  internet_service: string | null;
  number_of_complaints: number | null;
}

export interface ClientDashboard {
  full_name: string;
  email: string;
  customer_id: string | null;
  subscription: ClientSubscription | null;
  text_count: number;
  recent_texts: Array<{
    id: number;
    text_content: string;
    text_type: string;
    created_at: string;
  }>;
}

// --------------------------------------------------------------------
// Jeux de données
// --------------------------------------------------------------------
export interface Dataset {
  id: number;
  name: string;
  description: string | null;
  file_path: string;
  dataset_type: DatasetType;
  total_records: number;
  valid_records: number;
  rejected_records: number;
  file_size_bytes: number | null;
  status: string;
  validation_report: Record<string, unknown> | null;
  preprocessing_report: Record<string, unknown> | null;
  imported_by: number | null;
  created_at: string;
}

export interface DatasetTemplate {
  name: string;
  filename: string;
  dataset_type: DatasetType;
  size_bytes: number;
}

export interface ImportResult {
  dataset: Dataset;
  total_rows: number;
  accepted_rows: number;
  rejected_rows: number;
  missing_columns: string[];
  extra_columns: string[];
  preview: Array<Record<string, unknown>>;
  warnings: string[];
  errors: string[];
}

export interface DatasetValidationReport {
  dataset_id: number;
  dataset_type: string;
  is_valid: boolean;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  missing_columns: string[];
  duplicate_customer_ids: number;
  missing_values: Record<string, number>;
  unknown_customer_ids: number;
  matched_customer_ids: number;
  warnings: string[];
  errors: string[];
}

export interface PreprocessReport {
  initial_rows: number;
  valid_rows: number;
  dropped_duplicates: number;
  missing_values_total: number;
  missing_values_by_column: Record<string, number>;
  customers_with_texts: number;
  customers_total: number;
  churn_class_distribution: Record<string, number>;
  text_type_distribution: Record<string, number>;
  imputation_strategy: Record<string, string>;
  encoding_strategy: string | null;
  scaling_strategy: string | null;
  text_cleaning: string | null;
  readiness: string;
  warnings: string[];
}

// --------------------------------------------------------------------
// Modèles et tâches longues
// --------------------------------------------------------------------
export interface ModelRecord {
  id: number;
  name: string;
  model_type: ModelType;
  algorithm: string;
  version: string;
  metrics: Record<string, unknown> | null;
  hyperparameters: Record<string, unknown> | null;
  feature_columns: Record<string, unknown> | null;
  training_time: number | null;
  inference_time: number | null;
  memory_usage: number | null;
  model_size_bytes: number | null;
  model_path: string | null;
  status: string;
  trained_by: number | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ModelListResponse {
  items: ModelRecord[];
  meta: { total?: number } | null;
}

export interface JobAccepted {
  job_id: string;
  status: string;
  message: string;
}

export interface JobStatus {
  job_id: string;
  job_type: string;
  status: JobStatusValue;
  progress: number;
  message: string | null;
  result: Record<string, unknown> | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface TrainPayload {
  algorithm?: string;
  test_size?: number;
  validation_size?: number;
  random_state?: number;
  hyperparameters?: Record<string, unknown>;
  train_all_algorithms?: boolean;
}

export interface TrainFusionPayload {
  strategy?: string;
  ml_model_id?: number | null;
  dl_model_id?: number | null;
  alpha?: number | null;
  beta?: number | null;
  test_size?: number;
  random_state?: number;
}

// --------------------------------------------------------------------
// Prédictions
// --------------------------------------------------------------------
export interface Prediction {
  id: number;
  customer_id: string;
  ml_probability: number | null;
  dl_probability: number | null;
  fusion_probability: number | null;
  predicted_class: boolean | null;
  risk_level: RiskLevel | null;
  model_version: string | null;
  context: Record<string, unknown> | null;
  created_at: string;
  /** Variables structurées du client (jointes par l'API des prédictions). */
  customer?: Customer | null;
}

export interface PredictionDetail extends Prediction {
  customer: Customer | null;
  explanation_count: number;
  available_modalities: string[];
}

export interface PredictionRunResult {
  predictions: Prediction[];
  count: number;
  // Prédiction à modalité unique (ML ou DL)
  modality?: string;
  duration_seconds?: number;
  model?: { id: number; algorithm: string; version: string };
  // Prédiction fusionnée
  fallback_count?: number;
  strategy?: string;
  alpha?: number;
  beta?: number;
  timings?: { ml_seconds: number; dl_seconds: number };
  models?: {
    ml?: { id: number; algorithm: string; version: string };
    dl?: { id: number; algorithm: string; version: string };
    fusion?: { id: number; algorithm: string; version: string };
  };
}

export interface PredictPayload {
  customer_ids?: string[] | null;
  persist?: boolean;
  model_id?: number | null;
  ml_model_id?: number | null;
  dl_model_id?: number | null;
  fusion_model_id?: number | null;
}

export interface RiskCustomerRow {
  prediction_id: number;
  customer_id: string;
  full_name: string | null;
  ml_probability: number | null;
  dl_probability: number | null;
  fusion_probability: number | null;
  predicted_class: boolean | null;
  risk_level: RiskLevel | null;
  model_version: string | null;
  created_at: string;
}

// --------------------------------------------------------------------
// Explicabilité
// --------------------------------------------------------------------
export interface Explanation {
  id: number;
  prediction_id: number;
  explanation_type: string;
  feature_name: string;
  feature_value: string | null;
  feature_contribution: number | null;
  explanation_details: Record<string, unknown> | null;
}

export interface FusionSummary {
  strategy?: string;
  strategy_used?: string | null;
  alpha?: number;
  beta?: number;
  ml_probability?: number | null;
  dl_probability?: number | null;
  fusion_probability?: number | null;
  ml_contribution?: number | null;
  dl_contribution?: number | null;
  [key: string]: unknown;
}

export interface ExplanationSet {
  prediction_id: number;
  customer_id: string;
  ml_explanations: Explanation[];
  dl_explanations: Explanation[];
  fusion_explanations: Explanation[];
  ml_base_value: number | null;
  fusion_summary: FusionSummary | null;
  notes: string[];
  disclaimer: string;
}

export interface GlobalImportance {
  model_id: number;
  algorithm: string;
  version: string;
  method: string;
  features: Array<{ feature: string; importance: number }>;
}

// --------------------------------------------------------------------
// Évaluation
// --------------------------------------------------------------------
export interface ComparisonRow {
  approach: Approach;
  approach_label?: string;
  model_id: number | null;
  algorithm: string | null;
  version: string | null;
  sample_size: number | null;
  accuracy: number | null;
  precision: number | null;
  recall: number | null;
  f1_score: number | null;
  roc_auc: number | null;
  pr_auc: number | null;
  training_time: number | null;
  inference_time: number | null;
  memory_usage: number | null;
  model_size_bytes: number | null;
}

export interface EvaluationResponse {
  comparison: ComparisonRow[];
  recommended_approach: string | null;
  recommendation_reason: string | null;
  same_test_population: boolean;
  common_test_size: number | null;
  limitations: string[];
}

export interface CostRow {
  approach: Approach;
  model_id?: number;
  algorithm?: string | null;
  version?: string | null;
  training_time: number | null;
  inference_time?: number | null;
  inference_time_per_1000: number | null;
  memory_usage: number | null;
  model_size_bytes: number | null;
}

export interface CostComparisonResponse {
  rows: CostRow[];
  summary: Record<
    string,
    {
      count: number;
      label?: string;
      mean_training_time?: number | null;
      mean_inference_time?: number | null;
      mean_memory_usage?: number | null;
      mean_model_size_bytes?: number | null;
    }
  > | null;
}

// --------------------------------------------------------------------
// Tableaux de bord
// --------------------------------------------------------------------
export interface DistributionItem {
  label: string;
  value: number;
}

export interface PredictionOverTimeItem {
  date: string;
  predictions: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
}

export interface ApproachComparisonItem {
  approach: Approach;
  mean_probability: number | null;
  high_risk_count: number;
}

export interface ActiveModelSummary {
  id: number;
  name: string;
  algorithm: string;
  version: string;
  status: string;
  metrics: Record<string, unknown> | null;
  created_at: string;
}

export interface AnalystDashboard {
  total_customers: number;
  customers_with_texts: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  predicted_churn_rate: number;
  total_predictions: number;
  datasets_count: number;
  trained_models: number;
  risk_distribution: DistributionItem[];
  approach_comparison: ApproachComparisonItem[];
  predictions_over_time: PredictionOverTimeItem[];
  recent_predictions: Array<{
    prediction_id: number;
    customer_id: string;
    fusion_probability: number | null;
    risk_level: RiskLevel | null;
    created_at: string;
  }>;
  ml_model: ActiveModelSummary | null;
  dl_model: ActiveModelSummary | null;
  fusion_model: ActiveModelSummary | null;
}

export interface AuditLogEntry {
  id: number;
  user_id: number | null;
  action: string;
  description: string;
  created_at: string;
}

export interface AdminDashboard {
  total_users: number;
  active_users: number;
  users_by_role: DistributionItem[];
  total_datasets: number;
  datasets_by_type: DistributionItem[];
  total_models: number;
  models_by_type: DistributionItem[];
  total_predictions: number;
  recent_audit_logs: AuditLogEntry[];
}

// --------------------------------------------------------------------
// Métadonnées
// --------------------------------------------------------------------
export interface MetaResponse {
  application: string;
  risk_thresholds: { medium: number; high: number };
  risk_levels: Array<{ value: RiskLevel; label: string }>;
  roles: Array<{ value: Role; label: string }>;
  ml_algorithms: Array<{ value: string; label: string }>;
  fusion_strategies: string[];
  dataset_types: string[];
  text_types: string[];
  model_types: string[];
  explanation_types: string[];
}
