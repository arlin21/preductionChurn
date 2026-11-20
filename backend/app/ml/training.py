"""Entraînement, validation et évaluation des modèles de Machine Learning."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from app.core.constants import ML_ALGORITHMS, TABULAR_TARGET
from app.core.metrics import classification_metrics
from app.core.resources import directory_size_bytes, measure_resources
from app.ml.artifacts import save_artifact
from app.ml.dataset import FEATURE_COLUMNS, split_dataset
from app.ml.preprocessing import TabularPreprocessor

DEFAULT_HYPERPARAMETERS: dict[str, dict[str, Any]] = {
    "logistic_regression": {"max_iter": 2000, "C": 1.0, "solver": "lbfgs"},
    "random_forest": {
        "n_estimators": 300,
        "max_depth": None,
        "min_samples_leaf": 1,
        "n_jobs": -1,
    },
    "xgboost": {
        "n_estimators": 300,
        "max_depth": 4,
        "learning_rate": 0.1,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
    },
}


@dataclass
class MLTrainingResult:
    """Résultat complet d'un entraînement ML."""

    algorithm: str
    version: str
    metrics: dict[str, Any]
    train_metrics: dict[str, Any]
    validation_metrics: dict[str, Any]
    test_metrics: dict[str, Any]
    training_time: float
    inference_time: float
    memory_usage: float
    model_path: str
    model_size_bytes: int | None
    feature_names: list[str]
    customer_ids: dict[str, list[str]]
    oof_probabilities: dict[str, float] = field(default_factory=dict)
    hyperparameters: dict[str, Any] = field(default_factory=dict)
    preprocessing_report: dict[str, Any] = field(default_factory=dict)
    trained_at: str = field(default_factory=lambda: datetime.now(tz=timezone.utc).isoformat())


def build_estimator(
    algorithm: str, hyperparameters: dict[str, Any], scale_pos_weight: float | None = None
) -> Any:
    """Construit un estimateur scikit-learn/XGBoost configuré."""
    if algorithm not in ML_ALGORITHMS:
        raise ValueError(
            f"Algorithme ML inconnu : {algorithm}. Valeurs acceptées : {', '.join(ML_ALGORITHMS)}"
        )
    params = {**DEFAULT_HYPERPARAMETERS[algorithm], **(hyperparameters or {})}

    if algorithm == "logistic_regression":
        # Gestion du déséquilibre des classes
        return LogisticRegression(class_weight="balanced", **params)
    if algorithm == "random_forest":
        return RandomForestClassifier(class_weight="balanced_subsample", random_state=42, **params)
    # xgboost
    xgb_params = {**params, "random_state": 42, "eval_metric": "logloss", "verbosity": 0}
    if scale_pos_weight:
        xgb_params["scale_pos_weight"] = float(scale_pos_weight)
    return XGBClassifier(**xgb_params)


def _positive_class_ratio(y: pd.Series) -> float | None:
    positives = int((y == 1).sum())
    negatives = int((y == 0).sum())
    if positives == 0:
        return None
    return negatives / positives


def _out_of_fold_probabilities(
    algorithm: str,
    hyperparameters: dict[str, Any],
    train_df: pd.DataFrame,
    n_splits: int = 5,
) -> dict[str, float]:
    """Calcule les probabilités hors échantillon (out-of-fold) sur l'entraînement.

    Ces probabilités servent de base au *stacking* de la fusion, sans fuite de
    données : chaque prédiction est produite par un modèle qui n'a jamais vu le
    client concerné.
    """
    labels = train_df[TABULAR_TARGET].astype(int)
    min_class_count = int(labels.value_counts().min())
    if min_class_count < 2:
        return {}

    folds = min(n_splits, min_class_count)
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)
    oof: dict[str, float] = {}

    for train_index, valid_index in splitter.split(train_df, labels):
        fold_train = train_df.iloc[train_index]
        fold_valid = train_df.iloc[valid_index]
        ratio = _positive_class_ratio(fold_train[TABULAR_TARGET].astype(int))
        pipeline = Pipeline(
            steps=[
                ("preprocessor", TabularPreprocessor()),
                ("classifier", build_estimator(algorithm, hyperparameters, ratio)),
            ]
        )
        pipeline.fit(fold_train[FEATURE_COLUMNS], fold_train[TABULAR_TARGET].astype(int))
        probabilities = pipeline.predict_proba(fold_valid[FEATURE_COLUMNS])[:, 1]
        for customer_id, probability in zip(fold_valid["customer_id"].tolist(), probabilities):
            oof[str(customer_id)] = float(probability)
    return oof


