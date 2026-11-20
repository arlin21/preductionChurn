"""Routes de gestion des utilisateurs (réservées aux administrateurs)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_admin
from app.api.utils import page_meta
from app.core.constants import Role
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import Message, Page
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Utilisateurs"], dependencies=[Depends(require_admin)])


@router.get("", response_model=Page[UserRead], summary="Lister les utilisateurs")
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: Role | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
) -> Any:
    users, total = UserService(db).list_users(page, page_size, role.value if role else None, search)
    return {"items": users, "meta": page_meta(page, page_size, total)}


@router.get("/stats", summary="Statistiques des utilisateurs")
def user_stats(db: Session = Depends(get_db)) -> dict[str, int]:
    return UserService(db).stats()


@router.post("", response_model=UserRead, status_code=201, summary="Créer un utilisateur")
def create_user(
    payload: UserCreate,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    return UserService(db).create_user(payload, actor=actor)


@router.get("/{user_id}", response_model=UserRead, summary="Détail d'un utilisateur")
def get_user(user_id: int, db: Session = Depends(get_db)) -> User:
    return UserService(db).get_user(user_id)


@router.patch("/{user_id}", response_model=UserRead, summary="Modifier un utilisateur")
def update_user(
    user_id: int,
    payload: UserUpdate,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    return UserService(db).update_user(user_id, payload, actor=actor)


@router.delete("/{user_id}", response_model=Message, summary="Supprimer un utilisateur")
def delete_user(
    user_id: int,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Message:
    UserService(db).delete_user(user_id, actor=actor)
    return Message(detail="Utilisateur supprimé.")
