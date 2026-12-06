"""Routes de prédiction (ML, DL, fusion) et consultation des clients à risque."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_analyst_or_admin
from app.api.utils import page_meta, serialize_customer, serialize_prediction
from app.database.session import get_db
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.schemas.common import Message, Page
from app.schemas.prediction import (
    PredictBinaryRequest,
    PredictRequest,
    PredictionDetail,
    PredictionRead,
    RiskCustomerRead,
)
from app.services.prediction_service import PredictionService

router = APIRouter(prefix="/predictions", tags=["Prédictions"], dependencies=[Depends(require_analyst_or_admin)])


def _serialize_run(result: dict[str, Any], db: Session) -> dict[str, Any]:
    """Sérialise le résultat d'une prédiction et joint les informations client.

    Les variables structurées du client sont ajoutées à chaque prédiction afin
    que l'interface puisse interpréter le score (comment/pourquoi/quand).
    """
    payload = {key: value for key, value in result.items() if key != "predictions"}
    predictions = result.get("predictions", [])
    customer_ids = [item.customer_id for item in predictions]
    customers = {
        customer.customer_id: customer
        for customer in CustomerRepository(db).get_many_by_customer_ids(customer_ids)
    }
    serialized: list[dict[str, Any]] = []
    for item in predictions:
        data = serialize_prediction(item)
        customer = customers.get(item.customer_id)
        data["customer"] = serialize_customer(customer) if customer is not None else None
        serialized.append(data)
    payload["predictions"] = serialized
    return payload


@router.post("/ml", summary="Prédire avec le modèle ML")
def predict_ml(
    payload: PredictBinaryRequest,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _serialize_run(PredictionService(db).predict_ml(payload, actor=actor), db)


@router.post("/dl", summary="Prédire avec le modèle DL")
def predict_dl(
    payload: PredictBinaryRequest,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _serialize_run(PredictionService(db).predict_dl(payload, actor=actor), db)


@router.post("/fusion", summary="Prédire avec la fusion ML + DL")
def predict_fusion(
    payload: PredictRequest,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _serialize_run(PredictionService(db).predict_fusion(payload, actor=actor), db)


@router.get("", response_model=Page[PredictionRead], summary="Lister les prédictions")
def list_predictions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    risk_level: str | None = Query(None),
    search: str | None = Query(None),
    order_by: str = Query("fusion_desc"),
    db: Session = Depends(get_db),
) -> Any:
    predictions, total = PredictionService(db).list_predictions(
        page, page_size, risk_level, search, order_by
    )
    return {
        "items": [serialize_prediction(item) for item in predictions],
        "meta": page_meta(page, page_size, total),
    }


@router.get("/risk-customers", response_model=Page[RiskCustomerRead], summary="Clients à risque")
def list_risk_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    risk_level: str | None = Query(None),
    search: str | None = Query(None),
    order_by: str = Query("fusion_desc"),
    db: Session = Depends(get_db),
) -> Any:
    rows, total = PredictionService(db).risk_customers(page, page_size, risk_level, search, order_by)
    return {"items": rows, "meta": page_meta(page, page_size, total)}


@router.get("/{prediction_id}", response_model=PredictionDetail, summary="Détail d'une prédiction")
def get_prediction(prediction_id: int, db: Session = Depends(get_db)) -> Any:
    detail = PredictionService(db).get_prediction_detail(prediction_id)
    prediction = detail["prediction"]
    payload = serialize_prediction(prediction, explanation_count=detail["explanation_count"])
    customer = detail["customer"]
    payload["customer"] = serialize_customer(customer) if customer is not None else None
    payload["available_modalities"] = detail["available_modalities"]
    return payload


@router.delete("", response_model=Message, summary="Supprimer toutes les prédictions")
def delete_predictions(
    actor: User = Depends(require_analyst_or_admin), db: Session = Depends(get_db)
) -> Message:
    deleted = PredictionService(db).delete_all_predictions(actor=actor)
    return Message(detail=f"{deleted} prédiction(s) supprimée(s).")
