"""Entraînement des modèles de fusion (pondérée et stacking)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import numpy as np

from app.core.metrics import classification_metrics
from app.core.resources import directory_size_bytes, measure_resources
from app.fusion.artifacts import save_artifact
from app.fusion.model import FusionModel
from app.fusion.stacking import (
    build_stacking_features,
    stacking_coefficients,
    train_stacking_meta_model,
)
from app.fusion.weighted import select_alpha_grid, weighted_probability

MIN_VALIDATION_SAMPLES = 30
MIN_TRAIN_SAMPLES = 20


@dataclass
class FusionTrainingResult:
    strategy: str
    version: str
    alpha: float
    beta: float
    metrics: dict[str, Any]
    train_metrics: dict[str, Any]
    validation_metrics: dict[str, Any]
    test_metrics: dict[str, Any]
    training_time: float
    inference_time: float
    memory_usage: float
    model_path: str
    model_size_bytes: int | None
    fusion_model: FusionModel
    common_sizes: dict[str, int] = field(default_factory=dict)
    alpha_grid: list[dict[str, float]] = field(default_factory=list)
    coefficients: dict[str, float] = field(default_factory=dict)
    hyperparameters: dict[str, Any] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)


def _common_ids(*id_sets: dict[str, float] | list[str], labels: dict[str, int]) -> list[str]:
    """Intersection des identifiants présents dans toutes les modalités et étiquetés."""
    common: set[str] | None = None
    for id_set in id_sets:
        keys = set(id_set.keys()) if isinstance(id_set, dict) else set(id_set)
        common = keys if common is None else common & keys
    if common is None:
        return []
    return sorted(common & set(labels.keys()))


def _labels_array(customer_ids: list[str], labels: dict[str, int]) -> np.ndarray:
    return np.array([int(labels[cid]) for cid in customer_ids], dtype=int)


def _probabilities_array(customer_ids: list[str], probabilities: dict[str, float]) -> np.ndarray:
    return np.array([float(probabilities[cid]) for cid in customer_ids], dtype=float)


def train_fusion_model(
    ml_artifact: dict[str, Any],
    dl_artifact: dict[str, Any],
    labels: dict[str, int],
    strategy: str = "weighted",
    version: str = "v1",
    alpha: float | None = None,
    beta: float | None = None,
    random_state: int = 42,
    metric: str = "f1_score",
    ml_model_id: int | None = None,
    dl_model_id: int | None = None,
    ml_artifact_path: str | None = None,
    dl_artifact_path: str | None = None,
) -> FusionTrainingResult:
    """Entraîne un modèle de fusion à partir des artefacts ML et DL.

    La fusion est ajustée et évaluée sur la **population commune** aux deux
    modalités (mêmes clients), ce qui garantit une comparaison valide.
    """
    limitations: list[str] = []

    if strategy not in ("weighted", "stacking"):
        raise ValueError(f"Stratégie de fusion inconnue : {strategy}")

    ml_train = ml_artifact.get("oof_probabilities", {}) or {}
    dl_train = dl_artifact.get("oof_probabilities", {}) or {}
    ml_validation = ml_artifact.get("validation_probabilities", {}) or {}
    dl_validation = dl_artifact.get("validation_probabilities", {}) or {}
    ml_test = ml_artifact.get("test_probabilities", {}) or {}
    dl_test = dl_artifact.get("test_probabilities", {}) or {}

    common_train = _common_ids(ml_train, dl_train, labels=labels)
    common_validation = _common_ids(ml_validation, dl_validation, labels=labels)
    common_test = _common_ids(ml_test, dl_test, labels=labels)

    if len(common_train) < MIN_TRAIN_SAMPLES:
        raise ValueError(
            "Population commune insuffisante pour entraîner la fusion : "
            f"{len(common_train)} client(s) disposent à la fois de données structurées, "
            "de textes et d'une étiquette de désabonnement (minimum "
            f"{MIN_TRAIN_SAMPLES})."
        )
    if len(common_test) < 10:
        limitations.append(
            "Le jeu de test commun aux deux modalités est réduit "
            f"({len(common_test)} clients) : les métriques de fusion sont peu stables."
        )

    y_train = _labels_array(common_train, labels)
    y_validation = _labels_array(common_validation, labels)
    y_test = _labels_array(common_test, labels)

    fusion_model = FusionModel(strategy=strategy)
    alpha_grid: list[dict[str, float]] = []
    coefficients: dict[str, float] = {}
    hyperparameters: dict[str, Any] = {"strategy": strategy}

    resources: dict[str, Any] = {}
    with measure_resources() as resources:
        if strategy == "weighted":
            if len(common_validation) >= MIN_VALIDATION_SAMPLES:
                selected_alpha, alpha_grid = select_alpha_grid(
                    _probabilities_array(common_validation, ml_validation),
                    _probabilities_array(common_validation, dl_validation),
                    y_validation,
                    metric=metric,
                )
                hyperparameters["alpha_selection"] = "grille sur la validation"
                hyperparameters["selection_metric"] = metric
            else:
                selected_alpha = alpha if alpha is not None else 0.5
                limitations.append(
                    "Jeu de validation commun trop réduit "
                    f"({len(common_validation)} clients) : les poids de la fusion pondérée "
                    "n'ont pas pu être sélectionnés par validation expérimentale. "
                    f"Poids par défaut utilisés (alpha={selected_alpha:.2f})."
                )
                hyperparameters["alpha_selection"] = "valeur par défaut (validation insuffisante)"

            if alpha is not None:
                selected_alpha = float(alpha)
            if beta is not None:
                selected_alpha = 1.0 - float(beta)

            fusion_model.alpha = float(selected_alpha)
            fusion_model.beta = 1.0 - float(selected_alpha)
        else:
            features_train, usable_train = build_stacking_features(
                common_train, ml_train, dl_train
            )
            meta_model = train_stacking_meta_model(
                features_train, _labels_array(usable_train, labels), random_state=random_state
            )
            fusion_model.meta_model = meta_model
            coefficients = stacking_coefficients(meta_model)
            hyperparameters["meta_model"] = "Régression logistique"

    # --- Évaluation sur chaque partition (population commune) -------------
    def fused_probabilities(
        customer_ids: list[str], ml_probabilities: dict[str, float], dl_probabilities: dict[str, float]
    ) -> np.ndarray:
        if not customer_ids:
            return np.array([])
        if strategy == "weighted":
            return weighted_probability(
                _probabilities_array(customer_ids, ml_probabilities),
                _probabilities_array(customer_ids, dl_probabilities),
                fusion_model.alpha,
            )
        features, _ = build_stacking_features(customer_ids, ml_probabilities, dl_probabilities)
        if features.size == 0:
            return np.array([])
        return fusion_model.meta_model.predict_proba(features)[:, 1]

    inference_resources: dict[str, Any] = {}
    with measure_resources() as inference_resources:
        test_probabilities = fused_probabilities(common_test, ml_test, dl_test)

    train_metrics = classification_metrics(
        _labels_array(common_train, labels),
        fused_probabilities(common_train, ml_train, dl_train),
    )
    validation_metrics = (
        classification_metrics(y_validation, fused_probabilities(common_validation, ml_validation, dl_validation))
        if len(common_validation)
        else {}
    )
    test_metrics = classification_metrics(y_test, test_probabilities)

    payload = {
        "kind": "fusion",
        "strategy": strategy,
        "version": version,
        "alpha": fusion_model.alpha,
        "beta": fusion_model.beta,
        "threshold": fusion_model.threshold,
        "meta_model": fusion_model.meta_model,
        "ml_model_id": ml_model_id,
        "dl_model_id": dl_model_id,
        "ml_artifact_path": ml_artifact_path,
        "dl_artifact_path": dl_artifact_path,
        "common_train_ids": common_train,
        "common_validation_ids": common_validation,
        "common_test_ids": common_test,
        "alpha_grid": alpha_grid,
        "coefficients": coefficients,
        "metrics": {
            "train": train_metrics,
            "validation": validation_metrics,
            "test": test_metrics,
        },
        "limitations": limitations,
        "trained_at": datetime.now(tz=timezone.utc).isoformat(),
    }
    path = save_artifact(payload, strategy, version)

    metrics = {
        **test_metrics,
        "evaluation_split": "test",
        "train_metrics": train_metrics,
        "validation_metrics": validation_metrics,
        "test_metrics": test_metrics,
        "strategy": strategy,
        "version": version,
    }

    return FusionTrainingResult(
        strategy=strategy,
        version=version,
        alpha=fusion_model.alpha,
        beta=fusion_model.beta,
        metrics=metrics,
        train_metrics=train_metrics,
        validation_metrics=validation_metrics,
        test_metrics=test_metrics,
        training_time=float(resources.get("duration_seconds", 0.0)),
        inference_time=float(inference_resources.get("duration_seconds", 0.0)),
        memory_usage=float(resources.get("memory_delta_mb", 0.0)),
        model_path=str(path),
        model_size_bytes=directory_size_bytes(path),
        fusion_model=fusion_model,
        common_sizes={
            "train": len(common_train),
            "validation": len(common_validation),
            "test": len(common_test),
        },
        alpha_grid=alpha_grid,
        coefficients=coefficients,
        hyperparameters=hyperparameters,
        limitations=limitations,
    )
