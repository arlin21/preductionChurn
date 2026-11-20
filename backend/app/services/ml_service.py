"""Service Machine Learning : entraînement, registre et prédiction ML."""

from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy.orm import Session

from app.core.constants import ML_ALGORITHM_LABELS, ML_ALGORITHMS, ModelStatus, ModelType
from app.core.errors import ModelNotAvailableError, ValidationError
from app.core.logging import get_logger
from app.ml.dataset import customers_to_dataframe
from app.ml.predictor import MLPredictor
from app.ml.training import train_ml_model
from app.models.model_registry import ModelRegistry
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.model_repository import ModelRepository
from app.schemas.model import TrainRequest
from app.services.audit_service import AuditService

logger = get_logger(__name__)


class MLService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.models = ModelRepository(db)
        self.customers = CustomerRepository(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Entraînement
    # ------------------------------------------------------------------
    def train(self, payload: TrainRequest, actor: User | None = None, progress=None) -> dict[str, Any]:
        """Entraîne un ou plusieurs modèles ML et enregistre les résultats."""
        algorithms = ML_ALGORITHMS if payload.train_all_algorithms else [payload.algorithm or "logistic_regression"]
        unknown = [algorithm for algorithm in algorithms if algorithm not in ML_ALGORITHMS]
        if unknown:
            raise ValidationError(
                f"Algorithme(s) ML inconnu(s) : {', '.join(unknown)}. "
                f"Valeurs acceptées : {', '.join(ML_ALGORITHMS)}."
            )

        if progress:
            progress(5, "Chargement des données structurées…")

        customers = list(self.customers.get_many_by_customer_ids(self.customers.all_customer_ids()))
        frame = customers_to_dataframe(customers)
        labeled = frame["churn_label"].notna().sum() if not frame.empty else 0
        if labeled < 20:
            raise ValidationError(
                f"Données insuffisantes pour entraîner le modèle ML : {labeled} client(s) étiqueté(s). "
                "Au moins 20 clients avec une étiquette de désabonnement sont nécessaires."
            )

        results: list[dict[str, Any]] = []
        total = len(algorithms)

        for index, algorithm in enumerate(algorithms):
            if progress:
                progress(
                    int(10 + 70 * index / max(total, 1)),
                    f"Entraînement du modèle ML « {ML_ALGORITHM_LABELS.get(algorithm, algorithm)} »…",
                )
            version = self.models.next_version(ModelType.ML.value, algorithm)
            result = train_ml_model(
                frame,
                algorithm=algorithm,
                version=version,
                test_size=payload.test_size,
                validation_size=payload.validation_size,
                random_state=payload.random_state,
                hyperparameters=payload.hyperparameters if not payload.train_all_algorithms else {},
            )
            record = self.models.create(
                name=f"ML — {ML_ALGORITHM_LABELS.get(algorithm, algorithm)} ({version})",
                model_type=ModelType.ML.value,
                algorithm=algorithm,
                version=version,
                status=ModelStatus.TRAINED.value,
                trained_by=actor.id if actor else None,
                hyperparameters=result.hyperparameters,
                feature_columns={
                    "feature_columns": list(result.feature_names),
                    "raw_features": list(frame.columns),
                },
                model_path=result.model_path,
                notes=(
                    "Modèle entraîné sur les données structurées uniquement. "
                    "Prétraitement ajusté sur le jeu d'entraînement."
                ),
            )
            self.models.update(
                record,
                metrics=result.metrics,
                training_time=result.training_time,
                inference_time=result.inference_time,
                memory_usage=result.memory_usage,
                model_size_bytes=result.model_size_bytes,
            )
            results.append(
                {
                    "model_id": record.id,
                    "algorithm": algorithm,
                    "version": version,
                    "metrics": result.metrics,
                    "training_time": result.training_time,
                    "inference_time": result.inference_time,
                    "memory_usage": result.memory_usage,
                    "model_size_bytes": result.model_size_bytes,
                    "hyperparameters": result.hyperparameters,
                    "preprocessing": result.preprocessing_report,
                    "split_sizes": {
                        "train": len(result.customer_ids["train"]),
                        "validation": len(result.customer_ids["validation"]),
                        "test": len(result.customer_ids["test"]),
                    },
                }
            )

        best = self._select_best(results)
        best_record = self.models.get_by_id(best["model_id"])
        if best_record is not None:
            self.models.activate(best_record)

        self.audit.log(
            actor.id if actor else None,
            "ML_TRAINED",
            f"Entraînement ML : {len(results)} modèle(s), meilleur = {best['algorithm']} "
            f"(F1={best['metrics'].get('f1_score')}).",
        )
        self.db.commit()

        if progress:
            progress(100, "Entraînement ML terminé")

        return {
            "models": results,
            "best_model_id": best["model_id"],
            "best_algorithm": best["algorithm"],
            "trained_count": len(results),
        }

    @staticmethod
    def _select_best(results: list[dict[str, Any]]) -> dict[str, Any]:
        """Sélectionne le meilleur modèle sur la base des résultats expérimentaux."""
        return max(
            results,
            key=lambda item: (
                item["metrics"].get("f1_score") or 0.0,
                item["metrics"].get("roc_auc") or 0.0,
                -(item["training_time"] or 0.0),
            ),
        )

    # ------------------------------------------------------------------
    # Consultation
    # ------------------------------------------------------------------
    def list_models(self, page: int, page_size: int) -> tuple[Sequence[ModelRegistry], int]:
        return self.models.list_models(
            skip=(page - 1) * page_size, limit=page_size, model_type=ModelType.ML.value
        )

    def get_active_model(self, model_id: int | None = None) -> ModelRegistry:
        if model_id is not None:
            record = self.models.get_by_id(model_id)
            if record is None or record.model_type != ModelType.ML.value:
                raise ModelNotAvailableError(f"Modèle ML {model_id} introuvable.")
            return record
        record = self.models.get_active(ModelType.ML.value)
        if record is None:
            raise ModelNotAvailableError(
                "Aucun modèle ML actif. Entraînez d'abord un modèle ML."
            )
        return record

    def load_predictor(self, model_id: int | None = None) -> tuple[MLPredictor, ModelRegistry]:
        record = self.get_active_model(model_id)
        try:
            return MLPredictor.from_model_record(record), record
        except FileNotFoundError as exc:
            raise ModelNotAvailableError(str(exc)) from exc

    # ------------------------------------------------------------------
    # Prédiction
    # ------------------------------------------------------------------
    def predict_probabilities(
        self, customer_ids: Sequence[str] | None = None, model_id: int | None = None
    ) -> tuple[dict[str, float], ModelRegistry, float]:
        predictor, record = self.load_predictor(model_id)
        customers = self._resolve_customers(customer_ids)
        frame = customers_to_dataframe(customers)
        if frame.empty:
            return {}, record, 0.0

        from app.core.resources import measure_resources

        resources: dict[str, Any] = {}
        with measure_resources() as resources:
            probabilities = predictor.predict_dataframe(frame)

        results = {
            str(customer_id): float(probability)
            for customer_id, probability in zip(frame["customer_id"].tolist(), probabilities)
        }
        return results, record, float(resources.get("duration_seconds", 0.0))

    def _resolve_customers(self, customer_ids: Sequence[str] | None):
        if customer_ids:
            return list(self.customers.get_many_by_customer_ids(customer_ids))
        return list(self.customers.get_many_by_customer_ids(self.customers.all_customer_ids()))