def train_ml_model(
    df: pd.DataFrame,
    algorithm: str = "logistic_regression",
    version: str = "v1",
    test_size: float = 0.2,
    validation_size: float = 0.1,
    random_state: int = 42,
    hyperparameters: dict[str, Any] | None = None,
    compute_oof: bool = True,
) -> MLTrainingResult:
    """Entraîne un modèle ML sur les données structurées.

    Le prétraitement est ajusté **uniquement** sur le jeu d'entraînement.
    """
    hyperparameters = hyperparameters or {}
    splits = split_dataset(df, test_size=test_size, validation_size=validation_size, random_state=random_state)
    train_df, validation_df, test_df = splits["train"], splits["validation"], splits["test"]

    ratio = _positive_class_ratio(train_df[TABULAR_TARGET].astype(int))
    preprocessor = TabularPreprocessor()
    classifier = build_estimator(algorithm, hyperparameters, ratio)
    pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", classifier)])

    y_train = train_df[TABULAR_TARGET].astype(int)
    y_validation = validation_df[TABULAR_TARGET].astype(int)
    y_test = test_df[TABULAR_TARGET].astype(int)

    resources: dict[str, Any] = {}
    with measure_resources() as resources:
        pipeline.fit(train_df[FEATURE_COLUMNS], y_train)

    # Temps de prédiction mesuré sur le jeu de test
    inference_resources: dict[str, Any] = {}
    with measure_resources() as inference_resources:
        test_probabilities = pipeline.predict_proba(test_df[FEATURE_COLUMNS])[:, 1]

    train_probabilities = pipeline.predict_proba(train_df[FEATURE_COLUMNS])[:, 1]
    validation_probabilities = (
        pipeline.predict_proba(validation_df[FEATURE_COLUMNS])[:, 1]
        if len(validation_df)
        else np.array([])
    )

    train_metrics = classification_metrics(y_train.to_numpy(), train_probabilities)
    validation_metrics = (
        classification_metrics(y_validation.to_numpy(), validation_probabilities)
        if len(validation_df)
        else {}
    )
    test_metrics = classification_metrics(y_test.to_numpy(), test_probabilities)

    oof = (
        _out_of_fold_probabilities(algorithm, hyperparameters, train_df)
        if compute_oof
        else {}
    )

    feature_names = preprocessor.get_feature_names_out()

    def as_dict(frame: pd.DataFrame, probabilities: np.ndarray) -> dict[str, float]:
        return {
            str(customer_id): float(probability)
            for customer_id, probability in zip(frame["customer_id"].astype(str).tolist(), probabilities)
        }

    payload = {
        "kind": "ml",
        "algorithm": algorithm,
        "version": version,
        "pipeline": pipeline,
        "preprocessor": preprocessor,
        "classifier": classifier,
        "feature_columns": FEATURE_COLUMNS,
        "feature_names": feature_names,
        "train_customer_ids": train_df["customer_id"].astype(str).tolist(),
        "validation_customer_ids": validation_df["customer_id"].astype(str).tolist(),
        "test_customer_ids": test_df["customer_id"].astype(str).tolist(),
        "train_probabilities": as_dict(train_df, train_probabilities),
        "validation_probabilities": as_dict(validation_df, validation_probabilities)
        if len(validation_df)
        else {},
        "test_probabilities": as_dict(test_df, test_probabilities),
        "oof_probabilities": oof,
        "metrics": {
            "train": train_metrics,
            "validation": validation_metrics,
            "test": test_metrics,
        },
        "hyperparameters": {**DEFAULT_HYPERPARAMETERS[algorithm], **hyperparameters},
        "trained_at": datetime.now(tz=timezone.utc).isoformat(),
    }

    path = save_artifact(payload, algorithm, version)

    metrics = {
        **test_metrics,
        "evaluation_split": "test",
        "train_metrics": train_metrics,
        "validation_metrics": validation_metrics,
        "test_metrics": test_metrics,
        "algorithm": algorithm,
        "version": version,
    }

    return MLTrainingResult(
        algorithm=algorithm,
        version=version,
        metrics=metrics,
        train_metrics=train_metrics,
        validation_metrics=validation_metrics,
        test_metrics=test_metrics,
        training_time=float(resources.get("duration_seconds", 0.0)),
        inference_time=float(inference_resources.get("duration_seconds", 0.0)),
        memory_usage=float(resources.get("memory_delta_mb", 0.0)),
        model_path=str(path),
        model_size_bytes=directory_size_bytes(path),
        feature_names=feature_names,
        customer_ids={
            "train": payload["train_customer_ids"],
            "validation": payload["validation_customer_ids"],
            "test": payload["test_customer_ids"],
        },
        oof_probabilities=oof,
        hyperparameters=payload["hyperparameters"],
        preprocessing_report={
            "imputation": preprocessor.imputation_strategy,
            "encoding": preprocessor.encoding_strategy,
            "scaling": preprocessor.scaling_strategy,
            "class_weight": "balanced" if ratio else None,
            "scale_pos_weight": ratio,
        },
    )
