"""Accès aux prédictions et explications."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.prediction import Prediction, PredictionExplanation


def _jour_iso(valeur) -> str | None:
    """Normalise la valeur d'un regroupement par jour (``date`` ou chaîne)."""
    if valeur is None:
        return None
    if hasattr(valeur, "isoformat"):
        return valeur.isoformat()[:10]
    return str(valeur)[:10]


class PredictionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, prediction_id: int) -> Optional[Prediction]:
        return self.db.get(Prediction, prediction_id)

    def create(
        self,
        customer_id: str,
        ml_probability: float | None = None,
        dl_probability: float | None = None,
        fusion_probability: float | None = None,
        predicted_class: bool | None = None,
        risk_level: str | None = None,
        model_version: str | None = None,
        context: dict | None = None,
    ) -> Prediction:
        prediction = Prediction(
            customer_id=customer_id,
            ml_probability=ml_probability,
            dl_probability=dl_probability,
            fusion_probability=fusion_probability,
            predicted_class=predicted_class,
            risk_level=risk_level,
            model_version=model_version,
            context=context,
        )
        self.db.add(prediction)
        self.db.flush()
        return prediction

    def list_predictions(
        self,
        skip: int = 0,
        limit: int = 50,
        risk_level: str | None = None,
        search: str | None = None,
        order_by: str = "fusion_desc",
    ) -> tuple[Sequence[Prediction], int]:
        stmt = select(Prediction)
        count_stmt = select(func.count(Prediction.id))
        if risk_level:
            stmt = stmt.where(Prediction.risk_level == risk_level)
            count_stmt = count_stmt.where(Prediction.risk_level == risk_level)
        if search:
            pattern = f"%{search.lower()}%"
            stmt = stmt.where(func.lower(Prediction.customer_id).like(pattern))
            count_stmt = count_stmt.where(func.lower(Prediction.customer_id).like(pattern))

        order_map = {
            "fusion_desc": func.coalesce(
                Prediction.fusion_probability, Prediction.ml_probability, Prediction.dl_probability
            ).desc(),
            "fusion_asc": func.coalesce(
                Prediction.fusion_probability, Prediction.ml_probability, Prediction.dl_probability
            ).asc(),
            "ml_desc": Prediction.ml_probability.desc(),
            "dl_desc": Prediction.dl_probability.desc(),
            "recent": Prediction.created_at.desc(),
        }
        stmt = stmt.order_by(order_map.get(order_by, order_map["fusion_desc"]))
        stmt = stmt.offset(skip).limit(limit)
        predictions = self.db.execute(stmt).scalars().all()
        total = self.db.execute(count_stmt).scalar_one()
        return predictions, total

    def count(self) -> int:
        return self.db.execute(select(func.count(Prediction.id))).scalar_one()

    def count_by_risk(self) -> dict[str, int]:
        stmt = select(Prediction.risk_level, func.count(Prediction.id)).group_by(
            Prediction.risk_level
        )
        result = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
        for level, count in self.db.execute(stmt).all():
            if level in result:
                result[level] = count
        return result

    def mean_probability_by_approach(self) -> dict[str, float | None]:
        stmt = select(
            func.avg(Prediction.ml_probability),
            func.avg(Prediction.dl_probability),
            func.avg(Prediction.fusion_probability),
        )
        ml, dl, fusion = self.db.execute(stmt).one()
        return {
            "ML": float(ml) if ml is not None else None,
            "DL": float(dl) if dl is not None else None,
            "FUSION": float(fusion) if fusion is not None else None,
        }

    def high_risk_count_by_approach(self) -> dict[str, int]:
        from app.core.config import settings

        threshold = settings.RISK_THRESHOLD_HIGH
        stmt = select(
            func.sum(case((Prediction.ml_probability >= threshold, 1), else_=0)),
            func.sum(case((Prediction.dl_probability >= threshold, 1), else_=0)),
            func.sum(case((Prediction.fusion_probability >= threshold, 1), else_=0)),
        )
        ml, dl, fusion = self.db.execute(stmt).one()
        return {
            "ML": int(ml or 0),
            "DL": int(dl or 0),
            "FUSION": int(fusion or 0),
        }

    def predictions_over_time(self, days: int = 14) -> list[dict]:
        since = datetime.now(tz=timezone.utc) - timedelta(days=days)
        # ``date()`` est porté à la fois par PostgreSQL et SQLite (contrairement
        # à ``date_trunc`` qui est spécifique à PostgreSQL).
        day = func.date(Prediction.created_at)
        stmt = (
            select(
                day.label("day"),
                func.count(Prediction.id),
                func.sum(case((Prediction.risk_level == "HIGH", 1), else_=0)),
                func.sum(case((Prediction.risk_level == "MEDIUM", 1), else_=0)),
                func.sum(case((Prediction.risk_level == "LOW", 1), else_=0)),
            )
            .where(Prediction.created_at >= since)
            .group_by(day)
            .order_by(day.asc())
        )
        results = []
        for row in self.db.execute(stmt).all():
            results.append(
                {
                    "date": _jour_iso(row[0]),
                    "predictions": int(row[1] or 0),
                    "high_risk": int(row[2] or 0),
                    "medium_risk": int(row[3] or 0),
                    "low_risk": int(row[4] or 0),
                }
            )
        return results

    def recent(self, limit: int = 10) -> Sequence[Prediction]:
        stmt = select(Prediction).order_by(Prediction.created_at.desc()).limit(limit)
        return self.db.execute(stmt).scalars().all()

    def list_for_customer(self, customer_id: str, limit: int = 20) -> Sequence[Prediction]:
        stmt = (
            select(Prediction)
            .where(Prediction.customer_id == customer_id)
            .order_by(Prediction.created_at.desc())
            .limit(limit)
        )
        return self.db.execute(stmt).scalars().all()

    def latest_for_customer(self, customer_id: str) -> Optional[Prediction]:
        stmt = (
            select(Prediction)
            .where(Prediction.customer_id == customer_id)
            .order_by(Prediction.created_at.desc())
        )
        return self.db.execute(stmt).scalars().first()

    def delete_all(self) -> int:
        deleted = self.db.query(Prediction).delete()
        self.db.flush()
        return int(deleted or 0)

    # --- Explications ----------------------------------------------------
    def add_explanation(
        self,
        prediction_id: int,
        explanation_type: str,
        feature_name: str,
        feature_contribution: float | None,
        feature_value: str | None = None,
        explanation_details: dict | None = None,
    ) -> PredictionExplanation:
        explanation = PredictionExplanation(
            prediction_id=prediction_id,
            explanation_type=explanation_type,
            feature_name=feature_name,
            feature_value=feature_value,
            feature_contribution=feature_contribution,
            explanation_details=explanation_details,
        )
        self.db.add(explanation)
        self.db.flush()
        return explanation

    def list_explanations(
        self, prediction_id: int, explanation_type: str | None = None
    ) -> Sequence[PredictionExplanation]:
        stmt = select(PredictionExplanation).where(
            PredictionExplanation.prediction_id == prediction_id
        )
        if explanation_type:
            stmt = stmt.where(PredictionExplanation.explanation_type == explanation_type)
        stmt = stmt.order_by(func.abs(PredictionExplanation.feature_contribution).desc())
        return self.db.execute(stmt).scalars().all()

    def count_explanations(self, prediction_id: int) -> int:
        stmt = select(func.count(PredictionExplanation.id)).where(
            PredictionExplanation.prediction_id == prediction_id
        )
        return self.db.execute(stmt).scalar_one()

    def get_with_customer(self, prediction_id: int) -> Optional[Prediction]:
        stmt = (
            select(Prediction)
            .where(Prediction.id == prediction_id)
            .options(joinedload(Prediction.customer), joinedload(Prediction.explanations))
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()
