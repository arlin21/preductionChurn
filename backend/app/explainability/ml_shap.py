"""Explicabilité du modèle ML par valeurs de Shapley (SHAP)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import shap

from app.ml.dataset import FEATURE_COLUMNS
from app.ml.predictor import MLPredictor


def _extract_shap_values(explainer: Any, matrix: np.ndarray) -> tuple[np.ndarray, float | None]:
    """Normalise la sortie SHAP en matrice ``(n_lignes, n_variables)``."""
    values = explainer.shap_values(matrix)
    if isinstance(values, list):
        values = values[1] if len(values) > 1 else values[0]
    values = np.asarray(values)
    if values.ndim == 3:
        values = values[..., -1]

    base_value = getattr(explainer, "expected_value", None)
    if isinstance(base_value, (list, np.ndarray)):
        base_value = float(np.asarray(base_value).ravel()[-1])
    elif base_value is not None:
        base_value = float(base_value)
    return values, base_value


def build_explainer(predictor: MLPredictor, background: pd.DataFrame | None = None) -> tuple[Any, Any]:
    """Construit l'explorateur SHAP adapté au classifieur du modèle ML."""
    pipeline = predictor.pipeline
    preprocessor = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]

    if hasattr(classifier, "feature_importances_"):
        # Random Forest / XGBoost : TreeExplainer exact et rapide
        return shap.TreeExplainer(classifier), preprocessor

    # Modèles linéaires : LinearExplainer avec un échantillon de référence
    if background is None or background.empty:
        raise ValueError(
            "Un échantillon de référence est requis pour expliquer un modèle linéaire."
        )
    sample = background.head(200)
    background_matrix = preprocessor.transform(sample)
    masker = shap.maskers.Independent(background_matrix, max_samples=min(200, len(background_matrix)))
    return shap.LinearExplainer(classifier, masker), preprocessor


def explain_ml_prediction(
    predictor: MLPredictor,
    customer_row: pd.DataFrame,
    background: pd.DataFrame | None = None,
    top_k: int = 15,
) -> dict[str, Any]:
    """Explique la prédiction ML d'un client à l'aide de SHAP.

    Retourne les variables les plus influentes, leur valeur et le sens de leur
    contribution (hausse ou baisse du risque de désabonnement).
    """
    explainer, preprocessor = build_explainer(predictor, background)
    matrix = preprocessor.transform(customer_row.loc[:, FEATURE_COLUMNS])
    values, base_value = _extract_shap_values(explainer, matrix)

    feature_names = preprocessor.get_feature_names_out()
    row_values = values[0] if values.ndim > 1 else values

    raw_row = customer_row.iloc[0].to_dict()

    contributions = []
    for index, feature in enumerate(feature_names):
        contribution = float(row_values[index]) if index < len(row_values) else 0.0
        contributions.append(
            {
                "feature": feature,
                "value": _feature_value(feature, raw_row),
                "contribution": round(contribution, 6),
                "direction": "hausse" if contribution >= 0 else "baisse",
                "abs_contribution": abs(contribution),
            }
        )

    contributions.sort(key=lambda item: item["abs_contribution"], reverse=True)
    selected = contributions[:top_k]
    for item in selected:
        item.pop("abs_contribution", None)

    probability = float(predictor.predict_dataframe(customer_row)[0])
    return {
        "probability": probability,
        "base_value": base_value,
        "contributions": selected,
        "all_contributions": [
            {key: value for key, value in item.items() if key != "abs_contribution"}
            for item in contributions
        ],
        "method": "SHAP (Shapley Additive exPlanations)",
    }


def _feature_value(feature_name: str, raw_row: dict[str, Any]) -> str | None:
    """Retrouve la valeur brute associée à une variable encodée."""
    if feature_name in raw_row:
        value = raw_row[feature_name]
        return None if value is None or (isinstance(value, float) and np.isnan(value)) else str(value)
    # Variable encodée one-hot : "contract_type_Mensuel" -> contract_type
    for column in FEATURE_COLUMNS:
        if feature_name.startswith(f"{column}_"):
            modality = feature_name[len(column) + 1 :]
            raw_value = raw_row.get(column)
            active = raw_value is not None and str(raw_value).strip() == modality
            return f"{column} = {modality} ({'actif' if active else 'inactif'})"
    return None


def global_feature_importance(
    predictor: MLPredictor, background: pd.DataFrame, max_rows: int = 200
) -> list[dict[str, Any]]:
    """Importance globale des variables (moyenne des |valeurs SHAP|)."""
    sample = background.head(max_rows)
    explainer, preprocessor = build_explainer(predictor, sample)
    matrix = preprocessor.transform(sample.loc[:, FEATURE_COLUMNS])
    values, _ = _extract_shap_values(explainer, matrix)
    importance = np.abs(values).mean(axis=0)
    feature_names = preprocessor.get_feature_names_out()

    ranked = sorted(
        (
            {"feature": feature_names[index], "importance": round(float(score), 6)}
            for index, score in enumerate(importance)
        ),
        key=lambda item: item["importance"],
        reverse=True,
    )
    return ranked
