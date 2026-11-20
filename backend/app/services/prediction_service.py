"""Service de prédiction : orchestration ML, DL et fusion."""

from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy.orm import Session

from app.core.constants import ModelType, RiskLevel
from app.core.errors import ModelNotAvailableError, NotFoundError, ValidationError
from app.core.logging import get_logger
from app.core.scoring import (
    predicted_class_from_probability,
    risk_level_from_probability,
)
from app.models.prediction import Prediction
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.prediction_repository import PredictionRepository
from app.schemas.prediction import PredictBinaryRequest, PredictRequest
from app.services.audit_service import AuditService
from app.services.dl_service import DLService
from app.services.fusion_service import FusionService
from app.services.ml_service import MLService

logger = get_logger(__name__)


class PredictionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.predictions = PredictionRepository(db)
        self.customers = CustomerRepository(db)
        self.ml = MLService(db)
        self.dl = DLService(db)
        self.fusion = FusionService(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Prédiction ML seule
    # ------------------------------------------------------------------
    def predict_ml(self, payload: PredictBinaryRequest, actor: User | None = None) -> dict[str, Any]:
        probabilities, record, duration = self.ml.predict_probabilities(
            payload.customer_ids, payload.model_id
        )
        return self._persist_single_modality(
            probabilities, record, "ML", duration, payload.persist, actor
        )

    # ------------------------------------------------------------------
    # Prédiction DL seule
    # ------------------------------------------------------------------
    def predict_dl(self, payload: PredictBinaryRequest, actor: User | None = None) -> dict[str, Any]:
        probabilities, record, duration = self.dl.predict_probabilities(
            payload.customer_ids, payload.model_id
        )
        return self._persist_single_modality(
            probabilities, record, "DL", duration, payload.persist, actor
        )

    # ------------------------------------------------------------------
    # Prédiction fusionnée
    # ------------------------------------------------------------------
    def predict_fusion(self, payload: PredictRequest, actor: User | None = None) -> dict[str, Any]:
        ml_probabilities, ml_record, ml_duration = self.ml.predict_probabilities(
            payload.customer_ids, payload.ml_model_id
        )
        dl_probabilities, dl_record, dl_duration = self.dl.predict_probabilities(
            payload.customer_ids, payload.dl_model_id
        )
        fusion_model, fusion_record, _artifact = self.fusion.load_fusion(payload.fusion_model_id)

        outputs = fusion_model.fuse_many(ml_probabilities, dl_probabilities)
        customer_ids = [
            output.customer_id
            for output in outputs.values()
            if output.fusion_probability is not None
        ]
        if not customer_ids:
            raise ValidationError(
                "Aucun client à prédire : les clients sélectionnés ne disposent ni de données "
                "structurées ni de textes exploitables."
            )

        version = (
            f"ML:{ml_record.algorithm}_{ml_record.version}|"
            f"DL:{dl_record.algorithm}_{dl_record.version}|"
            f"FUSION:{fusion_record.algorithm}_{fusion_record.version}"
        )

        persisted: list[Prediction] = []
        fallbacks = 0
        for customer_id in customer_ids:
            output = outputs[customer_id]
            if output.has_fallback:
                fallbacks += 1
            risk_level = risk_level_from_probability(output.fusion_probability)
            prediction = self.predictions.create(
                customer_id=customer_id,
                ml_probability=output.ml_probability,
                dl_probability=output.dl_probability,
                fusion_probability=output.fusion_probability,
                predicted_class=predicted_class_from_probability(output.fusion_probability),
                risk_level=risk_level.value if risk_level else None,
                model_version=version,
                context={
                    "strategy": fusion_model.strategy,
                    "alpha": fusion_model.alpha,
                    "beta": fusion_model.beta,
                    "strategy_used": output.strategy_used,
                    "modalities": [
                        name
                        for name, value in (
                            ("ML", output.ml_probability),
                            ("DL", output.dl_probability),
                        )
                        if value is not None
                    ],
                },
            )
            persisted.append(prediction)

        self.audit.log(
            actor.id if actor else None,
            "PREDICTION_FUSION",
            f"{len(persisted)} prédiction(s) fusionnée(s) réalisée(s) "
            f"({fallbacks} avec repli sur une seule modalité).",
        )
        self.db.commit()

        return {
            "predictions": persisted,
            "count": len(persisted),
            "fallback_count": fallbacks,
            "strategy": fusion_model.strategy,
            "alpha": fusion_model.alpha,
            "beta": fusion_model.beta,
            "timings": {
                "ml_seconds": ml_duration,
                "dl_seconds": dl_duration,
            },
            "models": {
                "ml": {"id": ml_record.id, "algorithm": ml_record.algorithm, "version": ml_record.version},
                "dl": {"id": dl_record.id, "algorithm": dl_record.algorithm, "version": dl_record.version},
                "fusion": {
                    "id": fusion_record.id,
                    "algorithm": fusion_record.algorithm,
                    "version": fusion_record.version,
                },
            },
        }

    def _persist_single_modality(
        self,
        probabilities: dict[str, float],
        record: Any,
        modality: str,
        duration: float,
        persist: bool,
        actor: User | None,
    ) -> dict[str, Any]:
        if not probabilities:
            raise ValidationError(
                f"Aucune prédiction {modality} n'a pu être calculée : aucun client exploitable."
            )

        rows: list[Prediction] = []
        version = f"{modality}:{record.algorithm}_{record.version}"

        for customer_id, probability in probabilities.items():
            # Un client peut ne pas exister en base si l'identifiant est erroné.
            if self.customers.get_by_customer_id(customer_id) is None:
                continue
            risk_level = risk_level_from_probability(probability)
            if not persist:
                rows.append(
                    Prediction(
                        customer_id=customer_id,
                        ml_probability=probability if modality == "ML" else None,
                        dl_probability=probability if modality == "DL" else None,
                        fusion_probability=None,
                        predicted_class=predicted_class_from_probability(probability),
                        risk_level=risk_level.value if risk_level else None,
                        model_version=version,
                        context={"strategy_used": modality.lower()},
                    )
                )
                continue
            rows.append(
                self.predictions.create(
                    customer_id=customer_id,
                    ml_probability=probability if modality == "ML" else None,
                    dl_probability=probability if modality == "DL" else None,
                    predicted_class=predicted_class_from_probability(probability),
                    risk_level=risk_level.value if risk_level else None,
                    model_version=version,
                    context={"strategy_used": modality.lower()},
                )
            )

        if persist:
            self.audit.log(
                actor.id if actor else None,
                f"PREDICTION_{modality}",
                f"{len(rows)} prédiction(s) {modality} réalisée(s).",
            )
            self.db.commit()

        return {
            "predictions": rows,
            "count": len(rows),
            "modality": modality,
            "duration_seconds": duration,
            "model": {"id": record.id, "algorithm": record.algorithm, "version": record.version},
        }

    # ------------------------------------------------------------------
    # Consultation
    # ------------------------------------------------------------------
    def list_predictions(
        self,
        page: int,
        page_size: int,
        risk_level: str | None,
        search: str | None,
        order_by: str,
    ) -> tuple[Sequence[Prediction], int]:
        return self.predictions.list_predictions(
            skip=(page - 1) * page_size,
            limit=page_size,
            risk_level=risk_level,
            search=search,
            order_by=order_by,
        )

    def get_prediction(self, prediction_id: int) -> Prediction:
        prediction = self.predictions.get_by_id(prediction_id)
        if prediction is None:
            raise NotFoundError(f"Prédiction {prediction_id} introuvable.")
        return prediction

    def get_prediction_detail(self, prediction_id: int) -> dict[str, Any]:
        prediction = self.predictions.get_with_customer(prediction_id)
        if prediction is None:
            raise NotFoundError(f"Prédiction {prediction_id} introuvable.")
        customer = self.customers.get_by_customer_id(prediction.customer_id)
        modalities = [
            name
            for name, value in (
                ("ML", prediction.ml_probability),
                ("DL", prediction.dl_probability),
                ("FUSION", prediction.fusion_probability),
            )
            if value is not None
        ]
        return {
            "prediction": prediction,
            "customer": customer,
            "available_modalities": modalities,
            "explanation_count": len(prediction.explanations or []),
        }

    def list_for_customer(self, customer_id: str, limit: int = 20) -> Sequence[Prediction]:
        return self.predictions.list_for_customer(customer_id, limit=limit)

    def risk_customers(
        self,
        page: int,
        page_size: int,
        risk_level: str | None,
        search: str | None,
        order_by: str,
    ) -> tuple[list[dict[str, Any]], int]:
        """Liste paginée des clients à risque (une ligne par dernière prédiction)."""
        predictions, total = self.predictions.list_predictions(
            skip=(page - 1) * page_size,
            limit=page_size,
            risk_level=risk_level,
            search=search,
            order_by=order_by,
        )
        customer_ids = [prediction.customer_id for prediction in predictions]
        customers = {
            customer.customer_id: customer
            for customer in self.customers.get_many_by_customer_ids(customer_ids)
        }
        user_ids = [c.user_id for c in customers.values() if c.user_id]
        names: dict[int, str] = {}
        if user_ids:
            from app.models.user import User as UserModel

            for user in self.db.query(UserModel).filter(UserModel.id.in_(user_ids)).all():
                names[user.id] = user.full_name

        rows: list[dict[str, Any]] = []
        for prediction in predictions:
            customer = customers.get(prediction.customer_id)
            full_name = None
            if customer is not None and customer.user_id:
                full_name = names.get(customer.user_id)
            rows.append(
                {
                    "prediction_id": prediction.id,
                    "customer_id": prediction.customer_id,
                    "full_name": full_name,
                    "ml_probability": prediction.ml_probability,
                    "dl_probability": prediction.dl_probability,
                    "fusion_probability": prediction.fusion_probability,
                    "predicted_class": prediction.predicted_class,
                    "risk_level": prediction.risk_level,
                    "model_version": prediction.model_version,
                    "created_at": prediction.created_at,
                }
            )
        return rows, total

    def available_risk_levels(self) -> list[str]:
        return [level.value for level in RiskLevel]

    def delete_all_predictions(self, actor: User | None = None) -> int:
        deleted = self.predictions.delete_all()
        self.audit.log(
            actor.id if actor else None,
            "PREDICTIONS_DELETED",
            f"Suppression de {deleted} prédiction(s).",
        )
        self.db.commit()
        return deleted
