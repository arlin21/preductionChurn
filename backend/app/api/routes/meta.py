"""Routes de métadonnées et de diagnostic."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter

from app.core.config import settings
from app.core.constants import (
    FUSION_STRATEGIES,
    ML_ALGORITHM_LABELS,
    RISK_LEVEL_LABELS,
    ROLE_LABELS,
    DatasetType,
    ExplanationType,
    ModelType,
    RiskLevel,
    Role,
    TextType,
)
from app.core.scoring import risk_thresholds_documentation

router = APIRouter(tags=["Métadonnées"])


@router.get("/health", summary="État du service")
def health() -> dict[str, Any]:
    """Vérifie que l'API répond."""
    return {
        "status": "ok",
        "application": settings.APP_NAME,
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
    }


@router.get("/meta", summary="Référentiels de l'application")
def meta() -> dict[str, Any]:
    """Expose les référentiels (rôles, seuils, algorithmes…) utilisés par le frontend."""
    return {
        "application": settings.APP_NAME,
        "risk_thresholds": risk_thresholds_documentation(),
        "risk_levels": [
            {"value": level.value, "label": RISK_LEVEL_LABELS[level]} for level in RiskLevel
        ],
        "roles": [{"value": role.value, "label": ROLE_LABELS[role]} for role in Role],
        "ml_algorithms": [
            {"value": value, "label": ML_ALGORITHM_LABELS[value]} for value in ML_ALGORITHM_LABELS
        ],
        "fusion_strategies": FUSION_STRATEGIES,
        "dataset_types": [value.value for value in DatasetType],
        "text_types": [value.value for value in TextType],
        "model_types": [value.value for value in ModelType],
        "explanation_types": [value.value for value in ExplanationType],
    }
