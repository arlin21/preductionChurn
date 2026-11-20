"""Fusion par stacking : méta-modèle entraîné sur les prédictions hors échantillon."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression

from app.core.metrics import classification_metrics


def build_stacking_features(
    customer_ids: list[str],
    ml_probabilities: dict[str, float],
    dl_probabilities: dict[str, float],
) -> tuple[np.ndarray, list[str]]:
    """Construit la matrice ``[P_ML, P_DL]`` pour les clients communs."""
    usable = [
        customer_id
        for customer_id in customer_ids
        if customer_id in ml_probabilities and customer_id in dl_probabilities
    ]
    features = np.array(
        [[ml_probabilities[cid], dl_probabilities[cid]] for cid in usable], dtype=float
    ).reshape(-1, 2)
    return features, usable


def train_stacking_meta_model(
    features: np.ndarray,
    labels: np.ndarray,
    random_state: int = 42,
    **hyperparameters: Any,
) -> LogisticRegression:
    """Entraîne le méta-modèle de fusion (régression logistique).

    Les caractéristiques fournies doivent être des prédictions **hors
    échantillon** (out-of-fold) : le méta-modèle n'a donc jamais accès à une
    prédiction produite par un modèle ayant vu l'étiquette correspondante.
    """
    params = {"max_iter": 2000, "C": 1.0, "class_weight": "balanced", **hyperparameters}
    meta_model = LogisticRegression(random_state=random_state, **params)
    meta_model.fit(features, labels)
    return meta_model


def evaluate_stacking(
    meta_model: LogisticRegression, features: np.ndarray, labels: np.ndarray
) -> dict[str, Any]:
    """Évalue le méta-modèle sur un jeu de données étiqueté."""
    if features.size == 0:
        return classification_metrics([], [])
    probabilities = meta_model.predict_proba(features)[:, 1]
    return classification_metrics(labels, probabilities)


def stacking_coefficients(meta_model: LogisticRegression) -> dict[str, float]:
    """Coefficients du méta-modèle : contribution de chaque modalité."""
    coefficients = meta_model.coef_.ravel().tolist()
    return {
        "intercept": float(meta_model.intercept_.ravel()[0]),
        "ml_weight": float(coefficients[0]) if len(coefficients) > 0 else 0.0,
        "dl_weight": float(coefficients[1]) if len(coefficients) > 1 else 0.0,
    }
