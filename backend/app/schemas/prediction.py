"""Schémas des prédictions."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    """Demande de prédiction pour un ou plusieurs clients."""

    customer_ids: List[str] | None = Field(
        default=None,
        description="Identifiants clients à scorer. Si absent : tous les clients disponibles.",
    )
    persist: bool = Field(default=True, description="Enregistrer les prédictions en base.")
    ml_model_id: int | None = None
    dl_model_id: int | None = None
    fusion_model_id: int | None = None


class PredictBinaryRequest(BaseModel):
    """Prédiction avec une seule modalité (ML ou DL)."""

    customer_ids: List[str] | None = None
    persist: bool = True
    model_id: int | None = None


class PredictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: str
    ml_probability: float | None = None
    dl_probability: float | None = None
    fusion_probability: float | None = None
    predicted_class: bool | None = None
    risk_level: str | None = None
    model_version: str | None = None
    context: Dict[str, Any] | None = None
    created_at: datetime


class PredictionDetail(PredictionRead):
    customer: Dict[str, Any] | None = None
    explanation_count: int = 0
    available_modalities: List[str] = Field(default_factory=list)


class RiskCustomerRead(BaseModel):
    """Ligne du tableau « clients à risque »."""

    prediction_id: int
    customer_id: str
    full_name: str | None = None
    ml_probability: float | None = None
    dl_probability: float | None = None
    fusion_probability: float | None = None
    predicted_class: bool | None = None
    risk_level: str | None = None
    model_version: str | None = None
    created_at: datetime
