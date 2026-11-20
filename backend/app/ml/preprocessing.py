"""Prétraitement des variables structurées pour le modèle ML.

Le prétraitement est encapsulé dans une classe sérialisable afin d'être :
  - ajusté uniquement sur les données d'entraînement (pas de fuite de données) ;
  - réutilisé tel quel lors de la prédiction.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.constants import TABULAR_CATEGORICAL_FEATURES, TABULAR_NUMERIC_FEATURES
from app.ml.dataset import FEATURE_COLUMNS

NUMERIC_PIPELINE = Pipeline(
    steps=[
        # Valeurs manquantes : imputation par la médiane (apprise sur l'entraînement)
        ("imputer", SimpleImputer(strategy="median")),
        # Standardisation : indispensable pour les modèles linéaires
        ("scaler", StandardScaler()),
    ]
)

CATEGORICAL_PIPELINE = Pipeline(
    steps=[
        # Valeurs manquantes : imputation par la modalité la plus fréquente
        ("imputer", SimpleImputer(strategy="most_frequent")),
        # Encodage one-hot des variables catégorielles
        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]
)


class TabularPreprocessor:
    """Transforme les colonnes structurées brutes en matrice numérique."""

    def __init__(self, numeric_features: Sequence[str] | None = None,
                 categorical_features: Sequence[str] | None = None) -> None:
        self.numeric_features = list(numeric_features or TABULAR_NUMERIC_FEATURES)
        self.categorical_features = list(categorical_features or TABULAR_CATEGORICAL_FEATURES)
        self.transformer = ColumnTransformer(
            transformers=[
                ("num", NUMERIC_PIPELINE, self.numeric_features),
                ("cat", CATEGORICAL_PIPELINE, self.categorical_features),
            ],
            remainder="drop",
        )
        self.encoding_strategy = "OneHotEncoder (handle_unknown=ignore)"
        self.scaling_strategy = "StandardScaler (variables numériques)"
        self.imputation_strategy = {
            **{column: "médiane" for column in self.numeric_features},
            **{column: "modalité la plus fréquente" for column in self.categorical_features},
        }

    # --- API scikit-learn ------------------------------------------------
    def fit(self, df: pd.DataFrame, y: Any = None) -> "TabularPreprocessor":
        self.transformer.fit(self._prepare(df))
        return self

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        return self.transformer.transform(self._prepare(df))

    def fit_transform(self, df: pd.DataFrame, y: Any = None) -> np.ndarray:
        return self.transformer.fit_transform(self._prepare(df))

    def get_feature_names_out(self) -> list[str]:
        """Noms lisibles des variables après encodage."""
        try:
            names = list(self.transformer.get_feature_names_out())
        except Exception:  # pragma: no cover - dépend de la version sklearn
            return list(FEATURE_COLUMNS)
        cleaned = []
        for name in names:
            if name.startswith("num__"):
                cleaned.append(name[len("num__"):])
            elif name.startswith("cat__"):
                cleaned.append(name[len("cat__"):])
            else:
                cleaned.append(name)
        return cleaned

    def get_params(self, deep: bool = True) -> dict[str, Any]:  # pragma: no cover - utilitaire
        return {
            "numeric_features": list(self.numeric_features),
            "categorical_features": list(self.categorical_features),
        }

    # --- Interne ---------------------------------------------------------
    @staticmethod
    def _prepare(df: pd.DataFrame) -> pd.DataFrame:
        """Sélectionne et normalise les colonnes attendues."""
        missing = [column for column in FEATURE_COLUMNS if column not in df.columns]
        if missing:
            raise ValueError(
                f"Colonnes manquantes pour le prétraitement ML : {', '.join(missing)}"
            )
        prepared = df.loc[:, FEATURE_COLUMNS].copy()
        for column in TABULAR_NUMERIC_FEATURES:
            prepared[column] = pd.to_numeric(prepared[column], errors="coerce")
        for column in TABULAR_CATEGORICAL_FEATURES:
            prepared[column] = prepared[column].astype("string").str.strip()
            prepared[column] = prepared[column].fillna("Inconnu")
        return prepared
