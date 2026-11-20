"""Sauvegarde et chargement des artefacts du modèle ML."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from app.core.config import settings


def ml_models_dir() -> Path:
    """Répertoire des modèles ML (créé si nécessaire)."""
    path = settings.models_path / "ml"
    path.mkdir(parents=True, exist_ok=True)
    return path


def artifact_filename(algorithm: str, version: str) -> str:
    return f"{algorithm}_{version}.joblib"


def artifact_path(algorithm: str, version: str) -> Path:
    return ml_models_dir() / artifact_filename(algorithm, version)


def save_artifact(payload: dict[str, Any], algorithm: str, version: str) -> Path:
    """Sérialise l'artefact complet (prétraitement + modèle + métadonnées)."""
    path = artifact_path(algorithm, version)
    joblib.dump(payload, path, compress=3)
    return path


def load_artifact(path: str | Path) -> dict[str, Any]:
    """Charge un artefact ML depuis le disque."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Artefact ML introuvable : {file_path}")
    return joblib.load(file_path)
