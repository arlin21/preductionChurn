"""Exceptions métier de l'application."""

from __future__ import annotations


class AppError(Exception):
    """Erreur applicative de base."""

    status_code: int = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(AppError):
    """Ressource inexistante."""

    status_code = 404


class ValidationError(AppError):
    """Données invalides fournies par l'utilisateur."""

    status_code = 422


class ConflictError(AppError):
    """Conflit avec l'état actuel (doublon, etc.)."""

    status_code = 409


class AuthError(AppError):
    """Échec d'authentification ou d'autorisation."""

    status_code = 401


class PermissionDeniedError(AppError):
    """Action interdite pour le rôle courant."""

    status_code = 403


class ModelNotAvailableError(AppError):
    """Aucun modèle entraîné n'est disponible pour l'opération demandée."""

    status_code = 409


class JobError(AppError):
    """Erreur liée à une tâche longue."""

    status_code = 500
