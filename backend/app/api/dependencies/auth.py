"""Dépendances FastAPI : authentification JWT et contrôle des rôles."""

from __future__ import annotations

from typing import Sequence

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.constants import Role
from app.core.errors import AuthError, PermissionDeniedError
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository

# ``auto_error=False`` : on gère nous-mêmes le message d'erreur (en français).
bearer_scheme = HTTPBearer(auto_error=False, description="Jeton JWT (Bearer)")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Retourne l'utilisateur authentifié à partir du jeton JWT."""
    if credentials is None or not credentials.credentials:
        raise AuthError("Jeton d'authentification manquant.")

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Votre session a expiré. Veuillez vous reconnecter.") from exc
    except jwt.PyJWTError as exc:  # jeton illisible / signature invalide
        raise AuthError("Jeton d'authentification invalide.") from exc

    subject = payload.get("sub")
    if subject is None:
        raise AuthError("Jeton d'authentification invalide.")

    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise AuthError("Jeton d'authentification invalide.") from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise AuthError("Le compte associé à ce jeton n'existe plus.")
    if not user.is_active:
        raise AuthError("Ce compte est désactivé. Contactez un administrateur.")
    return user


def require_roles(*roles: str | Role):
    """Fabrique une dépendance qui n'autorise que les rôles fournis."""
    allowed = {role.value if isinstance(role, Role) else str(role) for role in roles}

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise PermissionDeniedError(
                "Vous n'avez pas les droits nécessaires pour effectuer cette action."
            )
        return user

    return dependency


# Dépendances prêtes à l'emploi
require_admin = require_roles(Role.ADMIN)
require_analyst = require_roles(Role.ANALYST)
require_analyst_or_admin = require_roles(Role.ANALYST, Role.ADMIN)
require_client = require_roles(Role.CLIENT)
require_any_role = require_roles(Role.ADMIN, Role.ANALYST, Role.CLIENT)


def get_client_ip(request: Request) -> str | None:
    """Adresse IP de l'appelant (utile pour la journalisation d'audit)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


__all__: Sequence[str] = [
    "get_current_user",
    "require_roles",
    "require_admin",
    "require_analyst",
    "require_analyst_or_admin",
    "require_client",
    "require_any_role",
    "get_client_ip",
]
