"""Prédiction avec un modèle ML entraîné."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from app.ml.artifacts import load_artifact
from app.ml.dataset import FEATURE_COLUMNS, customers_to_dataframe


class MLPredictor:
    """Charge un artefact ML et produit des probabilités de désabonnement."""

    def __init__(self, artifact: dict[str, Any]) -> None:
        self.artifact = artifact
        self.pipeline = artifact["pipeline"]
        self.algorithm: str = artifact.get("algorithm", "inconnu")
        self.version: str = artifact.get("version", "v1")
        self.feature_columns: list[str] = artifact.get("feature_columns", FEATURE_COLUMNS)

    @classmethod
    def from_path(cls, path: str | Path) -> "MLPredictor":
        return cls(load_artifact(path))

    @classmethod
    def from_model_record(cls, model: Any) -> "MLPredictor":
        """Construit le prédicteur depuis un enregistrement ``ModelRegistry``."""
        if not getattr(model, "model_path", None):
            raise FileNotFoundError(
                f"Le modèle ML #{getattr(model, 'id', '?')} n'a pas d'artefact enregistré."
            )
        return cls.from_path(model.model_path)

    def predict_dataframe(self, df: pd.DataFrame) -> np.ndarray:
        """Retourne la probabilité de désabonnement pour chaque ligne fournie."""
        if df.empty:
            return np.array([])
        return self.pipeline.predict_proba(df[self.feature_columns])[:, 1]

    def predict_customers(self, customers: Iterable[Any]) -> dict[str, float]:
        """Retourne un dictionnaire ``customer_id -> probabilité``."""
        df = customers_to_dataframe(customers)
        if df.empty:
            return {}
        probabilities = self.predict_dataframe(df)
        return {
            str(customer_id): float(probability)
            for customer_id, probability in zip(df["customer_id"].tolist(), probabilities)
        }

    def predict_customer_ids(self, all_customers: Sequence[Any], customer_ids: Sequence[str]) -> dict[str, float]:
        wanted = set(customer_ids)
        return self.predict_customers([c for c in all_customers if c.customer_id in wanted])
