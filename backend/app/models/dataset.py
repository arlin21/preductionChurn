"""Table ``datasets`` : jeux de données importés."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    # TABULAR | TEXT
    dataset_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    total_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # IMPORTED | VALIDATED | PREPROCESSED | REJECTED
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="IMPORTED", index=True)
    # Rapport détaillé de validation / prétraitement (colonnes, erreurs, doublons…)
    validation_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    preprocessing_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    imported_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    imported_by_user: Mapped["User | None"] = relationship("User")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - utilitaire
        return f"<Dataset id={self.id} name={self.name!r} type={self.dataset_type} status={self.status}>"
