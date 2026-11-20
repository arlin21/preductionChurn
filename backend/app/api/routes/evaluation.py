"""Routes d'évaluation comparative des approches."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_analyst_or_admin
from app.database.session import get_db
from app.services.evaluation_service import EvaluationService

router = APIRouter(prefix="/evaluation", tags=["Évaluation"], dependencies=[Depends(require_analyst_or_admin)])


@router.get("/comparison", summary="Comparer ML, DL et fusion")
def comparison(
    ml_model_id: int | None = Query(None),
    dl_model_id: int | None = Query(None),
    fusion_model_id: int | None = Query(None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Recalcule les métriques des trois approches sur une population de test commune."""
    return EvaluationService(db).comparison(
        ml_model_id=ml_model_id, dl_model_id=dl_model_id, fusion_model_id=fusion_model_id
    )


@router.get("/costs", summary="Comparer les coûts des approches")
def costs(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Compare les coûts (temps d'entraînement, inférence, mémoire, taille des modèles)."""
    return EvaluationService(db).costs()
