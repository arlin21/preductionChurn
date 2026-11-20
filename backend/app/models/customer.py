"""Table ``customers`` : données structurées des clients (entrée du modèle ML)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Identifiant métier présent dans les fichiers CSV (clé d'association).
    customer_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tenure: Mapped[float | None] = mapped_column(Float, nullable=True)
    monthly_charges: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_charges: Mapped[float | None] = mapped_column(Float, nullable=True)
    contract_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    internet_service: Mapped[str | None] = mapped_column(String(64), nullable=True)
    number_of_complaints: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Étiquette de désabonnement : renseignée uniquement pour les jeux étiquetés.
    churn_label: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["User | None"] = relationship("User", back_populates="customer")  # noqa: F821
    texts: Mapped[list["CustomerText"]] = relationship(  # noqa: F821
        "CustomerText",
        back_populates="customer",
        cascade="all, delete-orphan",
        primaryjoin="Customer.customer_id == foreign(CustomerText.customer_id)",
        foreign_keys="CustomerText.customer_id",
    )
    predictions: Mapped[list["Prediction"]] = relationship(  # noqa: F821
        "Prediction",
        back_populates="customer",
        cascade="all, delete-orphan",
        primaryjoin="Customer.customer_id == foreign(Prediction.customer_id)",
        foreign_keys="Prediction.customer_id",
    )

    def __repr__(self) -> str:  # pragma: no cover - utilitaire
        return f"<Customer id={self.id} customer_id={self.customer_id!r}>"
