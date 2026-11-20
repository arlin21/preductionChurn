"""Routes HTTP de l'API."""

from app.api.routes import (
    auth,
    client,
    customers,
    dashboards,
    datasets,
    evaluation,
    explanations,
    meta,
    models,
    predictions,
    users,
)

__all__ = [
    "auth",
    "client",
    "customers",
    "dashboards",
    "datasets",
    "evaluation",
    "explanations",
    "meta",
    "models",
    "predictions",
    "users",
]
