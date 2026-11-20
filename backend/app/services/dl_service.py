"""Service Deep Learning : entraînement, registre et prédiction DL."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Sequence

from sqlalchemy.orm import Session

from app.core.constants import ModelStatus, ModelType
from app.core.errors import ModelNotAvailableError, ValidationError
from app.core.logging import get_logger
from app.models.model_registry import ModelRegistry
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.model_repository import ModelRepository
from app.schemas.model import TrainRequest
from app.services.audit_service import AuditService

logger = get_logger(__name__)

DL_ALGORITHM = "bilstm"
DL_ALGORITHM_LABEL = "BiLSTM (attention)"
MAX_DOCUMENT_TOKENS = 200


def require_torch() -> None:
    """Vérifie que PyTorch est disponible avant toute opération DL."""
    try:
        import torch  # noqa: F401
    except ImportError as exc:  # pragma: no cover - dépend de l'environnement
        raise ModelNotAvailableError(
            "PyTorch n'est pas installé : le module de Deep Learning est indisponible. "
            "Installez les dépendances du backend (pip install -r requirements.txt)."
        ) from exc


class DLService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.models = ModelRepository(db)
        self.customers = CustomerRepository(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Préparation des textes
    # ------------------------------------------------------------------
    def text_records(self) -> list[tuple[str, str, int | None]]:
        """Regroupe les textes par client (ordre chronologique) et joint les étiquettes."""
        from app.dl.text_cleaning import texts_to_document

        texts = self.customers.all_texts_with_customer()
        grouped: dict[str, list[Any]] = {}
        for text in texts:
            grouped.setdefault(text.customer_id, []).append(text)
        if not grouped:
            return []

        customers = {
            customer.customer_id: customer
            for customer in self.customers.get_many_by_customer_ids(grouped.keys())
        }

        records: list[tuple[str, str, int | None]] = []
        for customer_id, items in grouped.items():
            ordered = sorted(items, key=self._chronological_key)
            document = texts_to_document(
                [(item.text_content, item.text_type) for item in ordered],
                max_tokens=MAX_DOCUMENT_TOKENS,
            )
            if not document.strip():
                continue
            customer = customers.get(customer_id)
            label = None if customer is None or customer.churn_label is None else int(customer.churn_label)
            records.append((customer_id, document, label))
        return records

    @staticmethod
    def _chronological_key(item: Any) -> tuple[int, datetime, int]:
        created = getattr(item, "created_at", None)
        if created is None:
            return (1, datetime.min.replace(tzinfo=timezone.utc), getattr(item, "id", 0))
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return (0, created, getattr(item, "id", 0))

    def documents_for_customers(self, customer_ids: Sequence[str]) -> dict[str, str]:
        """Construit les documents textuels pour une liste de clients."""
        from app.dl.text_cleaning import texts_to_document

        wanted = set(customer_ids)
        grouped: dict[str, list[Any]] = {}
        for text in self.customers.all_texts_with_customer():
            if text.customer_id in wanted:
                grouped.setdefault(text.customer_id, []).append(text)

        documents: dict[str, str] = {}
        for customer_id, items in grouped.items():
            ordered = sorted(items, key=self._chronological_key)
            document = texts_to_document(
                [(item.text_content, item.text_type) for item in ordered],
                max_tokens=MAX_DOCUMENT_TOKENS,
            )
            if document.strip():
                documents[customer_id] = document
        return documents

    # ------------------------------------------------------------------
    # Entraînement
    # ------------------------------------------------------------------
    def train(self, payload: TrainRequest, actor: User | None = None, progress=None) -> dict[str, Any]:
        require_torch()
        from app.dl.training import train_dl_model

        if progress:
            progress(5, "Regroupement des textes clients…")

        records = self.text_records()
        labeled = [record for record in records if record[2] is not None]
        if len(labeled) < 20:
            raise ValidationError(
                f"Données textuelles étiquetées insuffisantes : {len(labeled)} client(s). "
                "Importez un fichier textuel associé à des clients disposant d'une étiquette "
                "de désabonnement (minimum 20)."
            )

        if payload.algorithm and payload.algorithm not in (DL_ALGORITHM, "auto"):
            raise ValidationError(
                f"Architecture DL inconnue : {payload.algorithm}. Valeurs acceptées : "
                f"{DL_ALGORITHM}, auto."
            )

        version = self.models.next_version(ModelType.DL.value, DL_ALGORITHM)

        if progress:
            progress(20, f"Entraînement du modèle DL « {DL_ALGORITHM_LABEL} »…")

        result = train_dl_model(
            records,
            algorithm=DL_ALGORITHM,
            version=version,
            test_size=payload.test_size,
            validation_size=payload.validation_size,
            random_state=payload.random_state,
            hyperparameters=payload.hyperparameters,
        )

        record = self.models.create(
            name=f"DL — {DL_ALGORITHM_LABEL} ({version})",
            model_type=ModelType.DL.value,
            algorithm=DL_ALGORITHM,
            version=version,
            status=ModelStatus.TRAINED.value,
            trained_by=actor.id if actor else None,
            hyperparameters=result.hyperparameters,
            feature_columns={"text_summary": result.text_summary},
            model_path=result.model_path,
            notes=(
                "Modèle BiLSTM entraîné sur les textes clients regroupés par client. "
                "Vocabulaire appris sur le jeu d'entraînement uniquement."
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
        self.models.activate(record)

        self.audit.log(
            actor.id if actor else None,
            "DL_TRAINED",
            f"Entraînement DL BiLSTM : F1={result.metrics.get('f1_score')}, "
            f"temps={result.training_time:.2f}s.",
        )
        self.db.commit()

        if progress:
            progress(100, "Entraînement DL terminé")

        return {
            "model_id": record.id,
            "algorithm": DL_ALGORITHM,
            "version": version,
            "metrics": result.metrics,
            "training_time": result.training_time,
            "inference_time": result.inference_time,
            "memory_usage": result.memory_usage,
            "model_size_bytes": result.model_size_bytes,
            "hyperparameters": result.hyperparameters,
            "text_summary": result.text_summary,
            "history": result.history,
            "split_sizes": {
                "train": len(result.customer_ids["train"]),
                "validation": len(result.customer_ids["validation"]),
                "test": len(result.customer_ids["test"]),
            },
        }

    # ------------------------------------------------------------------
    # Consultation et prédiction
    # ------------------------------------------------------------------
    def list_models(self, page: int, page_size: int) -> tuple[Sequence[ModelRegistry], int]:
        return self.models.list_models(
            skip=(page - 1) * page_size, limit=page_size, model_type=ModelType.DL.value
        )

    def get_active_model(self, model_id: int | None = None) -> ModelRegistry:
        if model_id is not None:
            record = self.models.get_by_id(model_id)
            if record is None or record.model_type != ModelType.DL.value:
                raise ModelNotAvailableError(f"Modèle DL {model_id} introuvable.")
            return record
        record = self.models.get_active(ModelType.DL.value)
        if record is None:
            raise ModelNotAvailableError(
                "Aucun modèle DL actif. Entraînez d'abord un modèle DL."
            )
        return record

    def load_predictor(self, model_id: int | None = None):
        require_torch()
        from app.dl.predictor import DLPredictor

        record = self.get_active_model(model_id)
        try:
            return DLPredictor.from_model_record(record), record
        except FileNotFoundError as exc:
            raise ModelNotAvailableError(str(exc)) from exc

    def predict_probabilities(
        self, customer_ids: Sequence[str] | None = None, model_id: int | None = None
    ) -> tuple[dict[str, float], ModelRegistry, float]:
        """Prédit les probabilités pour les clients disposant de textes."""
        predictor, record = self.load_predictor(model_id)

        if customer_ids:
            documents = self.documents_for_customers(list(customer_ids))
        else:
            documents = {
                customer_id: document
                for customer_id, document, _ in self.text_records()
            }

        if not documents:
            return {}, record, 0.0
        probabilities, duration = predictor.predict_with_timing(documents)
        return probabilities, record, duration
