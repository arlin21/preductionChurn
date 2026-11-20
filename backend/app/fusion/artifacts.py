"""Sauvegarde et chargement des modèles de fusion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from app.core.config import settings


def fusion_models_dir() -> Path:
    path = settings.models_path / "fusion"
    path.mkdir(parents=True, exist_ok=True)
    return path


def artifact_path(strategy: str, version: str) -> Path:
    return fusion_models_dir() / f"{strategy}_{version}.joblib"


def save_artifact(payload: dict[str, Any], strategy: str, version: str) -> Path:
    path = artifact_path(strategy, version)
    joblib.dump(payload, path, compress=3)
    return path


def load_artifact(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Artefact de fusion introuvable : {file_path}")
    return joblib.load(file_path)
