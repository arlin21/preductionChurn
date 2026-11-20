"""Routes de l'espace client (accès restreint au client authentifié).

Aucun score de risque, probabilité ou explication n'est exposé au client :
ces informations sont réservées aux analystes et administrateurs.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_client
from app.database.session import get_db
from app.models.user import User
from app.schemas.customer import CustomerTextCreate, CustomerTextRead, CustomerUpdate
from app.schemas.dashboard import ClientDashboard
from app.services.customer_service import CustomerService
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/client", tags=["Espace client"])


def _public_profile(customer) -> dict[str, Any]:
    """Informations client exposables (sans étiquette ni score)."""
    return {
        "customer_id": customer.customer_id,
        "age": customer.age,
        "gender": customer.gender,
        "tenure": customer.tenure,
        "monthly_charges": customer.monthly_charges,
        "total_charges": customer.total_charges,
        "contract_type": customer.contract_type,
        "payment_method": customer.payment_method,
        "internet_service": customer.internet_service,
        "number_of_complaints": customer.number_of_complaints,
    }


@router.get("/dashboard", response_model=ClientDashboard, summary="Mon tableau de bord")
def my_dashboard(user: User = Depends(require_client), db: Session = Depends(get_db)) -> Any:
    return DashboardService(db).client_dashboard(user)


@router.get("/profile", summary="Mon profil")
def my_profile(user: User = Depends(require_client), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _public_profile(CustomerService(db).client_profile(user))


@router.put("/profile", summary="Mettre à jour mon profil")
def update_profile(
    payload: CustomerUpdate,
    user: User = Depends(require_client),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return _public_profile(CustomerService(db).update_client_profile(user, payload))


@router.get(
    "/texts",
    response_model=list[CustomerTextRead],
    summary="Mes retours",
)
def my_texts(user: User = Depends(require_client), db: Session = Depends(get_db)):
    return CustomerService(db).client_texts(user)


@router.post(
    "/texts",
    response_model=CustomerTextRead,
    status_code=201,
    summary="Soumettre un retour",
)
def submit_text(
    payload: CustomerTextCreate,
    user: User = Depends(require_client),
    db: Session = Depends(get_db),
):
    return CustomerService(db).create_client_text(user, payload)
