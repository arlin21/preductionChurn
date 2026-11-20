"""Fusion pondérée : sélection des poids par validation expérimentale."""

from __future__ import annotations

import numpy as np

from app.core.metrics import classification_metrics


def weighted_probability(
    ml_probabilities: np.ndarray, dl_probabilities: np.ndarray, alpha: float
) -> np.ndarray:
    """``P_fusion = alpha * P_ML + (1 - alpha) * P_DL``."""
    beta = 1.0 - alpha
    return alpha * ml_probabilities + beta * dl_probabilities


def select_alpha_grid(
    ml_probabilities: np.ndarray,
    dl_probabilities: np.ndarray,
    labels: np.ndarray,
    metric: str = "f1_score",
    step: float = 0.05,
) -> tuple[float, list[dict[str, float]]]:
    """Sélectionne ``alpha`` par recherche sur grille sur la validation.

    La métrique d'optimisation par défaut est le F1-score, plus adapté aux
    classes déséquilibrées que l'exactitude. Retourne le meilleur ``alpha`` et
    le détail des scores.
    """
    if len(labels) == 0:
        return 0.5, []

    grid = np.arange(0.0, 1.0 + 1e-9, step)
    results: list[dict[str, float]] = []
    best_alpha = 0.5
    best_score = -np.inf

    for alpha in grid:
        fused = weighted_probability(ml_probabilities, dl_probabilities, float(alpha))
        metrics = classification_metrics(labels, fused)
        score = metrics.get(metric)
        if score is None:
            score = metrics.get("accuracy") or 0.0
        results.append(
            {
                "alpha": round(float(alpha), 4),
                "beta": round(1.0 - float(alpha), 4),
                metric: float(score),
                "roc_auc": float(metrics.get("roc_auc") or 0.0),
            }
        )
        if score > best_score:
            best_score = score
            best_alpha = float(alpha)

    return best_alpha, results
