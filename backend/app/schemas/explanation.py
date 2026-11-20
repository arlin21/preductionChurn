"""Schémas d'explicabilité."""

from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class FeatureContribution(BaseModel):
    feature: str
    value: str | None = None
    contribution: float
    direction: str = Field(description="hausse | baisse")


class ExplanationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    prediction_id: int
    explanation_type: str
    feature_name: str
    feature_value: str | None = None
    feature_contribution: float | None = None
    explanation_details: Dict[str, Any] | None = None


class TextAttribution(BaseModel):
    token: str
    weight: float
    direction: str


class ExplanationSet(BaseModel):
    """Ensemble des explications d'une prédiction (ML, DL et fusion)."""

    prediction_id: int
    customer_id: str
    ml_explanations: List[ExplanationRead] = Field(default_factory=list)
    dl_explanations: List[ExplanationRead] = Field(default_factory=list)
    fusion_explanations: List[ExplanationRead] = Field(default_factory=list)
    ml_base_value: float | None = None
    fusion_summary: Dict[str, Any] | None = None
    notes: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Ces explications décrivent la contribution des variables au score du modèle. "
        "Elles ne constituent pas une preuve de causalité."
    )
