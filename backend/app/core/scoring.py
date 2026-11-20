"""Utilitaires de scoring : niveaux de risque et seuils."""

from __future__ import annotations

from app.core.config import settings
from app.core.constants import RiskLevel


def risk_level_from_probability(probability: float | None) -> RiskLevel | None:
    """Convertit une probabilité de désabonnement en niveau de risque.

    Les seuils sont configurables via ``RISK_THRESHOLD_MEDIUM`` et
    ``RISK_THRESHOLD_HIGH``.
    """
    if probability is None:
        return None
    if probability >= settings.RISK_THRESHOLD_HIGH:
        return RiskLevel.HIGH
    if probability >= settings.RISK_THRESHOLD_MEDIUM:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def predicted_class_from_probability(probability: float | None) -> bool | None:
    """Classe binaire prédite (désabonnement ou non) au seuil 0,5."""
    if probability is None:
        return None
    return probability >= 0.5


def risk_thresholds_documentation() -> dict[str, float]:
    """Documente les seuils appliqués (exposé par l'API)."""
    return {
        "medium": settings.RISK_THRESHOLD_MEDIUM,
        "high": settings.RISK_THRESHOLD_HIGH,
    }
