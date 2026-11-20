"""Service d'évaluation comparative (ML, DL, fusion) et des coûts."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.constants import ModelType
from app.core.errors import AppError
from app.core.logging import get_logger
from app.dl.artifacts import load_artifact as load_dl_artifact
from app.evaluation.comparison import build_cost_rows, evaluate_common_population
from app.fusion.artifacts import load_artifact as load_fusion_artifact
from app.ml.artifacts import load_artifact as load_ml_artifact
from app.models.model_registry import ModelRegistry
from app.repositories.customer_repository import CustomerRepository
from app.repositories.model_repository import ModelRepository

logger = get_logger(__name__)

APPROACH_LABELS = {"ML": "Machine Learning", "DL": "Deep Learning", "FUSION": "Fusion ML + DL"}


class EvaluationService:
    """Recalcule les métriques des trois approches sur une population commune."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.models = ModelRepository(db)
        self.customers = CustomerRepository(db)

    # ------------------------------------------------------------------
    # Chargement des artefacts
    # ------------------------------------------------------------------
    def _resolve_record(self, model_type: str, model_id: int | None) -> ModelRegistry | None:
        if model_id is not None:
            record = self.models.get_by_id(model_id)
            if record is None or record.model_type != model_type:
                return None
            return record
        return self.models.get_active(model_type)

    def _record_summary(self, record: ModelRegistry) -> dict[str, Any]:
        return {
            "id": record.id,
            "algorithm": record.algorithm,
            "version": record.version,
            "training_time": record.training_time,
            "inference_time": record.inference_time,
            "memory_usage": record.memory_usage,
            "model_size_bytes": record.model_size_bytes,
        }

    def _load(self, loader, record: ModelRegistry | None, label: str) -> dict[str, Any] | None:
        if record is None or not record.model_path:
            return None
        try:
            artifact = loader(record.model_path)
        except (FileNotFoundError, OSError, AppError) as exc:  # artefact absent/illisible
            logger.warning("Artefact %s indisponible : %s", label, exc)
            return None
        artifact["_record"] = self._record_summary(record)
        return artifact

    def _labels(self) -> dict[str, int]:
        labels: dict[str, int] = {}
        for customer in self.customers.get_many_by_customer_ids(self.customers.all_customer_ids()):
            if customer.churn_label is not None:
                labels[customer.customer_id] = int(customer.churn_label)
        return labels

    # ------------------------------------------------------------------
    # Comparaison
    # ------------------------------------------------------------------
    def comparison(
        self,
        ml_model_id: int | None = None,
        dl_model_id: int | None = None,
        fusion_model_id: int | None = None,
    ) -> dict[str, Any]:
        ml_record = self._resolve_record(ModelType.ML.value, ml_model_id)
        dl_record = self._resolve_record(ModelType.DL.value, dl_model_id)
        fusion_record = self._resolve_record(ModelType.FUSION.value, fusion_model_id)

        ml_artifact = self._load(load_ml_artifact, ml_record, "ML")
        dl_artifact = self._load(load_dl_artifact, dl_record, "DL")
        fusion_artifact = self._load(load_fusion_artifact, fusion_record, "FUSION")

        report = evaluate_common_population(ml_artifact, dl_artifact, fusion_artifact, self._labels())

        comparison = [
            {
                **row,
                "approach_label": APPROACH_LABELS.get(row.get("approach", ""), row.get("approach")),
            }
            for row in report.get("comparison", [])
        ]
        report["comparison"] = comparison
        report["approach_labels"] = APPROACH_LABELS
        return report

    # ------------------------------------------------------------------
    # Coûts
    # ------------------------------------------------------------------
    def costs(self) -> dict[str, Any]:
        """Coûts comparés (temps d'entraînement, inférence, mémoire, taille)."""
        records: list[dict[str, Any]] = []
        models, _ = self.models.list_models(skip=0, limit=200)
        for record in models:
            if record.status not in ("TRAINED", "ACTIVE", "ARCHIVED"):
                continue
            records.append(
                {
                    "id": record.id,
                    "approach": record.model_type,
                    "model_type": record.model_type,
                    "algorithm": record.algorithm,
                    "version": record.version,
                    "training_time": record.training_time,
                    "inference_time": record.inference_time,
                    "memory_usage": record.memory_usage,
                    "model_size_bytes": record.model_size_bytes,
                }
            )

        rows = build_cost_rows(records)

        # Agrégation par approche (moyenne des coûts) pour la vue synthétique.
        summary: dict[str, Any] = {}
        for approach in ("ML", "DL", "FUSION"):
            subset = [row for row in rows if row["approach"] == approach]
            if not subset:
                summary[approach] = {"count": 0}
                continue

            def _mean(key: str) -> float | None:
                values = [row[key] for row in subset if row.get(key) is not None]
                return round(sum(values) / len(values), 6) if values else None

            summary[approach] = {
                "count": len(subset),
                "label": APPROACH_LABELS.get(approach, approach),
                "mean_training_time": _mean("training_time"),
                "mean_inference_time": _mean("inference_time"),
                "mean_memory_usage": _mean("memory_usage"),
                "mean_model_size_bytes": _mean("model_size_bytes"),
            }
        return {"rows": rows, "summary": summary}
