"""Constantes métier partagées par l'ensemble de l'application."""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    """Rôles utilisateurs de l'application."""

    ADMIN = "ADMIN"
    ANALYST = "ANALYST"
    CLIENT = "CLIENT"


class RiskLevel(str, Enum):
    """Niveaux de risque de désabonnement."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class TextType(str, Enum):
    """Types de contenus textuels clients."""

    REVIEW = "REVIEW"
    COMPLAINT = "COMPLAINT"
    SUPPORT_TICKET = "SUPPORT_TICKET"


class DatasetType(str, Enum):
    """Nature d'un jeu de données importé."""

    TABULAR = "TABULAR"
    TEXT = "TEXT"


class DatasetStatus(str, Enum):
    """Cycle de vie d'un jeu de données."""

    IMPORTED = "IMPORTED"
    VALIDATED = "VALIDATED"
    PREPROCESSED = "PREPROCESSED"
    REJECTED = "REJECTED"


class ModelType(str, Enum):
    """Types de modèles gérés par le registre."""

    ML = "ML"
    DL = "DL"
    FUSION = "FUSION"


class ModelStatus(str, Enum):
    """Statut d'un modèle dans le registre."""

    TRAINING = "TRAINING"
    TRAINED = "TRAINED"
    ACTIVE = "ACTIVE"
    FAILED = "FAILED"
    ARCHIVED = "ARCHIVED"


class JobStatus(str, Enum):
    """Statut d'une tâche longue (entraînement, prétraitement…)."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class ExplanationType(str, Enum):
    """Origine d'une explication de prédiction."""

    ML = "ML"
    DL = "DL"
    FUSION = "FUSION"


# Libellés français affichables (utilisés notamment par l'API)
RISK_LEVEL_LABELS = {
    RiskLevel.LOW: "Risque faible",
    RiskLevel.MEDIUM: "Risque moyen",
    RiskLevel.HIGH: "Risque élevé",
}

ROLE_LABELS = {
    Role.ADMIN: "Administrateur",
    Role.ANALYST: "Analyste",
    Role.CLIENT: "Client",
}

# Colonnes obligatoires des CSV importés
TABULAR_REQUIRED_COLUMNS = [
    "customer_id",
    "age",
    "gender",
    "tenure",
    "monthly_charges",
    "total_charges",
    "contract_type",
    "payment_method",
    "internet_service",
    "number_of_complaints",
]

TEXT_REQUIRED_COLUMNS = ["customer_id", "text_content", "text_type"]

# Colonnes numériques / catégorielles du modèle ML
TABULAR_NUMERIC_FEATURES = [
    "age",
    "tenure",
    "monthly_charges",
    "total_charges",
    "number_of_complaints",
]

TABULAR_CATEGORICAL_FEATURES = [
    "gender",
    "contract_type",
    "payment_method",
    "internet_service",
]

TABULAR_TARGET = "churn_label"

# Modèles ML disponibles
ML_ALGORITHMS = ["logistic_regression", "random_forest", "xgboost"]

ML_ALGORITHM_LABELS = {
    "logistic_regression": "Régression logistique",
    "random_forest": "Forêt aléatoire (Random Forest)",
    "xgboost": "XGBoost",
}

# Stratégies de fusion disponibles
FUSION_STRATEGIES = ["weighted", "stacking"]
