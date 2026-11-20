"""Table ``customer_texts`` : contenus textuels (entrée du modèle DL)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CustomerText(Base):
    __tablename__ = "customer_texts"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text_content: Mapped[str] = mapped_column(Text, nullable=False)
    # REVIEW | COMPLAINT | SUPPORT_TICKET
    text_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    customer: Mapped["Customer"] = relationship(  # noqa: F821
        "Customer",
        back_populates="texts",
        primaryjoin="foreign(CustomerText.customer_id) == Customer.customer_id",
        foreign_keys=[customer_id],
    )

    __table_args__ = (Index("ix_customer_texts_customer_type", "customer_id", "text_type"),)

    def __repr__(self) -> str:  # pragma: no cover - utilitaire
        return f"<CustomerText id={self.id} customer_id={self.customer_id!r} type={self.text_type}>"
