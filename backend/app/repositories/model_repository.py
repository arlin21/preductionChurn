"""Accès au registre des modèles."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.model_registry import ModelRegistry


class ModelRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, model_id: int) -> Optional[ModelRegistry]:
        return self.db.get(ModelRegistry, model_id)

    def list_models(
        self,
        skip: int = 0,
        limit: int = 50,
        model_type: str | None = None,
        status: str | None = None,
    ) -> tuple[Sequence[ModelRegistry], int]:
        stmt = select(ModelRegistry)
        count_stmt = select(func.count(ModelRegistry.id))
        if model_type:
            stmt = stmt.where(ModelRegistry.model_type == model_type)
            count_stmt = count_stmt.where(ModelRegistry.model_type == model_type)
        if status:
            stmt = stmt.where(ModelRegistry.status == status)
            count_stmt = count_stmt.where(ModelRegistry.status == status)
        stmt = stmt.order_by(ModelRegistry.created_at.desc()).offset(skip).limit(limit)
        models = self.db.execute(stmt).scalars().all()
        total = self.db.execute(count_stmt).scalar_one()
        return models, total

    def get_active(self, model_type: str, algorithm: str | None = None) -> Optional[ModelRegistry]:
        stmt = select(ModelRegistry).where(ModelRegistry.model_type == model_type)
        stmt = stmt.where(ModelRegistry.status == "ACTIVE")
        if algorithm:
            stmt = stmt.where(ModelRegistry.algorithm == algorithm)
        stmt = stmt.order_by(ModelRegistry.created_at.desc())
        return self.db.execute(stmt).scalars().first()

    def create(
        self,
        name: str,
        model_type: str,
        algorithm: str,
        version: str,
        status: str = "TRAINING",
        trained_by: int | None = None,
        hyperparameters: dict | None = None,
        feature_columns: dict | None = None,
        model_path: str | None = None,
        notes: str | None = None,
    ) -> ModelRegistry:
        model = ModelRegistry(
            name=name,
            model_type=model_type,
            algorithm=algorithm,
            version=version,
            status=status,
            trained_by=trained_by,
            hyperparameters=hyperparameters,
            feature_columns=feature_columns,
            model_path=model_path,
            notes=notes,
        )
        self.db.add(model)
        self.db.flush()
        return model

    def update(self, model: ModelRegistry, **fields: object) -> ModelRegistry:
        for key, value in fields.items():
            if hasattr(model, key):
                setattr(model, key, value)
        self.db.flush()
        return model

    def activate(self, model: ModelRegistry) -> ModelRegistry:
        """Active un modèle et archive les autres modèles actifs du même type/algorithm."""
        stmt = select(ModelRegistry).where(
            ModelRegistry.model_type == model.model_type,
            ModelRegistry.status == "ACTIVE",
        )
        for other in self.db.execute(stmt).scalars().all():
            if other.id != model.id:
                other.status = "ARCHIVED"
        model.status = "ACTIVE"
        self.db.flush()
        return model

    def count_by_type(self) -> dict[str, int]:
        stmt = select(ModelRegistry.model_type, func.count(ModelRegistry.id)).group_by(
            ModelRegistry.model_type
        )
        return {mtype: count for mtype, count in self.db.execute(stmt).all()}

    def count(self, trained_only: bool = True) -> int:
        stmt = select(func.count(ModelRegistry.id))
        if trained_only:
            stmt = stmt.where(ModelRegistry.status.in_(["TRAINED", "ACTIVE", "ARCHIVED"]))
        return self.db.execute(stmt).scalar_one()

    def next_version(self, model_type: str, algorithm: str) -> str:
        """Calcule la version suivante (v1, v2, …) pour un type/algorithme donné."""
        stmt = select(func.count(ModelRegistry.id)).where(
            ModelRegistry.model_type == model_type,
            ModelRegistry.algorithm == algorithm,
        )
        count = self.db.execute(stmt).scalar_one()
        return f"v{count + 1}"

    def delete(self, model: ModelRegistry) -> None:
        self.db.delete(model)
        self.db.flush()
