"""Point d'entrée de l'API FastAPI — Prédiction du désabonnement client."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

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
from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import configure_logging, get_logger
from app.database.base import Base
from app.database.session import SessionLocal, engine

logger = get_logger(__name__)

DESCRIPTION = """
API de prédiction du désabonnement client.

Trois approches sont comparées : **Machine Learning** (données structurées),
**Deep Learning** (textes clients) et leur **fusion**. Les métriques sont
recalculées sur une population de test commune et les coûts (temps, mémoire,
taille des modèles) sont mesurés pour chaque approche.
"""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialise les répertoires, les tables et les comptes de démonstration."""
    configure_logging()
    settings.ensure_directories()

    if settings.AUTO_CREATE_TABLES:
        # Les modèles doivent être importés pour peupler les métadonnées.
        import app.models  # noqa: F401

        Base.metadata.create_all(bind=engine)
        logger.info("Tables vérifiées / créées.")

    if settings.SEED_DEMO_ACCOUNTS:
        from app.seed import seed_demo_accounts

        with SessionLocal() as db:
            seed_demo_accounts(db)

    logger.info("%s démarré.", settings.APP_NAME)
    yield
    logger.info("%s arrêté.", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------------------------------------
# Gestion des erreurs (messages en français)
# ----------------------------------------------------------------------
@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error.get("loc", []) if part != "body")
        details.append({"champ": location, "message": error.get("msg")})
    return JSONResponse(
        status_code=422,
        content={"detail": "Données invalides.", "erreurs": details},
    )


# ----------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------
for router in (
    meta.router,
    auth.router,
    users.router,
    customers.router,
    client.router,
    datasets.router,
    models.router,
    predictions.router,
    explanations.router,
    evaluation.router,
    dashboards.router,
):
    app.include_router(router, prefix=settings.API_PREFIX)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "application": settings.APP_NAME,
        "documentation": "/docs",
        "api": settings.API_PREFIX,
    }
