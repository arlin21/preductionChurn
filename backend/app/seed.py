"""Création des comptes de démonstration et données initiales.

Ces comptes sont uniquement destinés à la démonstration et à l'évaluation de
l'application. Ils ne sont créés que s'ils n'existent pas déjà et le mot de
passe est configurable via ``DEMO_PASSWORD``.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import Role
from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.user_repository import UserRepository

logger = get_logger(__name__)

# Le domaine est volontairement explicite (``churn-demo.fr``) : les domaines
# réservés (``.local``, ``.test``…) sont refusés par la validation des adresses
# électroniques.
DEMO_ACCOUNTS = (
    ("Administrateur", "admin@churn-demo.fr", Role.ADMIN),
    ("Analyste Données", "analyste@churn-demo.fr", Role.ANALYST),
    ("Client Démo", "client@churn-demo.fr", Role.CLIENT),
)


def seed_demo_accounts(db: Session, password: str | None = None) -> list[User]:
    """Crée les comptes de démonstration manquants."""
    repository = UserRepository(db)
    password = password or settings.DEMO_PASSWORD
    created: list[User] = []

    for full_name, email, role in DEMO_ACCOUNTS:
        if repository.get_by_email(email) is not None:
            continue
        user = repository.create(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            role=role.value,
            is_active=True,
        )
        created.append(user)
        logger.info("Compte de démonstration créé : %s (%s)", email, role.value)

    if created:
        db.commit()
    return created


def link_demo_client(db: Session, customer_id: str = "C0001") -> None:
    """Rattache le compte client de démonstration à un client s'il existe."""
    users = UserRepository(db)
    customers = CustomerRepository(db)

    client_user = users.get_by_email("client@churn-demo.fr")
    if client_user is None or customers.get_by_user_id(client_user.id) is not None:
        return

    customer = customers.get_by_customer_id(customer_id)
    if customer is None:
        return
    customer.user_id = client_user.id
    db.commit()
    logger.info("Compte client de démonstration rattaché au client %s", customer_id)
