"""Service de journalisation des actions sensibles."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories.audit_repository import AuditRepository


class AuditService:
    """Enregistre les actions importantes réalisées dans l'application."""

    def __init__(self, db: Session) -> None:
        self.repository = AuditRepository(db)

    def log(self, user_id: int | None, action: str, description: str | None = None) -> None:
        self.repository.log(user_id=user_id, action=action, description=description)

    def recent(self, limit: int = 20):
        return self.repository.list_recent(limit=limit)
