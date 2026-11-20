"""Service de gestion des utilisateurs."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy.orm import Session

from app.core.constants import Role
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserUpdate
from app.services.audit_service import AuditService


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    def list_users(
        self, page: int, page_size: int, role: str | None, search: str | None
    ) -> tuple[Sequence[User], int]:
        return self.users.list_users(
            skip=(page - 1) * page_size, limit=page_size, role=role, search=search
        )

    def get_user(self, user_id: int) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"Utilisateur {user_id} introuvable.")
        return user

    def create_user(self, payload: UserCreate, actor: User | None = None) -> User:
        if self.users.get_by_email(payload.email) is not None:
            raise ConflictError(f"Un compte existe déjà pour l'adresse {payload.email}.")
        user = self.users.create(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            role=payload.role.value,
            is_active=payload.is_active,
        )
        self.audit.log(
            actor.id if actor else None,
            "USER_CREATED",
            f"Création de l'utilisateur {user.email} (rôle {user.role}).",
        )
        self.db.commit()
        return user

    def update_user(self, user_id: int, payload: UserUpdate, actor: User | None = None) -> User:
        user = self.get_user(user_id)
        if payload.email and payload.email.lower() != user.email.lower():
            existing = self.users.get_by_email(payload.email)
            if existing is not None and existing.id != user.id:
                raise ConflictError(f"Adresse e-mail déjà utilisée : {payload.email}.")
        fields = payload.model_dump(exclude_unset=True)
        password = fields.pop("password", None)
        if "role" in fields and fields["role"] is not None:
            fields["role"] = fields["role"].value if hasattr(fields["role"], "value") else fields["role"]
        if password:
            fields["password_hash"] = hash_password(password)
        self.users.update(user, **fields)
        self.audit.log(
            actor.id if actor else None,
            "USER_UPDATED",
            f"Mise à jour de l'utilisateur {user.email}.",
        )
        self.db.commit()
        return user

    def delete_user(self, user_id: int, actor: User | None = None) -> None:
        user = self.get_user(user_id)
        if actor is not None and actor.id == user.id:
            raise ValidationError("Vous ne pouvez pas supprimer votre propre compte.")
        email = user.email
        self.users.delete(user)
        self.audit.log(
            actor.id if actor else None, "USER_DELETED", f"Suppression de l'utilisateur {email}."
        )
        self.db.commit()

    def stats(self) -> dict[str, int]:
        by_role = self.users.count_by_role()
        return {
            "total_users": self.users.count(),
            "active_users": self.users.count(active_only=True),
            **by_role,
        }
