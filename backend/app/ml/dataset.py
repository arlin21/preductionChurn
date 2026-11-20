"""Construction et division des jeux de données structurées pour le modèle ML."""

from __future__ import annotations

from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from app.core.constants import (
    TABULAR_CATEGORICAL_FEATURES,
    TABULAR_NUMERIC_FEATURES,
    TABULAR_TARGET,
)

# Colonnes d'entrée du modèle ML
FEATURE_COLUMNS: list[str] = list(TABULAR_NUMERIC_FEATURES) + list(TABULAR_CATEGORICAL_FEATURES)


def customers_to_dataframe(customers: Iterable[Any]) -> pd.DataFrame:
    """Convertit une liste d'objets ``Customer`` en DataFrame exploitable."""
    rows: list[dict[str, Any]] = []
    for customer in customers:
        row = {"customer_id": customer.customer_id}
        for column in FEATURE_COLUMNS:
            row[column] = getattr(customer, column, None)
        row[TABULAR_TARGET] = customer.churn_label
        rows.append(row)

    if not rows:
        return pd.DataFrame(columns=["customer_id", *FEATURE_COLUMNS, TABULAR_TARGET])

    df = pd.DataFrame(rows)
    # Coercition explicite : les CSV peuvent contenir des chaînes numériques.
    for column in TABULAR_NUMERIC_FEATURES:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    for column in TABULAR_CATEGORICAL_FEATURES:
        df[column] = df[column].astype("string").str.strip()
    df[TABULAR_TARGET] = pd.to_numeric(df[TABULAR_TARGET], errors="coerce")
    return df


def clean_tabular_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Nettoie le DataFrame : doublons, valeurs manquantes, valeurs aberrantes.

    Retourne le DataFrame nettoyé et un rapport de nettoyage.
    """
    initial_rows = len(df)
    report: dict[str, Any] = {"initial_rows": initial_rows}

    # 1. Doublons sur l'identifiant client
    duplicated_mask = df.duplicated(subset=["customer_id"], keep="first")
    dropped_duplicates = int(duplicated_mask.sum())
    df = df.loc[~duplicated_mask].copy()

    # 2. Valeurs manquantes explicites (chaînes vides -> NaN)
    for column in TABULAR_CATEGORICAL_FEATURES:
        df[column] = df[column].replace({"": pd.NA, "nan": pd.NA})

    missing_before = df[FEATURE_COLUMNS].isna().sum().to_dict()

    # 3. Contraintes métier : bornes physiques
    if "age" in df:
        df.loc[(df["age"] < 0) | (df["age"] > 120), "age"] = np.nan
    for column in ("tenure", "monthly_charges", "total_charges", "number_of_complaints"):
        if column in df:
            df.loc[df[column] < 0, column] = np.nan

    report.update(
        {
            "dropped_duplicates": dropped_duplicates,
            "missing_values_by_column": {
                key: int(value) for key, value in missing_before.items() if value
            },
            "missing_values_total": int(sum(missing_before.values())),
            "valid_rows": int(len(df)),
        }
    )
    return df, report


def split_dataset(
    df: pd.DataFrame,
    test_size: float = 0.2,
    validation_size: float = 0.1,
    random_state: int = 42,
) -> dict[str, pd.DataFrame]:
    """Découpe le jeu de données en entraînement / validation / test.

    La séparation est effectuée au niveau du client (une ligne = un client) et
    stratifiée sur l'étiquette de désabonnement afin de conserver la
    distribution des classes. Le jeu de test n'est jamais utilisé pour
    ajuster un prétraitement.
    """
    labeled = df.loc[df[TABULAR_TARGET].notna()].copy()
    if labeled.empty:
        raise ValueError(
            "Aucune donnée étiquetée (churn_label) disponible pour entraîner le modèle ML."
        )

    labels = labeled[TABULAR_TARGET].astype(int)
    if labels.nunique() < 2:
        raise ValueError(
            "L'étiquette churn_label ne contient qu'une seule classe : "
            "l'entraînement supervisé est impossible."
        )

    stratify = labels if labels.value_counts().min() >= 2 else None

    train_val, test = train_test_split(
        labeled,
        test_size=test_size,
        random_state=random_state,
        stratify=stratify,
    )

    if validation_size and validation_size > 0:
        relative_val = validation_size / (1.0 - test_size)
        relative_val = min(max(relative_val, 0.05), 0.5)
        stratify_tv = (
            train_val[TABULAR_TARGET].astype(int)
            if train_val[TABULAR_TARGET].astype(int).value_counts().min() >= 2
            else None
        )
        train, validation = train_test_split(
            train_val,
            test_size=relative_val,
            random_state=random_state,
            stratify=stratify_tv,
        )
    else:
        train, validation = train_val, train_val.iloc[0:0]

    return {
        "train": train.reset_index(drop=True),
        "validation": validation.reset_index(drop=True),
        "test": test.reset_index(drop=True),
    }


def dataframe_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Résumé statistique léger du jeu de données."""
    return {
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_values": {k: int(v) for k, v in df.isna().sum().to_dict().items() if v},
        "churn_distribution": {
            str(k): int(v) for k, v in df[TABULAR_TARGET].value_counts(dropna=False).items()
        }
        if TABULAR_TARGET in df
        else {},
    }
