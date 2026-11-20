"""Accès aux données des jeux de données."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset


class DatasetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, dataset_id: int) -> Optional[Dataset]:
        return self.db.get(Dataset, dataset_id)

    def list_datasets(
        self,
        skip: int = 0,
        limit: int = 50,
        dataset_type: str | None = None,
        status: str | None = None,
    ) -> tuple[Sequence[Dataset], int]:
        stmt = select(Dataset)
        count_stmt = select(func.count(Dataset.id))
        if dataset_type:
            stmt = stmt.where(Dataset.dataset_type == dataset_type)
            count_stmt = count_stmt.where(Dataset.dataset_type == dataset_type)
        if status:
            stmt = stmt.where(Dataset.status == status)
            count_stmt = count_stmt.where(Dataset.status == status)
        stmt = stmt.order_by(Dataset.created_at.desc()).offset(skip).limit(limit)
        datasets = self.db.execute(stmt).scalars().all()
        total = self.db.execute(count_stmt).scalar_one()
        return datasets, total

    def create(
        self,
        name: str,
        file_path: str,
        dataset_type: str,
        description: str | None = None,
        total_records: int = 0,
        file_size_bytes: int | None = None,
        imported_by: int | None = None,
        status: str = "IMPORTED",
    ) -> Dataset:
        dataset = Dataset(
            name=name,
            description=description,
            file_path=file_path,
            dataset_type=dataset_type,
            total_records=total_records,
            valid_records=0,
            rejected_records=0,
            file_size_bytes=file_size_bytes,
            status=status,
            imported_by=imported_by,
        )
        self.db.add(dataset)
        self.db.flush()
        return dataset

    def update(self, dataset: Dataset, **fields: object) -> Dataset:
        for key, value in fields.items():
            if hasattr(dataset, key):
                setattr(dataset, key, value)
        self.db.flush()
        return dataset

    def count_by_type(self) -> dict[str, int]:
        stmt = select(Dataset.dataset_type, func.count(Dataset.id)).group_by(
            Dataset.dataset_type
        )
        return {dtype: count for dtype, count in self.db.execute(stmt).all()}

    def count(self) -> int:
        return self.db.execute(select(func.count(Dataset.id))).scalar_one()

    def get_latest_processed_tabular(self) -> Optional[Dataset]:
        stmt = (
            select(Dataset)
            .where(Dataset.dataset_type == "TABULAR")
            .where(Dataset.status.in_(["VALIDATED", "PREPROCESSED"]))
            .order_by(Dataset.created_at.desc())
        )
        return self.db.execute(stmt).scalars().first()

    def delete(self, dataset: Dataset) -> None:
        self.db.delete(dataset)
        self.db.flush()
