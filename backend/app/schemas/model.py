"""Schémas du registre de modèles et des tâches longues."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import ModelType


class ModelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    model_type: str
    algorithm: str
    version: str
    metrics: Dict[str, Any] | None = None
    hyperparameters: Dict[str, Any] | None = None
    feature_columns: Dict[str, Any] | None = None
    training_time: float | None = None
    inference_time: float | None = None
    memory_usage: float | None = None
    model_size_bytes: int | None = None
    model_path: str | None = None
    status: str
    trained_by: int | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class JobAccepted(BaseModel):
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    job_type: str
    status: str
    progress: int = Field(ge=0, le=100)
    message: str | None = None
    result: Dict[str, Any] | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class TrainRequest(BaseModel):
    """Paramètres d'entraînement ML ou DL."""

    algorithm: str | None = Field(
        default=None,
        description="ML : logistic_regression | random_forest | xgboost. DL : auto | bilstm | transformer.",
    )
    test_size: float = Field(default=0.2, gt=0.05, lt=0.5)
    validation_size: float = Field(default=0.1, ge=0.0, lt=0.4)
    random_state: int = 42
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)
    train_all_algorithms: bool = Field(
        default=False,
        description="ML uniquement : entraîne et compare les trois algorithmes puis retient le meilleur.",
    )


class TrainFusionRequest(BaseModel):
    """Paramètres d'entraînement du modèle de fusion."""

    strategy: str = Field(default="weighted", description="weighted | stacking")
    ml_model_id: int | None = None
    dl_model_id: int | None = None
    alpha: float | None = Field(default=None, ge=0.0, le=1.0)
    beta: float | None = Field(default=None, ge=0.0, le=1.0)
    test_size: float = Field(default=0.2, gt=0.05, lt=0.5)
    random_state: int = 42


class ModelListResponse(BaseModel):
    items: List[ModelRead]
    meta: Dict[str, Any] | None = None
