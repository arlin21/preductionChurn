"""Module d'évaluation comparative des approches ML, DL et fusion."""

from app.evaluation.comparison import (
    build_cost_rows,
    evaluate_common_population,
    recommend_approach,
)

__all__ = ["evaluate_common_population", "build_cost_rows", "recommend_approach"]
