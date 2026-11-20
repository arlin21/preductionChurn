"""Schémas des jeux de données (import, validation, prétraitement)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict, Field


class DatasetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None
    file_path: str
    dataset_type: str
    total_records: int
    valid_records: int
    rejected_records: int
    file_size_bytes: int | None = None
    status: str
    validation_report: Dict[str, Any] | None = None
    preprocessing_report: Dict[str, Any] | None = None
    imported_by: int | None = None
    created_at: datetime


class ImportResult(BaseModel):
    """Résultat d'une importation de fichier CSV."""

    dataset: DatasetRead
    total_rows: int
    accepted_rows: int
    rejected_rows: int
    missing_columns: List[str] = Field(default_factory=list)
    extra_columns: List[str] = Field(default_factory=list)
    preview: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class DatasetValidationReport(BaseModel):
    dataset_id: int
    dataset_type: str
    is_valid: bool
    total_rows: int
    valid_rows: int
    invalid_rows: int
    missing_columns: List[str] = Field(default_factory=list)
    duplicate_customer_ids: int = 0
    missing_values: Dict[str, int] = Field(default_factory=dict)
    unknown_customer_ids: int = 0
    matched_customer_ids: int = 0
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class PreprocessReport(BaseModel):
    """Rapport de préparation des données."""

    initial_rows: int
    valid_rows: int
    dropped_duplicates: int
    missing_values_total: int
    missing_values_by_column: Dict[str, int] = Field(default_factory=dict)
    customers_with_texts: int
    customers_total: int
    churn_class_distribution: Dict[str, int] = Field(default_factory=dict)
    text_type_distribution: Dict[str, int] = Field(default_factory=dict)
    imputation_strategy: Dict[str, str] = Field(default_factory=dict)
    encoding_strategy: str | None = None
    scaling_strategy: str | None = None
    text_cleaning: str | None = None
    readiness: str
    warnings: List[str] = Field(default_factory=list)
