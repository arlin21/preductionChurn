"""Dépendances réutilisables de l'API."""

from app.api.dependencies.auth import (
    get_client_ip,
    get_current_user,
    require_admin,
    require_analyst,
    require_analyst_or_admin,
    require_any_role,
    require_client,
    require_roles,
)

__all__ = [
    "get_client_ip",
    "get_current_user",
    "require_admin",
    "require_analyst",
    "require_analyst_or_admin",
    "require_any_role",
    "require_client",
    "require_roles",
]
