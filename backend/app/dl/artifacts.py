"""Sauvegarde et chargement des artefacts du modèle de Deep Learning."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def dl_models_dir() -> Path:
    path = _models_root() / "dl"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _models_root() -> Path:
    from app.core.config import settings

    return settings.models_path


def model_dir(algorithm: str, version: str) -> Path:
    """Répertoire d'un modèle DL : ``storage/models/dl/<algorithm>_<version>/``."""
    path = dl_models_dir() / f"{algorithm}_{version}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_artifact(payload: dict[str, Any], algorithm: str, version: str, state_dict: Any) -> Path:
    """Écrit ``config.json``, ``vocabulary.json`` et ``weights.pt``."""
    import torch

    directory = model_dir(algorithm, version)
    (directory / "config.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    torch.save(state_dict, directory / "weights.pt")
    return directory


def save_vocabulary(vocabulary: Any, algorithm: str, version: str) -> Path:
    return vocabulary.save(model_dir(algorithm, version) / "vocabulary.json")


def load_artifact(path: str | Path) -> dict[str, Any]:
    """Charge ``config.json`` depuis un répertoire de modèle DL."""
    directory = Path(path)
    config_path = directory / "config.json"
    if not config_path.exists():
        raise FileNotFoundError(f"Artefact DL introuvable : {config_path}")
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    payload["directory"] = str(directory)
    return payload
