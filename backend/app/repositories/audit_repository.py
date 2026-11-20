"""Accès au journal d'audit."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def log(self, user_id: int | None, action: str, description: str | None = None) -> AuditLog:
        entry = AuditLog(user_id=user_id, action=action, description=description)
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_recent(self, limit: int = 20) -> Sequence[AuditLog]:
        stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        return self.db.execute(stmt).scalars().all()
