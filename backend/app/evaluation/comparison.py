"""Comparaison rigoureuse des approches ML, DL et fusion.

Les métriques comparées sont recalculées sur la **même population de test**
(c'est-à-dire les clients qui disposent à la fois de données structurées, de
textes et d'une étiquette de désabonnement). Si cette population commune est
trop réduite, la limitation est signalée explicitement.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np

from app.core.metrics import classification_metrics
from app.fusion.model import FusionModel

MIN_RELIABLE_SAMPLE = 30
METRIC_KEYS = ("accuracy", "precision", "recall", "f1_score", "roc_auc", "pr_auc")


def _fusion_probabilities(
    fusion_artifact: dict[str, Any],
    customer_ids: Sequence[str],
    ml_probabilities: dict[str, float],
    dl_probabilities: dict[str, float],
) -> np.ndarray:
    """Reconstruit les probabilités de fusion pour une liste de clients."""
    model = FusionModel(
        strategy=fusion_artifact.get("strategy", "weighted"),
        alpha=float(fusion_artifact.get("alpha", 0.5)),
        beta=float(fusion_artifact.get("beta", 0.5)),
        meta_model=fusion_artifact.get("meta_model"),
    )
    outputs = model.fuse_many(
        {cid: ml_probabilities[cid] for cid in customer_ids if cid in ml_probabilities},
        {cid: dl_probabilities[cid] for cid in customer_ids if cid in dl_probabilities},
    )
    values = []
    for customer_id in customer_ids:
        output = outputs.get(customer_id)
        values.append(np.nan if output is None or output.fusion_probability is None else output.fusion_probability)
    return np.array(values, dtype=float)


def evaluate_common_population(
    ml_artifact: dict[str, Any] | None,
    dl_artifact: dict[str, Any] | None,
    fusion_artifact: dict[str, Any] | None,
    labels: dict[str, int],
) -> dict[str, Any]:
    """Évalue ML, DL et fusion sur leur population de test commune.

    Retourne un rapport structuré : lignes de comparaison, population commune
    utilisée, approche recommandée et limitations identifiées.
    """
    limitations: list[str] = []

    if not ml_artifact or not dl_artifact:
        return {
            "comparison": [],
            "common_test_size": 0,
            "same_test_population": False,
            "recommended_approach": None,
            "recommendation_reason": None,
            "limitations": [
                "Les deux modèles de base (ML et DL) doivent être entraînés pour permettre "
                "une comparaison valide sur une population commune."
            ],
        }

    ml_test = ml_artifact.get("test_probabilities", {}) or {}
    dl_test = dl_artifact.get("test_probabilities", {}) or {}

    common_ids = sorted(set(ml_test.keys()) & set(dl_test.keys()) & set(labels.keys()))

    if fusion_artifact:
        fusion_test_ids = set(fusion_artifact.get("common_test_ids", []) or [])
        if fusion_test_ids:
            common_ids = sorted(set(common_ids) & fusion_test_ids)
    else:
        limitations.append(
            "Aucun modèle de fusion entraîné : la comparaison se limite aux approches ML et DL."
        )

    if len(common_ids) < MIN_RELIABLE_SAMPLE:
        limitations.append(
            f"Population de test commune réduite ({len(common_ids)} clients) : "
            "les métriques comparatives doivent être interprétées avec prudence."
        )
    if not common_ids:
        limitations.append(
            "Aucun client ne possède simultanément des données structurées, des textes et "
            "une étiquette de désabonnement : aucune comparaison directe n'est possible."
        )

    y_true = np.array([int(labels[cid]) for cid in common_ids], dtype=int)
    ml_values = np.array([ml_test[cid] for cid in common_ids], dtype=float)
    dl_values = np.array([dl_test[cid] for cid in common_ids], dtype=float)

    rows: list[dict[str, Any]] = []

    def add_row(approach: str, probabilities: np.ndarray, model_record: dict[str, Any] | None) -> None:
        metrics = classification_metrics(y_true, probabilities) if len(common_ids) else {}
        record = model_record or {}
        rows.append(
            {
                "approach": approach,
                **{key: metrics.get(key) for key in METRIC_KEYS},
                "sample_size": int(len(common_ids)),
                "model_id": record.get("id"),
                "algorithm": record.get("algorithm"),
                "version": record.get("version"),
                "training_time": record.get("training_time"),
                "inference_time": record.get("inference_time"),
                "memory_usage": record.get("memory_usage"),
                "model_size_bytes": record.get("model_size_bytes"),
            }
        )

    add_row("ML", ml_values, ml_artifact.get("_record"))
    add_row("DL", dl_values, dl_artifact.get("_record"))

    if fusion_artifact:
        fusion_values = _fusion_probabilities(fusion_artifact, common_ids, ml_test, dl_test)
        valid_mask = ~np.isnan(fusion_values)
        if not valid_mask.all():
            limitations.append(
                "Certains clients de la population commune n'ont pas de prédiction fusionnée "
                "(modalité manquante) ; ils sont exclus du calcul des métriques de fusion."
            )
        add_row(
            "FUSION",
            fusion_values[valid_mask],
            fusion_artifact.get("_record"),
        )
        rows[-1]["sample_size"] = int(valid_mask.sum())

    recommended, reason = recommend_approach(rows)

    return {
        "comparison": rows,
        "common_test_size": len(common_ids),
        "same_test_population": bool(common_ids),
        "recommended_approach": recommended,
        "recommendation_reason": reason,
        "limitations": limitations,
    }


def recommend_approach(rows: Sequence[dict[str, Any]]) -> tuple[str | None, str | None]:
    """Recommande une approche à partir des métriques et des coûts.

    Critère : meilleur F1-score (adapté aux classes déséquilibrées), départagé
    par le ROC-AUC puis par un coût d'entraînement plus faible.
    """
    usable = [row for row in rows if row.get("f1_score") is not None]
    if not usable:
        return None, "Métriques insuffisantes pour établir une recommandation."

    best = max(
        usable,
        key=lambda row: (
            row.get("f1_score") or 0.0,
            row.get("roc_auc") or 0.0,
            -(row.get("training_time") or 0.0),
        ),
    )
    algorithm = best.get("algorithm") or ""
    reason = (
        f"L'approche {best['approach']}"
        + (f" ({algorithm})" if algorithm else "")
        + f" obtient le meilleur F1-score ({best.get('f1_score'):.4f})"
        + (
            f" avec un ROC-AUC de {best['roc_auc']:.4f}"
            if best.get("roc_auc") is not None
            else ""
        )
        + f" sur {best.get('sample_size')} clients de test communs."
    )
    if len(usable) > 1 and best["approach"] == "FUSION":
        others = [row for row in usable if row["approach"] != "FUSION"]
        best_single = max(others, key=lambda row: row.get("f1_score") or 0.0)
        gain = (best.get("f1_score") or 0.0) - (best_single.get("f1_score") or 0.0)
        reason += (
            f" Le gain de F1 par rapport à la meilleure approche isolée "
            f"({best_single['approach']}) est de {gain:+.4f}."
        )
    return best["approach"], reason


def build_cost_rows(records: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Construit le tableau comparatif des coûts (temps, mémoire, taille)."""
    rows: list[dict[str, Any]] = []
    for record in records:
        inference_time = record.get("inference_time")
        rows.append(
            {
                "approach": record.get("approach") or record.get("model_type"),
                "model_id": record.get("id"),
                "algorithm": record.get("algorithm"),
                "version": record.get("version"),
                "training_time": record.get("training_time"),
                "inference_time": inference_time,
                "inference_time_per_1000": (
                    round(float(inference_time) * 1000, 6) if inference_time is not None else None
                ),
                "memory_usage": record.get("memory_usage"),
                "model_size_bytes": record.get("model_size_bytes"),
            }
        )
    return rows
