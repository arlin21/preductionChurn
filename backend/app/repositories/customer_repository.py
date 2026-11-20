"""Accès aux données clients et aux textes clients."""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.customer import Customer
from app.models.customer_text import CustomerText


class CustomerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Clients -------------------------------------------------------
    def get_by_id(self, customer_pk: int) -> Optional[Customer]:
        return self.db.get(Customer, customer_pk)

    def get_by_customer_id(self, customer_id: str) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.customer_id == customer_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_user_id(self, user_id: int) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.user_id == user_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_customers(
        self,
        skip: int = 0,
        limit: int = 50,
        search: str | None = None,
        with_texts_only: bool = False,
    ) -> tuple[Sequence[Customer], int]:
        stmt = select(Customer)
        count_stmt = select(func.count(Customer.id))
        if search:
            pattern = f"%{search.lower()}%"
            stmt = stmt.where(func.lower(Customer.customer_id).like(pattern))
            count_stmt = count_stmt.where(func.lower(Customer.customer_id).like(pattern))
        if with_texts_only:
            subq = select(CustomerText.customer_id).distinct().scalar_subquery()
            stmt = stmt.where(Customer.customer_id.in_(subq))
            count_stmt = count_stmt.where(Customer.customer_id.in_(subq))
        stmt = stmt.order_by(Customer.id.asc()).offset(skip).limit(limit)
        customers = self.db.execute(stmt).scalars().all()
        total = self.db.execute(count_stmt).scalar_one()
        return customers, total

    def get_many_by_customer_ids(self, customer_ids: Iterable[str]) -> Sequence[Customer]:
        ids = list(dict.fromkeys(customer_ids))
        if not ids:
            return []
        stmt = select(Customer).where(Customer.customer_id.in_(ids))
        return self.db.execute(stmt).scalars().all()

    def all_customer_ids(self) -> list[str]:
        stmt = select(Customer.customer_id).order_by(Customer.customer_id.asc())
        return list(self.db.execute(stmt).scalars().all())

    def upsert(self, customer_id: str, data: dict) -> Customer:
        """Crée ou met à jour un client à partir de ses données structurées."""
        customer = self.get_by_customer_id(customer_id)
        if customer is None:
            customer = Customer(customer_id=customer_id, **data)
            self.db.add(customer)
        else:
            for key, value in data.items():
                setattr(customer, key, value)
        self.db.flush()
        return customer

    def count(self) -> int:
        return self.db.execute(select(func.count(Customer.id))).scalar_one()

    def count_with_texts(self) -> int:
        stmt = select(func.count(func.distinct(CustomerText.customer_id)))
        return self.db.execute(stmt).scalar_one()

    def churn_class_distribution(self) -> dict[str, int]:
        stmt = select(Customer.churn_label, func.count(Customer.id)).group_by(Customer.churn_label)
        result = {"0": 0, "1": 0, "non renseigné": 0}
        for label, count in self.db.execute(stmt).all():
            if label is None:
                result["non renseigné"] = count
            elif bool(label):
                result["1"] = count
            else:
                result["0"] = count
        return result

    # --- Textes clients -------------------------------------------------
    def add_text(self, customer_id: str, text_content: str, text_type: str) -> CustomerText:
        text = CustomerText(
            customer_id=customer_id, text_content=text_content, text_type=text_type
        )
        self.db.add(text)
        self.db.flush()
        return text

    def list_texts(self, customer_id: str) -> Sequence[CustomerText]:
        stmt = (
            select(CustomerText)
            .where(CustomerText.customer_id == customer_id)
            .order_by(CustomerText.created_at.desc())
        )
        return self.db.execute(stmt).scalars().all()

    def count_texts(self, customer_id: str) -> int:
        stmt = select(func.count(CustomerText.id)).where(
            CustomerText.customer_id == customer_id
        )
        return self.db.execute(stmt).scalar_one()

    def all_texts_with_customer(self) -> Sequence[CustomerText]:
        stmt = select(CustomerText).options(joinedload(CustomerText.customer))
        return self.db.execute(stmt).scalars().all()

    def count_texts_total(self) -> int:
        return self.db.execute(select(func.count(CustomerText.id))).scalar_one()

    def text_type_distribution(self) -> dict[str, int]:
        stmt = select(CustomerText.text_type, func.count(CustomerText.id)).group_by(
            CustomerText.text_type
        )
        return {text_type: count for text_type, count in self.db.execute(stmt).all()}

    def delete(self, customer: Customer) -> None:
        self.db.delete(customer)
        self.db.flush()
