"""Service des clients : consultation (analyste) et espace client (self-service)."""

from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.models.customer import Customer
from app.models.customer_text import CustomerText
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.user_repository import UserRepository
from app.schemas.customer import CustomerTextCreate, CustomerUpdate
from app.services.audit_service import AuditService

logger = get_logger(__name__)


class CustomerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.customers = CustomerRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Consultation analyste / administrateur
    # ------------------------------------------------------------------
    def list_customers(
        self,
        page: int,
        page_size: int,
        search: str | None,
        with_texts_only: bool,
    ) -> tuple[Sequence[Customer], int]:
        return self.customers.list_customers(
            skip=(page - 1) * page_size,
            limit=page_size,
            search=search,
            with_texts_only=with_texts_only,
        )

    def get_customer(self, customer_id: str) -> Customer:
        customer = self.customers.get_by_customer_id(customer_id)
        if customer is None:
            raise NotFoundError(f"Client {customer_id} introuvable.")
        return customer

    def list_texts(self, customer_id: str) -> Sequence[CustomerText]:
        self.get_customer(customer_id)
        return self.customers.list_texts(customer_id)

    def add_text(
        self, customer_id: str, payload: CustomerTextCreate, actor: User | None = None
    ) -> CustomerText:
        self.get_customer(customer_id)
        text = self.customers.add_text(customer_id, payload.text_content, payload.text_type.value)
        self.audit.log(
            actor.id if actor else None,
            "CUSTOMER_TEXT_ADDED",
            f"Ajout d'un texte ({payload.text_type.value}) pour le client {customer_id}.",
        )
        self.db.commit()
        return text

    # ------------------------------------------------------------------
    # Espace client
    # ------------------------------------------------------------------
    def _require_linked_customer(self, user: User) -> Customer:
        customer = self.customers.get_by_user_id(user.id)
        if customer is None:
            raise NotFoundError(
                "Aucun profil client n'est associé à votre compte. "
                "Contactez un administrateur pour effectuer le rattachement."
            )
        return customer

    def client_profile(self, user: User) -> Customer:
        return self._require_linked_customer(user)

    def update_client_profile(self, user: User, payload: CustomerUpdate) -> Customer:
        customer = self._require_linked_customer(user)
        fields = payload.model_dump(exclude_unset=True)
        if not fields:
            raise ValidationError("Aucune information à mettre à jour n'a été fournie.")
        for key, value in fields.items():
            if hasattr(customer, key):
                setattr(customer, key, value)
        self.db.flush()
        self.audit.log(
            user.id,
            "CLIENT_PROFILE_UPDATED",
            f"Mise à jour du profil client {customer.customer_id}.",
        )
        self.db.commit()
        return customer

    def client_texts(self, user: User) -> Sequence[CustomerText]:
        customer = self._require_linked_customer(user)
        return self.customers.list_texts(customer.customer_id)

    def create_client_text(self, user: User, payload: CustomerTextCreate) -> CustomerText:
        customer = self._require_linked_customer(user)
        text = self.customers.add_text(
            customer.customer_id, payload.text_content, payload.text_type.value
        )
        self.audit.log(
            user.id,
            "CLIENT_TEXT_SUBMITTED",
            f"Texte ({payload.text_type.value}) soumis par le client {customer.customer_id}.",
        )
        self.db.commit()
        return text

    # ------------------------------------------------------------------
    # Rattachement (administrateur)
    # ------------------------------------------------------------------
    def link_user(self, customer_id: str, user_id: int | None, actor: User | None = None) -> Customer:
        customer = self.get_customer(customer_id)
        if user_id is not None:
            user = self.users.get_by_id(user_id)
            if user is None:
                raise NotFoundError(f"Utilisateur {user_id} introuvable.")
            existing = self.customers.get_by_user_id(user_id)
            if existing is not None and existing.customer_id != customer_id:
                raise ValidationError(
                    f"L'utilisateur {user_id} est déjà rattaché au client {existing.customer_id}."
                )
        customer.user_id = user_id
        self.db.flush()
        self.audit.log(
            actor.id if actor else None,
            "CUSTOMER_LINKED",
            f"Rattachement du client {customer_id} à l'utilisateur {user_id}.",
        )
        self.db.commit()
        return customer

    def stats(self) -> dict[str, Any]:
        return {
            "total_customers": self.customers.count(),
            "customers_with_texts": self.customers.count_with_texts(),
            "total_texts": self.customers.count_texts_total(),
            "churn_class_distribution": self.customers.churn_class_distribution(),
            "text_type_distribution": self.customers.text_type_distribution(),
        }
