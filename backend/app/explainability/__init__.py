"""Module d'explicabilité des prédictions (ML, DL et fusion)."""

from app.explainability.dl_attribution import explain_dl_prediction
from app.explainability.fusion_attribution import explain_fusion
from app.explainability.ml_shap import explain_ml_prediction

__all__ = ["explain_ml_prediction", "explain_dl_prediction", "explain_fusion"]
