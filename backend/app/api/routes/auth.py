"""Routes d'authentification."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse
from app.schemas.common import Message
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post("/login", response_model=LoginResponse, summary="Connexion")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """Authentifie un utilisateur et retourne un jeton d'accès JWT."""
    return AuthService(db).login(str(payload.email), payload.password)


@router.post("/logout", response_model=Message, summary="Déconnexion")
def logout(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Message:
    """Journalise la déconnexion (le jeton reste valable jusqu'à expiration)."""
    AuthService(db).logout(user)
    return Message(detail="Déconnexion réussie.")


@router.get("/me", response_model=UserRead, summary="Profil courant")
def read_current_user(user: User = Depends(get_current_user)) -> User:
    """Retourne le profil de l'utilisateur authentifié."""
    return user
