"""Schémas d'évaluation comparative."""

from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class ComparisonRow(BaseModel):
    approach: str = Field(description="ML | DL | FUSION")
    model_id: int | None = None
    algorithm: str | None = None
    version: str | None = None
    sample_size: int | None = None
    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1_score: float | None = None
    roc_auc: float | None = None
    pr_auc: float | None = None
    training_time: float | None = None
    inference_time: float | None = None
    memory_usage: float | None = None
    model_size_bytes: int | None = None


class CostRow(BaseModel):
    approach: str
    training_time: float | None = None
    inference_time_per_1000: float | None = None
    memory_usage: float | None = None
    model_size_bytes: int | None = None


class EvaluationResponse(BaseModel):
    comparison: List[ComparisonRow] = Field(default_factory=list)
    recommended_approach: str | None = None
    recommendation_reason: str | None = None
    same_test_population: bool = False
    common_test_size: int | None = None
    limitations: List[str] = Field(default_factory=list)


class CostComparisonResponse(BaseModel):
    rows: List[CostRow] = Field(default_factory=list)
    summary: Dict[str, Any] | None = None
