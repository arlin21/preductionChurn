"""Explicabilité du modèle DL : attribution par perturbation (occlusion).

Méthode retenue : suppression successive de chaque token du document, puis
mesure de la variation de probabilité. Un token dont la suppression **fait
baisser** la probabilité de désabonnement contribue positivement au risque.

Cette méthode est agnostique à l'architecture (elle n'exige que le modèle
entraîné) et produit des attributions directement interprétables.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import torch

from app.dl.predictor import DLPredictor


def explain_dl_prediction(
    predictor: DLPredictor, document: str, top_k: int = 15, batch_size: int = 256
) -> dict[str, Any]:
    """Explique la prédiction DL d'un document client.

    Retourne les tokens les plus influents, leur poids et le sens de leur
    contribution. Les poids d'attention du modèle sont également fournis à
    titre complémentaire.
    """
    tokens = document.split()
    if not tokens:
        return {
            "probability": None,
            "tokens": [],
            "attention": [],
            "method": "Occlusion (suppression de token)",
        }

    base_probability = predictor.probability_for_document(document)

    token_ids = predictor.vocabulary.encode(document)[: predictor.max_len]
    tokens = tokens[: len(token_ids)]
    unk_id = predictor.vocabulary.unk_id
    pad_id = predictor.vocabulary.pad_id
    max_len = predictor.max_len

    variants = []
    for index in range(len(token_ids)):
        sequence = list(token_ids)
        sequence[index] = unk_id
        padded = sequence + [pad_id] * (max_len - len(sequence))
        variants.append(padded)

    matrix = np.array(variants, dtype=np.int64)
    perturbed = []
    predictor.model.eval()
    with torch.no_grad():
        for start in range(0, len(matrix), batch_size):
            batch = torch.tensor(matrix[start : start + batch_size], dtype=torch.long)
            perturbed.extend(torch.sigmoid(predictor.model(batch)).cpu().numpy().tolist())

    contributions = [
        {
            "token": token,
            "weight": round(float(base_probability) - float(probability), 6),
            "perturbed_probability": round(float(probability), 6),
            "direction": "hausse" if float(base_probability) - float(probability) >= 0 else "baisse",
        }
        for token, probability in zip(tokens, perturbed)
    ]
    contributions.sort(key=lambda item: abs(item["weight"]), reverse=True)

    attention = predictor.token_attention(document)

    return {
        "probability": float(base_probability),
        "tokens": contributions[:top_k],
        "attention": [
            {"token": token, "weight": round(float(weight), 6)} for token, weight in attention[:top_k]
        ],
        "method": "Occlusion (suppression de token) — méthode agnostique au modèle",
    }
