"""Table ``models_registry`` : registre versionné des modèles entraînés."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ModelRegistry(Base):
    __tablename__ = "models_registry"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # ML | DL | FUSION
    model_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # Algorithme précis : logistic_regression, random_forest, xgboost, bilstm, transformer, weighted, stacking…
    algorithm: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)

    metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    hyperparameters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    feature_columns: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    training_time: Mapped[float | None] = mapped_column(Float, nullable=True)  # secondes
    inference_time: Mapped[float | None] = mapped_column(Float, nullable=True)  # secondes / lot
    memory_usage: Mapped[float | None] = mapped_column(Float, nullable=True)  # Mo
    model_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    model_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # TRAINING | TRAINED | ACTIVE | FAILED | ARCHIVED
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="TRAINING", index=True)

    trained_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    def __repr__(self) -> str:  # pragma: no cover - utilitaire
        return f"<ModelRegistry id={self.id} type={self.model_type} algo={self.algorithm} v={self.version}>"
