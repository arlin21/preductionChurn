"""Service de fusion : entraînement et chargement des modèles combinés."""

from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy.orm import Session

from app.core.constants import ModelStatus, ModelType
from app.core.errors import ModelNotAvailableError, ValidationError
from app.core.logging import get_logger
from app.dl.artifacts import load_artifact as load_dl_artifact
from app.fusion.artifacts import load_artifact
from app.fusion.model import FusionModel
from app.fusion.training import train_fusion_model
from app.ml.artifacts import load_artifact as load_ml_artifact
from app.models.model_registry import ModelRegistry
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.model_repository import ModelRepository
from app.schemas.model import TrainFusionRequest
from app.services.audit_service import AuditService

logger = get_logger(__name__)

STRATEGY_LABELS = {"weighted": "Fusion pondérée", "stacking": "Stacking"}


class FusionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.models = ModelRepository(db)
        self.customers = CustomerRepository(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Entraînement
    # ------------------------------------------------------------------
    def train(
        self, payload: TrainFusionRequest, actor: User | None = None, progress=None
    ) -> dict[str, Any]:
        if payload.strategy not in ("weighted", "stacking"):
            raise ValidationError(
                "Stratégie de fusion invalide : valeurs acceptées « weighted » ou « stacking »."
            )

        if progress:
            progress(10, "Chargement du modèle ML…")

        ml_record = self._resolve_base_model(ModelType.ML.value, payload.ml_model_id, "ML")
        ml_artifact = load_ml_artifact(ml_record.model_path)
        ml_artifact["_record"] = self._record_summary(ml_record)

        if progress:
            progress(30, "Chargement du modèle DL…")

        dl_record = self._resolve_base_model(ModelType.DL.value, payload.dl_model_id, "DL")
        dl_artifact = load_dl_artifact(dl_record.model_path)
        dl_artifact["_record"] = self._record_summary(dl_record)

        if progress:
            progress(50, "Préparation des étiquettes et de la population commune…")

        labels: dict[str, int] = {}
        for customer in self.customers.get_many_by_customer_ids(self.customers.all_customer_ids()):
            if customer.churn_label is not None:
                labels[customer.customer_id] = int(customer.churn_label)

        version = self.models.next_version(ModelType.FUSION.value, payload.strategy)

        if progress:
            progress(60, f"Entraînement de la fusion « {STRATEGY_LABELS[payload.strategy]} »…")

        result = train_fusion_model(
            ml_artifact,
            dl_artifact,
            labels,
            strategy=payload.strategy,
            version=version,
            alpha=payload.alpha,
            beta=payload.beta,
            random_state=payload.random_state,
            ml_model_id=ml_record.id,
            dl_model_id=dl_record.id,
            ml_artifact_path=ml_record.model_path,
            dl_artifact_path=dl_record.model_path,
        )

        hyperparameters: dict[str, Any] = {
            **result.hyperparameters,
            "alpha": result.alpha,
            "beta": result.beta,
            "ml_model_id": ml_record.id,
            "dl_model_id": dl_record.id,
        }
        if result.coefficients:
            hyperparameters["meta_coefficients"] = result.coefficients

        record = self.models.create(
            name=f"FUSION — {STRATEGY_LABELS[payload.strategy]} ({version})",
            model_type=ModelType.FUSION.value,
            algorithm=payload.strategy,
            version=version,
            status=ModelStatus.TRAINED.value,
            trained_by=actor.id if actor else None,
            hyperparameters=hyperparameters,
            feature_columns={
                "base_models": {"ml": ml_record.id, "dl": dl_record.id},
                "common_population": result.common_sizes,
            },
            model_path=result.model_path,
            notes="Fusion évaluée sur la population commune aux deux modalités.",
        )
        self.models.update(
            record,
            metrics={
                **result.metrics,
                "common_sizes": result.common_sizes,
                "limitations": result.limitations,
                "alpha_grid": result.alpha_grid,
                "coefficients": result.coefficients,
            },
            training_time=result.training_time,
            inference_time=result.inference_time,
            memory_usage=result.memory_usage,
            model_size_bytes=result.model_size_bytes,
        )
        self.models.activate(record)

        self.audit.log(
            actor.id if actor else None,
            "FUSION_TRAINED",
            f"Fusion « {payload.strategy} » entraînée : alpha={result.alpha:.2f}, "
            f"F1={result.metrics.get('f1_score')}, population commune de test="
            f"{result.common_sizes.get('test')}.",
        )
        self.db.commit()

        if progress:
            progress(100, "Entraînement de la fusion terminé")

        return {
            "model_id": record.id,
            "strategy": payload.strategy,
            "version": version,
            "alpha": result.alpha,
            "beta": result.beta,
            "metrics": result.metrics,
            "training_time": result.training_time,
            "inference_time": result.inference_time,
            "memory_usage": result.memory_usage,
            "model_size_bytes": result.model_size_bytes,
            "common_sizes": result.common_sizes,
            "alpha_grid": result.alpha_grid,
            "coefficients": result.coefficients,
            "limitations": result.limitations,
            "base_models": {"ml": ml_record.id, "dl": dl_record.id},
        }

    def _resolve_base_model(self, model_type: str, model_id: int | None, label: str) -> ModelRegistry:
        if model_id is not None:
            record = self.models.get_by_id(model_id)
            if record is None or record.model_type != model_type:
                raise ModelNotAvailableError(f"Modèle {label} {model_id} introuvable.")
        else:
            record = self.models.get_active(model_type)
            if record is None:
                raise ModelNotAvailableError(
                    f"Aucun modèle {label} actif : entraînez d'abord un modèle {label}."
                )
        if not record.model_path:
            raise ModelNotAvailableError(f"Le modèle {label} #{record.id} n'a pas d'artefact.")
        return record

    @staticmethod
    def _record_summary(record: ModelRegistry) -> dict[str, Any]:
        return {
            "id": record.id,
            "algorithm": record.algorithm,
            "version": record.version,
            "training_time": record.training_time,
            "inference_time": record.inference_time,
            "memory_usage": record.memory_usage,
            "model_size_bytes": record.model_size_bytes,
        }

    # ------------------------------------------------------------------
    # Consultation
    # ------------------------------------------------------------------
    def list_models(self, page: int, page_size: int) -> tuple[Sequence[ModelRegistry], int]:
        return self.models.list_models(
            skip=(page - 1) * page_size, limit=page_size, model_type=ModelType.FUSION.value
        )

    def get_active_model(self, model_id: int | None = None) -> ModelRegistry:
        if model_id is not None:
            record = self.models.get_by_id(model_id)
            if record is None or record.model_type != ModelType.FUSION.value:
                raise ModelNotAvailableError(f"Modèle de fusion {model_id} introuvable.")
            return record
        record = self.models.get_active(ModelType.FUSION.value)
        if record is None:
            raise ModelNotAvailableError(
                "Aucun modèle de fusion actif. Entraînez d'abord un modèle de fusion."
            )
        return record

    def load_fusion(self, model_id: int | None = None) -> tuple[FusionModel, ModelRegistry, dict[str, Any]]:
        record = self.get_active_model(model_id)
        if not record.model_path:
            raise ModelNotAvailableError(
                f"Le modèle de fusion #{record.id} n'a pas d'artefact enregistré."
            )
        artifact = load_artifact(record.model_path)
        model = FusionModel(
            strategy=artifact.get("strategy", "weighted"),
            alpha=float(artifact.get("alpha", 0.5)),
            beta=float(artifact.get("beta", 0.5)),
            meta_model=artifact.get("meta_model"),
            threshold=float(artifact.get("threshold", 0.5)),
            metadata={
                "version": record.version,
                "common_sizes": artifact.get("common_train_ids") is not None,
                "coefficients": artifact.get("coefficients", {}),
            },
        )
        return model, record, artifact

    def has_active_model(self) -> bool:
        try:
            self.get_active_model()
            return True
        except ModelNotAvailableError:
            return False
