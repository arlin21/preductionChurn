"""Service d'authentification."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AuthError
from app.core.security import create_access_token, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginResponse
from app.services.audit_service import AuditService


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    def authenticate(self, email: str, password: str) -> User:
        """Vérifie les identifiants et retourne l'utilisateur.

        Le message d'erreur est volontairement générique pour ne pas révéler
        l'existence d'un compte.
        """
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            self.audit.log(None, "LOGIN_FAILED", f"Tentative de connexion échouée : {email}")
            self.db.commit()
            raise AuthError("Identifiants invalides.")
        if not user.is_active:
            self.audit.log(user.id, "LOGIN_DISABLED", f"Compte désactivé : {email}")
            self.db.commit()
            raise AuthError("Ce compte est désactivé. Contactez un administrateur.")
        return user

    def login(self, email: str, password: str) -> LoginResponse:
        user = self.authenticate(email, password)
        token = create_access_token(subject=user.id, role=user.role)
        self.audit.log(user.id, "LOGIN", f"Connexion réussie : {user.email}")
        self.db.commit()
        return LoginResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user_id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
        )

    def logout(self, user: User | None) -> None:
        if user is not None:
            self.audit.log(user.id, "LOGOUT", f"Déconnexion : {user.email}")
            self.db.commit()
