"""Prédiction avec le modèle de Deep Learning entraîné."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch

from app.core.resources import measure_resources
from app.dl.artifacts import load_artifact
from app.dl.dataset import pad_sequences
from app.dl.model import BiLSTMClassifier
from app.dl.vocabulary import Vocabulary


class DLPredictor:
    """Charge un modèle DL (BiLSTM) et produit des probabilités au niveau client."""

    def __init__(self, artifact: dict[str, Any]) -> None:
        directory = Path(artifact["directory"])
        vocabulary_path = directory / "vocabulary.json"
        weights_path = directory / "weights.pt"
        if not vocabulary_path.exists() or not weights_path.exists():
            raise FileNotFoundError(f"Artefact DL incomplet dans {directory}")

        hyperparameters = artifact.get("hyperparameters", {})
        self.artifact = artifact
        self.directory = directory
        self.algorithm: str = artifact.get("algorithm", "bilstm")
        self.version: str = artifact.get("version", "v1")
        self.max_len: int = int(artifact.get("max_len", 200))
        self.vocabulary = Vocabulary.load(vocabulary_path)

        self.model = BiLSTMClassifier(
            vocab_size=int(artifact.get("vocab_size", len(self.vocabulary))),
            embedding_dim=int(hyperparameters.get("embedding_dim", 128)),
            hidden_dim=int(hyperparameters.get("hidden_dim", 128)),
            num_layers=int(hyperparameters.get("num_layers", 2)),
            dropout=float(hyperparameters.get("dropout", 0.4)),
            pad_id=int(artifact.get("pad_id", self.vocabulary.pad_id)),
        )
        state_dict = torch.load(weights_path, map_location="cpu", weights_only=True)
        self.model.load_state_dict(state_dict)
        self.model.eval()

    @classmethod
    def from_path(cls, path: str | Path) -> "DLPredictor":
        return cls(load_artifact(path))

    @classmethod
    def from_model_record(cls, model: Any) -> "DLPredictor":
        if not getattr(model, "model_path", None):
            raise FileNotFoundError(
                f"Le modèle DL #{getattr(model, 'id', '?')} n'a pas d'artefact enregistré."
            )
        return cls.from_path(model.model_path)

    def predict_documents(self, documents: dict[str, str]) -> dict[str, float]:
        """Prédit la probabilité de désabonnement à partir de documents client."""
        if not documents:
            return {}
        customer_ids = list(documents.keys())
        token_ids = pad_sequences(
            [self.vocabulary.encode(documents[cid]) for cid in customer_ids],
            self.max_len,
            self.vocabulary.pad_id,
        )
        with torch.no_grad():
            tensor = torch.tensor(token_ids, dtype=torch.long)
            probabilities = torch.sigmoid(self.model(tensor)).cpu().numpy()
        return {
            customer_id: float(probability)
            for customer_id, probability in zip(customer_ids, probabilities)
        }

    def predict_with_timing(self, documents: dict[str, str]) -> tuple[dict[str, float], float]:
        """Retourne les probabilités et le temps de prédiction associé."""
        resources: dict[str, Any] = {}
        with measure_resources() as resources:
            predictions = self.predict_documents(documents)
        return predictions, float(resources.get("duration_seconds", 0.0))

    def token_attention(self, document: str) -> list[tuple[str, float]]:
        """Poids d'attention par token (utilisé pour l'explicabilité DL)."""
        token_ids = self.vocabulary.encode(document)[: self.max_len]
        tokens = document.split()[: self.max_len]
        if not token_ids:
            return []
        padded = token_ids + [self.vocabulary.pad_id] * (self.max_len - len(token_ids))
        with torch.no_grad():
            tensor = torch.tensor([padded], dtype=torch.long)
            _, weights = self.model.forward_with_weights(tensor)
        attention = weights[0].cpu().numpy()[: len(tokens)]
        return [(token, float(weight)) for token, weight in zip(tokens, attention)]

    def probability_for_document(self, document: str) -> float:
        return self.predict_documents({"_": document}).get("_", float("nan"))
