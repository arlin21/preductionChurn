"""Explicabilité de la fusion : contribution de chaque modalité."""

from __future__ import annotations

from typing import Any


def explain_fusion(
    ml_probability: float | None,
    dl_probability: float | None,
    alpha: float = 0.5,
    beta: float = 0.5,
    strategy: str = "weighted",
    meta_coefficients: dict[str, float] | None = None,
    fusion_probability: float | None = None,
    strategy_used: str | None = None,
) -> dict[str, Any]:
    """Décompose la probabilité fusionnée en contributions par modalité.

    Pour la fusion pondérée, la contribution d'une modalité est l'écart de sa
    probabilité par rapport à l'équilibre (0,5), pondéré par son poids :
    ``contribution = poids * (probabilité - 0,5)``.
    """
    if ml_probability is None and dl_probability is None:
        return {
            "strategy": strategy,
            "strategy_used": strategy_used,
            "ml_contribution": None,
            "dl_contribution": None,
            "ml_share": None,
            "dl_share": None,
            "fusion_probability": None,
            "note": "Aucune modalité disponible : aucune contribution calculable.",
        }

    if strategy == "stacking" and meta_coefficients:
        ml_contribution = float(meta_coefficients.get("ml_weight", 0.0)) * (
            (ml_probability or 0.5) - 0.5
        )
        dl_contribution = float(meta_coefficients.get("dl_weight", 0.0)) * (
            (dl_probability or 0.5) - 0.5
        )
        weights = meta_coefficients
    else:
        ml_contribution = alpha * ((ml_probability or 0.5) - 0.5)
        dl_contribution = beta * ((dl_probability or 0.5) - 0.5)
        weights = {"ml_weight": alpha, "dl_weight": beta}

    total_absolute = abs(ml_contribution) + abs(dl_contribution)
    ml_share = abs(ml_contribution) / total_absolute if total_absolute > 0 else None
    dl_share = abs(dl_contribution) / total_absolute if total_absolute > 0 else None

    note = (
        "Ces contributions décrivent l'influence relative des deux modalités sur le "
        "score combiné. Elles ne démontrent pas de relation causale."
    )
    if strategy_used in ("ml_only", "dl_only"):
        note = (
            "Une seule modalité est disponible pour ce client : la prédiction combinée "
            "correspond à cette modalité (stratégie de repli documentée)."
        )

    return {
        "strategy": strategy,
        "strategy_used": strategy_used,
        "ml_probability": ml_probability,
        "dl_probability": dl_probability,
        "fusion_probability": fusion_probability,
        "ml_contribution": round(ml_contribution, 6),
        "dl_contribution": round(dl_contribution, 6),
        "ml_share": round(ml_share, 6) if ml_share is not None else None,
        "dl_share": round(dl_share, 6) if dl_share is not None else None,
        "weights": weights,
        "note": note,
    }
