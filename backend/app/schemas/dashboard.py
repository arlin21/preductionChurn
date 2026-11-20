"""Schémas des tableaux de bord."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, Field


class DistributionItem(BaseModel):
    label: str
    value: int


class PredictionOverTimeItem(BaseModel):
    date: str
    predictions: int
    high_risk: int
    medium_risk: int
    low_risk: int


class ApproachComparisonItem(BaseModel):
    approach: str
    mean_probability: float | None = None
    high_risk_count: int = 0


class RecentPrediction(BaseModel):
    prediction_id: int
    customer_id: str
    fusion_probability: float | None = None
    risk_level: str | None = None
    created_at: datetime


class AnalystDashboard(BaseModel):
    total_customers: int
    customers_with_texts: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    predicted_churn_rate: float
    total_predictions: int
    datasets_count: int
    trained_models: int
    risk_distribution: List[DistributionItem] = Field(default_factory=list)
    approach_comparison: List[ApproachComparisonItem] = Field(default_factory=list)
    predictions_over_time: List[PredictionOverTimeItem] = Field(default_factory=list)
    recent_predictions: List[RecentPrediction] = Field(default_factory=list)
    ml_model: Dict[str, Any] | None = None
    dl_model: Dict[str, Any] | None = None
    fusion_model: Dict[str, Any] | None = None


class AdminDashboard(BaseModel):
    total_users: int
    active_users: int
    users_by_role: List[DistributionItem] = Field(default_factory=list)
    total_datasets: int
    datasets_by_type: List[DistributionItem] = Field(default_factory=list)
    total_models: int
    models_by_type: List[DistributionItem] = Field(default_factory=list)
    total_predictions: int
    recent_audit_logs: List[Dict[str, Any]] = Field(default_factory=list)


class ClientDashboard(BaseModel):
    full_name: str
    email: str
    customer_id: str | None = None
    subscription: Dict[str, Any] | None = None
    text_count: int = 0
    recent_texts: List[Dict[str, Any]] = Field(default_factory=list)
