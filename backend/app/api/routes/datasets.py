"""Routes de gestion des jeux de données (import, validation, préparation)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.background import launch_job
from app.api.dependencies.auth import require_analyst_or_admin
from app.api.utils import page_meta
from app.core.config import settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import Page
from app.schemas.dataset import (
    DatasetRead,
    DatasetValidationReport,
    ImportResult,
    PreprocessReport,
)
from app.schemas.model import JobAccepted
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/datasets", tags=["Jeux de données"], dependencies=[Depends(require_analyst_or_admin)])


@router.get("", response_model=Page[DatasetRead], summary="Lister les jeux de données")
def list_datasets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    dataset_type: str | None = Query(None),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
) -> Any:
    datasets, total = DatasetService(db).list_datasets(page, page_size, dataset_type, status)
    return {"items": datasets, "meta": page_meta(page, page_size, total)}


@router.get("/templates", summary="Modèles CSV disponibles")
def list_templates() -> list[dict[str, Any]]:
    """Liste les gabarits CSV fournis avec l'application."""
    directory = settings.templates_path
    if not directory.exists():
        return []
    templates = []
    for path in sorted(directory.glob("*.csv")):
        templates.append(
            {
                "name": path.stem.replace("_", " ").capitalize(),
                "filename": path.name,
                "dataset_type": "TABULAR" if "tabular" in path.stem else "TEXT",
                "size_bytes": path.stat().st_size,
            }
        )
    return templates


@router.get("/history", summary="Historique des imports")
def import_history(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return DatasetService(db).import_history()


@router.post("/preprocess", response_model=JobAccepted, summary="Préparer les données")
def preprocess_data(
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> JobAccepted:
    """Lance l'analyse et le nettoyage des données (tâche longue)."""
    actor_id = actor.id

    def worker(session: Session, actor_obj: User | None, progress):
        return DatasetService(session).preprocess(actor=actor_obj, progress=progress)

    job = launch_job("DATA_PREPROCESSING", actor_id, worker)
    return JobAccepted(
        job_id=job.job_id,
        status=job.status,
        message="Préparation des données démarrée.",
    )


@router.get("/preprocess/{job_id}", summary="État de la préparation des données")
def preprocess_status(job_id: str) -> dict[str, Any]:
    from app.core.errors import NotFoundError
    from app.services.jobs import job_manager

    job = job_manager.get(job_id)
    if job is None:
        raise NotFoundError(f"Tâche {job_id} introuvable.")
    return job.to_dict()


@router.post("/import", response_model=ImportResult, summary="Importer un fichier CSV")
async def import_dataset(
    file: UploadFile = File(..., description="Fichier CSV (UTF-8 ou Latin-1)"),
    dataset_type: str = Form(..., description="TABULAR ou TEXT"),
    name: str | None = Form(None),
    description: str | None = Form(None),
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> Any:
    content = await file.read()
    return DatasetService(db).import_csv(
        filename=file.filename or "import.csv",
        content=content,
        dataset_type=dataset_type,
        name=name,
        description=description,
        actor=actor,
    )


@router.get("/{dataset_id}", response_model=DatasetRead, summary="Détail d'un jeu de données")
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    return DatasetService(db).get_dataset(dataset_id)


@router.get("/{dataset_id}/preview", summary="Aperçu des premières lignes")
def preview_dataset(
    dataset_id: int, limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)
) -> list[dict[str, Any]]:
    return DatasetService(db).preview(dataset_id, limit=limit)


@router.post(
    "/{dataset_id}/validate",
    response_model=DatasetValidationReport,
    summary="Valider un jeu de données",
)
def validate_dataset(
    dataset_id: int,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> Any:
    return DatasetService(db).validate(dataset_id, actor=actor)
