"""Utilitaires partagés par les routes de l'API."""

from __future__ import annotations

from typing import Any, Sequence

from app.models.model_registry import ModelRegistry
from app.models.prediction import Prediction
from app.schemas.common import PageMeta


def page_meta(page: int, page_size: int, total: int) -> PageMeta:
    total_pages = (total + page_size - 1) // page_size if page_size else 0
    return PageMeta(page=page, page_size=page_size, total=total, total_pages=total_pages)


def serialize_prediction(prediction: Prediction, explanation_count: int | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": prediction.id,
        "customer_id": prediction.customer_id,
        "ml_probability": prediction.ml_probability,
        "dl_probability": prediction.dl_probability,
        "fusion_probability": prediction.fusion_probability,
        "predicted_class": prediction.predicted_class,
        "risk_level": prediction.risk_level,
        "model_version": prediction.model_version,
        "context": prediction.context,
        "created_at": prediction.created_at,
    }
    if explanation_count is not None:
        payload["explanation_count"] = explanation_count
    return payload


def serialize_model(record: ModelRegistry) -> dict[str, Any]:
    return {
        "id": record.id,
        "name": record.name,
        "model_type": record.model_type,
        "algorithm": record.algorithm,
        "version": record.version,
        "metrics": record.metrics,
        "hyperparameters": record.hyperparameters,
        "feature_columns": record.feature_columns,
        "training_time": record.training_time,
        "inference_time": record.inference_time,
        "memory_usage": record.memory_usage,
        "model_size_bytes": record.model_size_bytes,
        "model_path": record.model_path,
        "status": record.status,
        "trained_by": record.trained_by,
        "notes": record.notes,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


def serialize_customer(customer) -> dict[str, Any]:
    return {
        "id": customer.id,
        "customer_id": customer.customer_id,
        "user_id": customer.user_id,
        "age": customer.age,
        "gender": customer.gender,
        "tenure": customer.tenure,
        "monthly_charges": customer.monthly_charges,
        "total_charges": customer.total_charges,
        "contract_type": customer.contract_type,
        "payment_method": customer.payment_method,
        "internet_service": customer.internet_service,
        "number_of_complaints": customer.number_of_complaints,
        "churn_label": customer.churn_label,
        "created_at": customer.created_at,
    }


def serialize_values(items: Sequence[Any]) -> list[dict[str, Any]]:
    return [serialize_prediction(item) for item in items]
