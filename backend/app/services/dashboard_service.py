"""Service des tableaux de bord (analyste, administrateur, client)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import RISK_LEVEL_LABELS, ROLE_LABELS, RiskLevel, Role
from app.core.errors import NotFoundError
from app.core.logging import get_logger
from app.models.prediction import Prediction
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.model_repository import ModelRepository
from app.repositories.prediction_repository import PredictionRepository
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService

logger = get_logger(__name__)

APPROACH_LABELS = {"ML": "Machine Learning", "DL": "Deep Learning", "FUSION": "Fusion ML + DL"}


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.customers = CustomerRepository(db)
        self.predictions = PredictionRepository(db)
        self.datasets = DatasetRepository(db)
        self.models = ModelRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Tableau de bord analyste
    # ------------------------------------------------------------------
    def analyst_dashboard(self) -> dict[str, Any]:
        risk_counts = self.predictions.count_by_risk()
        total_predictions = self.predictions.count()
        predicted_churn_rate = self._predicted_churn_rate(total_predictions)

        mean_by_approach = self.predictions.mean_probability_by_approach()
        high_by_approach = self.predictions.high_risk_count_by_approach()

        return {
            "total_customers": self.customers.count(),
            "customers_with_texts": self.customers.count_with_texts(),
            "high_risk_count": risk_counts.get("HIGH", 0),
            "medium_risk_count": risk_counts.get("MEDIUM", 0),
            "low_risk_count": risk_counts.get("LOW", 0),
            "predicted_churn_rate": predicted_churn_rate,
            "total_predictions": total_predictions,
            "datasets_count": self.datasets.count(),
            "trained_models": self.models.count(trained_only=True),
            "risk_distribution": [
                {"label": RISK_LEVEL_LABELS[level], "value": risk_counts.get(level.value, 0)}
                for level in RiskLevel
            ],
            "approach_comparison": [
                {
                    "approach": approach,
                    "mean_probability": mean_by_approach.get(approach),
                    "high_risk_count": high_by_approach.get(approach, 0),
                }
                for approach in ("ML", "DL", "FUSION")
            ],
            "predictions_over_time": self.predictions.predictions_over_time(days=14),
            "recent_predictions": [
                {
                    "prediction_id": prediction.id,
                    "customer_id": prediction.customer_id,
                    "fusion_probability": prediction.fusion_probability,
                    "risk_level": prediction.risk_level,
                    "created_at": prediction.created_at,
                }
                for prediction in self.predictions.recent(limit=10)
            ],
            "ml_model": self._active_model_summary("ML"),
            "dl_model": self._active_model_summary("DL"),
            "fusion_model": self._active_model_summary("FUSION"),
        }

    def _predicted_churn_rate(self, total_predictions: int) -> float:
        if not total_predictions:
            return 0.0
        stmt = select(func.count(Prediction.id)).where(Prediction.predicted_class.is_(True))
        positives = int(self.db.execute(stmt).scalar_one() or 0)
        labelled = int(
            self.db.execute(
                select(func.count(Prediction.id)).where(Prediction.predicted_class.isnot(None))
            ).scalar_one()
            or 0
        )
        if not labelled:
            return 0.0
        return round(positives / labelled, 4)

    def _active_model_summary(self, model_type: str) -> dict[str, Any] | None:
        record = self.models.get_active(model_type)
        if record is None:
            return None
        return {
            "id": record.id,
            "name": record.name,
            "algorithm": record.algorithm,
            "version": record.version,
            "status": record.status,
            "metrics": record.metrics,
            "created_at": record.created_at,
        }

    # ------------------------------------------------------------------
    # Tableau de bord administrateur
    # ------------------------------------------------------------------
    def admin_dashboard(self) -> dict[str, Any]:
        users_by_role = self.users.count_by_role()
        datasets_by_type = self.datasets.count_by_type()
        models_by_type = self.models.count_by_type()

        return {
            "total_users": self.users.count(),
            "active_users": self.users.count(active_only=True),
            "users_by_role": [
                {"label": ROLE_LABELS.get(Role(role), role), "value": count}
                for role, count in users_by_role.items()
                if role in {member.value for member in Role}
            ],
            "total_datasets": self.datasets.count(),
            "datasets_by_type": [
                {"label": "Données structurées" if key == "TABULAR" else "Données textuelles", "value": value}
                for key, value in datasets_by_type.items()
            ],
            "total_models": self.models.count(trained_only=False),
            "models_by_type": [
                {"label": APPROACH_LABELS.get(key, key), "value": value}
                for key, value in models_by_type.items()
            ],
            "total_predictions": self.predictions.count(),
            "recent_audit_logs": [
                {
                    "id": entry.id,
                    "user_id": entry.user_id,
                    "action": entry.action,
                    "description": entry.description,
                    "created_at": entry.created_at,
                }
                for entry in self.audit.recent(limit=20)
            ],
        }

    # ------------------------------------------------------------------
    # Tableau de bord client
    # ------------------------------------------------------------------
    def client_dashboard(self, user: User) -> dict[str, Any]:
        customer = self.customers.get_by_user_id(user.id)
        if customer is None:
            return {
                "full_name": user.full_name,
                "email": user.email,
                "customer_id": None,
                "subscription": None,
                "text_count": 0,
                "recent_texts": [],
            }

        texts = self.customers.list_texts(customer.customer_id)
        return {
            "full_name": user.full_name,
            "email": user.email,
            "customer_id": customer.customer_id,
            "subscription": self._subscription_summary(customer),
            "text_count": len(texts),
            "recent_texts": [
                {
                    "id": text.id,
                    "text_content": text.text_content,
                    "text_type": text.text_type,
                    "created_at": text.created_at,
                }
                for text in texts[:10]
            ],
        }

    @staticmethod
    def _subscription_summary(customer) -> dict[str, Any]:
        """Informations d'abonnement exposables au client (aucun score de risque)."""
        return {
            "contrat": customer.contract_type,
            "moyen_de_paiement": customer.payment_method,
            "service_internet": customer.internet_service,
            "anciennete_mois": customer.tenure,
            "facture_mensuelle": customer.monthly_charges,
            "facture_totale": customer.total_charges,
            "nombre_de_reclamations": customer.number_of_complaints,
        }
