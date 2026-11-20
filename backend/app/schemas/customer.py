"""Schémas clients et textes clients."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import TextType


class CustomerBase(BaseModel):
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = None
    tenure: float | None = Field(default=None, ge=0)
    monthly_charges: float | None = Field(default=None, ge=0)
    total_charges: float | None = Field(default=None, ge=0)
    contract_type: str | None = None
    payment_method: str | None = None
    internet_service: str | None = None
    number_of_complaints: int | None = Field(default=None, ge=0)


class CustomerRead(CustomerBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: str
    user_id: int | None = None
    churn_label: bool | None = None
    created_at: datetime


class CustomerUpdate(CustomerBase):
    """Champs modifiables depuis l'espace client (informations autorisées)."""


class CustomerTextCreate(BaseModel):
    text_content: str = Field(min_length=3, max_length=5000)
    text_type: TextType = TextType.REVIEW


class CustomerTextRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: str
    text_content: str
    text_type: str
    created_at: datetime
