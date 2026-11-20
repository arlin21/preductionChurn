"""Routes de consultation des clients (analystes et administrateurs)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_analyst_or_admin
from app.api.utils import page_meta, serialize_customer
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import Page
from app.schemas.customer import CustomerRead, CustomerTextCreate, CustomerTextRead
from app.services.customer_service import CustomerService

router = APIRouter(prefix="/customers", tags=["Clients"], dependencies=[Depends(require_analyst_or_admin)])


@router.get("", response_model=Page[CustomerRead], summary="Lister les clients")
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    with_texts_only: bool = Query(False),
    db: Session = Depends(get_db),
) -> Any:
    customers, total = CustomerService(db).list_customers(page, page_size, search, with_texts_only)
    return {"items": customers, "meta": page_meta(page, page_size, total)}


@router.get("/stats", summary="Statistiques des clients")
def customer_stats(db: Session = Depends(get_db)) -> dict[str, Any]:
    return CustomerService(db).stats()


@router.get("/{customer_id}", response_model=CustomerRead, summary="Détail d'un client")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    return CustomerService(db).get_customer(customer_id)


@router.get(
    "/{customer_id}/texts",
    response_model=list[CustomerTextRead],
    summary="Textes d'un client",
)
def list_customer_texts(customer_id: str, db: Session = Depends(get_db)):
    return CustomerService(db).list_texts(customer_id)


@router.post(
    "/{customer_id}/texts",
    response_model=CustomerTextRead,
    status_code=201,
    summary="Ajouter un texte à un client",
)
def add_customer_text(
    customer_id: str,
    payload: CustomerTextCreate,
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
):
    return CustomerService(db).add_text(customer_id, payload, actor=actor)


@router.post(
    "/{customer_id}/link-user",
    response_model=CustomerRead,
    summary="Rattacher un client à un compte utilisateur",
)
def link_customer_user(
    customer_id: str,
    user_id: int | None = Query(None, description="Identifiant utilisateur (null pour détacher)"),
    actor: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
):
    return CustomerService(db).link_user(customer_id, user_id, actor=actor)
