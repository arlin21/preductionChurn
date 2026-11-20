"""Routes du registre de modèles et des entraînements (tâches longues)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.background import launch_job
from app.api.dependencies.auth import require_analyst_or_admin
from app.api.utils import serialize_model
from app.core.constants import ModelStatus, ModelType
from app.core.errors import NotFoundError
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import Message
from app.schemas.model import (
    JobAccepted,
    JobStatusResponse,
    ModelListResponse,
    TrainFusionRequest,
    TrainRequest,
)
from app.services.audit_service import AuditService
from app.services.dl_service import DLService
from app.services.fusion_service import FusionService
from app.services.jobs import job_manager
from app.services.ml_service import MLService
from app.repositories.model_repository import ModelRepository

router = APIRouter(prefix="/models", tags=["Modèles"], dependencies=[Depends(require_analyst_or_admin)])


# ----------------------------------------------------------------------
# Tâches longues
# ----------------------------------------------------------------------
@router.get("/jobs", response_model=list[JobStatusResponse], summary="Lister les tâches")
def list_jobs(limit: int = Query(50, ge=1, le=200)) -> list[dict[str, Any]]:
    return [job.to_dict() for job in job_manager.list(limit=limit)]


@router.get("/jobs/{job_id}", response_model=JobStatusResponse, summary="État d'une tâche")
def get_job(job_id: str) -> dict[str, Any]:
    job = job_manager.get(job_id)
    if job is None:
        raise NotFoundError(f"Tâche {job_id} introuvable.")
    return job.to_dict()


# ----------------------------------------------------------------------
# Entraînements
# ----------------------------------------------------------------------
@router.post("/ml/train", response_model=JobAccepted, summary="Entraîner un modèle ML")
def train_ml(
    payload: TrainRequest,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> JobAccepted:
    actor_id = actor.id

    def worker(session: Session, actor_obj: User | None, progress):
        return MLService(session).train(payload, actor=actor_obj, progress=progress)

    job = launch_job("ML_TRAINING", actor_id, worker)
    return JobAccepted(job_id=job.job_id, status=job.status, message="Entraînement ML démarré.")


@router.post("/dl/train", response_model=JobAccepted, summary="Entraîner un modèle DL")
def train_dl(
    payload: TrainRequest,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> JobAccepted:
    actor_id = actor.id

    def worker(session: Session, actor_obj: User | None, progress):
        return DLService(session).train(payload, actor=actor_obj, progress=progress)

    job = launch_job("DL_TRAINING", actor_id, worker)
    return JobAccepted(job_id=job.job_id, status=job.status, message="Entraînement DL démarré.")


@router.post("/fusion/train", response_model=JobAccepted, summary="Entraîner un modèle de fusion")
def train_fusion(
    payload: TrainFusionRequest,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> JobAccepted:
    actor_id = actor.id

    def worker(session: Session, actor_obj: User | None, progress):
        return FusionService(session).train(payload, actor=actor_obj, progress=progress)

    job = launch_job("FUSION_TRAINING", actor_id, worker)
    return JobAccepted(job_id=job.job_id, status=job.status, message="Entraînement de la fusion démarré.")


# ----------------------------------------------------------------------
# Consultation
# ----------------------------------------------------------------------
@router.get("", response_model=ModelListResponse, summary="Lister les modèles")
def list_models(
    model_type: ModelType | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> Any:
    repository = ModelRepository(db)
    records, total = repository.list_models(
        skip=(page - 1) * page_size,
        limit=page_size,
        model_type=model_type.value if model_type else None,
    )
    return {"items": [serialize_model(record) for record in records], "meta": {"total": total}}


@router.get("/{model_id}", summary="Détail d'un modèle")
def get_model(model_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    record = ModelRepository(db).get_by_id(model_id)
    if record is None:
        raise NotFoundError(f"Modèle {model_id} introuvable.")
    return serialize_model(record)


@router.post("/{model_id}/activate", summary="Activer un modèle")
def activate_model(
    model_id: int,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    repository = ModelRepository(db)
    record = repository.get_by_id(model_id)
    if record is None:
        raise NotFoundError(f"Modèle {model_id} introuvable.")
    if record.status not in (ModelStatus.TRAINED.value, ModelStatus.ARCHIVED.value, ModelStatus.ACTIVE.value):
        raise NotFoundError(f"Le modèle {model_id} n'est pas entraîné et ne peut pas être activé.")
    repository.activate(record)
    AuditService(db).log(actor.id, "MODEL_ACTIVATED", f"Activation du modèle #{model_id}.")
    db.commit()
    return serialize_model(record)


@router.delete("/{model_id}", response_model=Message, summary="Supprimer un modèle")
def delete_model(
    model_id: int,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> Message:
    repository = ModelRepository(db)
    record = repository.get_by_id(model_id)
    if record is None:
        raise NotFoundError(f"Modèle {model_id} introuvable.")
    repository.delete(record)
    AuditService(db).log(actor.id, "MODEL_DELETED", f"Suppression du modèle #{model_id}.")
    db.commit()
    return Message(detail="Modèle supprimé.")
