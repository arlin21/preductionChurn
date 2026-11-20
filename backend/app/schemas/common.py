"""Schémas génériques : pagination et messages."""

from __future__ import annotations

from typing import Generic, List, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class Message(BaseModel):
    """Message simple renvoyé par l'API."""

    detail: str


class PageMeta(BaseModel):
    page: int = Field(ge=1, description="Numéro de page (commence à 1)")
    page_size: int = Field(ge=1, description="Nombre d'éléments par page")
    total: int = Field(ge=0, description="Nombre total d'éléments")
    total_pages: int = Field(ge=0, description="Nombre total de pages")


class Page(BaseModel, Generic[T]):
    """Réponse paginée."""

    model_config = ConfigDict(from_attributes=True)

    items: List[T]
    meta: PageMeta
