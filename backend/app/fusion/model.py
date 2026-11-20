"""Modèle de fusion : combinaison des probabilités ML et DL."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

# Stratégies de repli lorsqu'une modalité est absente pour un client.
FALLBACK_ML_ONLY = "ml_only"
FALLBACK_DL_ONLY = "dl_only"
FALLBACK_UNAVAILABLE = "unavailable"

FALLBACK_DOCUMENTATION = (
    "Lorsqu'une seule modalité est disponible pour un client, aucune probabilité "
    "n'est inventée : la prédiction combinée n'est pas calculée par la formule de "
    "fusion et la stratégie de repli effectivement appliquée est signalée "
    "(« ml_only » ou « dl_only »). Ces cas de repli sont évalués séparément."
)


@dataclass
class FusionOutput:
    """Résultat de fusion pour un client."""

    customer_id: str
    ml_probability: float | None
    dl_probability: float | None
    fusion_probability: float | None
    strategy_used: str
    weight_ml: float | None = None
    weight_dl: float | None = None

    @property
    def has_fallback(self) -> bool:
        return self.strategy_used in (FALLBACK_ML_ONLY, FALLBACK_DL_ONLY)

    def to_dict(self) -> dict[str, Any]:
        return {
            "customer_id": self.customer_id,
            "ml_probability": self.ml_probability,
            "dl_probability": self.dl_probability,
            "fusion_probability": self.fusion_probability,
            "strategy_used": self.strategy_used,
            "weight_ml": self.weight_ml,
            "weight_dl": self.weight_dl,
        }


@dataclass
class FusionModel:
    """Combine deux probabilités (ML et DL) selon une stratégie donnée.

    - ``weighted`` : ``P_fusion = alpha * P_ML + beta * P_DL`` avec ``alpha + beta = 1``.
    - ``stacking`` : méta-modèle de régression logistique entraîné sur les
      prédictions hors échantillon ``[P_ML, P_DL]``.
    """

    strategy: str = "weighted"
    alpha: float = 0.5
    beta: float = 0.5
    meta_model: Any | None = None
    threshold: float = 0.5
    metadata: dict[str, Any] = field(default_factory=dict)

    def fuse(
        self, customer_id: str, ml_probability: float | None, dl_probability: float | None
    ) -> FusionOutput:
        """Combine les probabilités disponibles pour un client."""
        if ml_probability is None and dl_probability is None:
            return FusionOutput(
                customer_id=customer_id,
                ml_probability=None,
                dl_probability=None,
                fusion_probability=None,
                strategy_used=FALLBACK_UNAVAILABLE,
            )
        if ml_probability is None:
            # Repli documenté : aucune probabilité inventée.
            return FusionOutput(
                customer_id=customer_id,
                ml_probability=None,
                dl_probability=dl_probability,
                fusion_probability=float(dl_probability),
                strategy_used=FALLBACK_DL_ONLY,
                weight_ml=0.0,
                weight_dl=1.0,
            )
        if dl_probability is None:
            return FusionOutput(
                customer_id=customer_id,
                ml_probability=ml_probability,
                dl_probability=None,
                fusion_probability=float(ml_probability),
                strategy_used=FALLBACK_ML_ONLY,
                weight_ml=1.0,
                weight_dl=0.0,
            )

        if self.strategy == "stacking" and self.meta_model is not None:
            features = np.array([[float(ml_probability), float(dl_probability)]], dtype=float)
            probability = float(self.meta_model.predict_proba(features)[0, 1])
        else:
            probability = float(
                self.alpha * float(ml_probability) + self.beta * float(dl_probability)
            )
        probability = min(max(probability, 0.0), 1.0)
        return FusionOutput(
            customer_id=customer_id,
            ml_probability=float(ml_probability),
            dl_probability=float(dl_probability),
            fusion_probability=probability,
            strategy_used=self.strategy,
            weight_ml=self.alpha,
            weight_dl=self.beta,
        )

    def fuse_many(
        self, ml_probabilities: dict[str, float], dl_probabilities: dict[str, float]
    ) -> dict[str, FusionOutput]:
        """Combine les probabilités de plusieurs clients."""
        customer_ids = sorted(set(ml_probabilities) | set(dl_probabilities))
        return {
            customer_id: self.fuse(
                customer_id,
                ml_probabilities.get(customer_id),
                dl_probabilities.get(customer_id),
            )
            for customer_id in customer_ids
        }

    def predict_class(self, probability: float | None) -> bool | None:
        if probability is None:
            return None
        return probability >= self.threshold

    def to_metadata(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy,
            "alpha": self.alpha,
            "beta": self.beta,
            "threshold": self.threshold,
            "fallback_policy": FALLBACK_DOCUMENTATION,
            **self.metadata,
        }
