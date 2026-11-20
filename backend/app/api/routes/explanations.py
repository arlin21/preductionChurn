"""Routes d'explicabilité (SHAP pour le ML, occlusion pour le DL, fusion)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_analyst_or_admin
from app.core.errors import ModelNotAvailableError, NotFoundError
from app.database.session import get_db
from app.explainability.dl_attribution import explain_dl_prediction
from app.schemas.explanation import ExplanationSet
from app.services.dl_service import DLService
from app.services.explanation_service import ExplanationService
from app.services.prediction_service import PredictionService

router = APIRouter(prefix="/explanations", tags=["Explicabilité"], dependencies=[Depends(require_analyst_or_admin)])


@router.get("/global-importance", summary="Importance globale des variables (SHAP)")
def global_importance(
    max_rows: int = Query(200, ge=20, le=1000), db: Session = Depends(get_db)
) -> dict[str, Any]:
    return ExplanationService(db).global_importance(max_rows=max_rows)


@router.get(
    "/predictions/{prediction_id}",
    response_model=ExplanationSet,
    summary="Explications enregistrées d'une prédiction",
)
def get_explanations(prediction_id: int, db: Session = Depends(get_db)) -> Any:
    return ExplanationService(db).get(prediction_id)


@router.post(
    "/predictions/{prediction_id}",
    response_model=ExplanationSet,
    summary="Calculer les explications d'une prédiction",
)
def generate_explanations(
    prediction_id: int,
    top_k: int = Query(15, ge=3, le=50),
    db: Session = Depends(get_db),
) -> Any:
    return ExplanationService(db).generate(prediction_id, top_k=top_k)


@router.get(
    "/predictions/{prediction_id}/text",
    summary="Attribution par token (modèle DL)",
)
def text_attribution(
    prediction_id: int,
    top_k: int = Query(15, ge=3, le=50),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    prediction = PredictionService(db).get_prediction(prediction_id)
    dl = DLService(db)
    documents = dl.documents_for_customers([prediction.customer_id])
    document = documents.get(prediction.customer_id)
    if not document:
        raise NotFoundError(
            "Aucun texte n'est disponible pour ce client : l'attribution par token est impossible."
        )
    try:
        predictor, record = dl.load_predictor()
    except ModelNotAvailableError as exc:
        raise exc
    result = explain_dl_prediction(predictor, document, top_k=top_k)
    result["model"] = {"id": record.id, "algorithm": record.algorithm, "version": record.version}
    return result
