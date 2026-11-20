"""Routes des tableaux de bord par rôle."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    require_admin,
    require_analyst_or_admin,
    require_client,
)
from app.database.session import get_db
from app.models.user import User
from app.schemas.dashboard import AdminDashboard, AnalystDashboard, ClientDashboard
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboards", tags=["Tableaux de bord"])


@router.get("/analyst", response_model=AnalystDashboard, summary="Tableau de bord analyste")
def analyst_dashboard(
    _: User = Depends(require_analyst_or_admin), db: Session = Depends(get_db)
) -> Any:
    return DashboardService(db).analyst_dashboard()


@router.get("/admin", response_model=AdminDashboard, summary="Tableau de bord administrateur")
def admin_dashboard(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> Any:
    return DashboardService(db).admin_dashboard()


@router.get("/client", response_model=ClientDashboard, summary="Tableau de bord client")
def client_dashboard(
    user: User = Depends(require_client), db: Session = Depends(get_db)
) -> Any:
    return DashboardService(db).client_dashboard(user)
