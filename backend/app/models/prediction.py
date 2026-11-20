"""Tables ``predictions`` et ``prediction_explanations``."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    ml_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    dl_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    fusion_probability: Mapped[float | None] = mapped_column(Float, nullable=True)

    predicted_class: Mapped[bool | None] = mapped_column(nullable=True)
    # LOW | MEDIUM | HIGH
    risk_level: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Métadonnées : présence des modalités, version de chaque modèle, stratégie de fusion.
    context: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    customer: Mapped["Customer"] = relationship(  # noqa: F821
        "Customer",
        back_populates="predictions",
        primaryjoin="foreign(Prediction.customer_id) == Customer.customer_id",
        foreign_keys=[customer_id],
    )
    explanations: Mapped[list["PredictionExplanation"]] = relationship(
        "PredictionExplanation",
        back_populates="prediction",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - utilitaire
        return f"<Prediction id={self.id} customer_id={self.customer_id!r} risk={self.risk_level}>"


class PredictionExplanation(Base):
    __tablename__ = "prediction_explanations"

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(
        ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # ML | DL | FUSION
    explanation_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    feature_name: Mapped[str] = mapped_column(String(200), nullable=False)
    feature_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    feature_contribution: Mapped[float | None] = mapped_column(Float, nullable=True)

    explanation_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    prediction: Mapped["Prediction"] = relationship("Prediction", back_populates="explanations")

    def __repr__(self) -> str:  # pragma: no cover - utilitaire
        return f"<PredictionExplanation id={self.id} type={self.explanation_type} feature={self.feature_name!r}>"
