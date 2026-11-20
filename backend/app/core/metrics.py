"""Calcul des métriques de classification (source unique pour ML, DL et évaluation)."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if np.isnan(result) or np.isinf(result):
        return None
    return result


def classification_metrics(
    y_true: Sequence[int] | np.ndarray,
    y_proba: Sequence[float] | np.ndarray,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Calcule les métriques de classification à partir des probabilités.

    Les métriques indéfinies (une seule classe présente dans ``y_true``)
    sont renvoyées à ``None`` plutôt qu'inventées.
    """
    y_true_arr = np.asarray(y_true).astype(int).ravel()
    y_proba_arr = np.asarray(y_proba, dtype=float).ravel()

    if y_true_arr.size == 0 or y_proba_arr.size == 0:
        return {
            "sample_size": 0,
            "accuracy": None,
            "precision": None,
            "recall": None,
            "f1_score": None,
            "roc_auc": None,
            "pr_auc": None,
            "threshold": threshold,
            "confusion_matrix": None,
            "positive_rate": None,
            "predicted_positive_rate": None,
        }

    y_pred = (y_proba_arr >= threshold).astype(int)
    single_class = len(np.unique(y_true_arr)) < 2

    return {
        "sample_size": int(y_true_arr.size),
        "accuracy": _safe_float(accuracy_score(y_true_arr, y_pred)),
        "precision": _safe_float(precision_score(y_true_arr, y_pred, zero_division=0)),
        "recall": _safe_float(recall_score(y_true_arr, y_pred, zero_division=0)),
        "f1_score": _safe_float(f1_score(y_true_arr, y_pred, zero_division=0)),
        "roc_auc": None if single_class else _safe_float(roc_auc_score(y_true_arr, y_proba_arr)),
        "pr_auc": None if single_class else _safe_float(average_precision_score(y_true_arr, y_proba_arr)),
        "threshold": threshold,
        "confusion_matrix": confusion_matrix(y_true_arr, y_pred, labels=[0, 1]).tolist(),
        "positive_rate": _safe_float(y_true_arr.mean()),
        "predicted_positive_rate": _safe_float(y_pred.mean()),
    }


def merge_metrics(*metric_dicts: dict[str, Any]) -> dict[str, Any]:
    """Fusionne plusieurs dictionnaires de métriques (dernier prioritaire)."""
    merged: dict[str, Any] = {}
    for metrics in metric_dicts:
        merged.update(metrics)
    return merged
