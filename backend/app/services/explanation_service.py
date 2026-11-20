"""Service d'explicabilité : SHAP (ML), occlusion (DL) et contributions de fusion."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ModelNotAvailableError, NotFoundError, ValidationError
from app.core.logging import get_logger
from app.explainability.dl_attribution import explain_dl_prediction
from app.explainability.fusion_attribution import explain_fusion
from app.explainability.ml_shap import explain_ml_prediction, global_feature_importance
from app.ml.dataset import customers_to_dataframe
from app.models.prediction import PredictionExplanation
from app.repositories.customer_repository import CustomerRepository
from app.repositories.prediction_repository import PredictionRepository
from app.services.dl_service import DLService
from app.services.fusion_service import FusionService
from app.services.ml_service import MLService

logger = get_logger(__name__)

EXPLANATION_DISCLAIMER = (
    "Ces explications décrivent la contribution des variables au score du modèle. "
    "Elles ne constituent pas une preuve de causalité."
)


class ExplanationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.predictions = PredictionRepository(db)
        self.customers = CustomerRepository(db)
        self.ml = MLService(db)
        self.dl = DLService(db)
        self.fusion = FusionService(db)

    # ------------------------------------------------------------------
    # Consultation
    # ------------------------------------------------------------------
    def get(self, prediction_id: int) -> dict[str, Any]:
        prediction = self.predictions.get_by_id(prediction_id)
        if prediction is None:
            raise NotFoundError(f"Prédiction {prediction_id} introuvable.")

        explanations = self.predictions.list_explanations(prediction_id)
        grouped: dict[str, list[PredictionExplanation]] = {"ML": [], "DL": [], "FUSION": []}
        for item in explanations:
            grouped.setdefault(item.explanation_type, []).append(item)

        fusion_summary = next(
            (
                item.explanation_details
                for item in grouped.get("FUSION", [])
                if item.explanation_details
            ),
            None,
        )

        return {
            "prediction_id": prediction_id,
            "customer_id": prediction.customer_id,
            "ml_explanations": grouped.get("ML", []),
            "dl_explanations": grouped.get("DL", []),
            "fusion_explanations": grouped.get("FUSION", []),
            "ml_base_value": next(
                (
                    (item.explanation_details or {}).get("base_value")
                    for item in grouped.get("ML", [])
                    if item.explanation_details
                ),
                None,
            ),
            "fusion_summary": fusion_summary,
            "disclaimer": EXPLANATION_DISCLAIMER,
        }

    # ------------------------------------------------------------------
    # Génération
    # ------------------------------------------------------------------
    def generate(self, prediction_id: int, top_k: int = 15) -> dict[str, Any]:
        prediction = self.predictions.get_by_id(prediction_id)
        if prediction is None:
            raise NotFoundError(f"Prédiction {prediction_id} introuvable.")

        customer = self.customers.get_by_customer_id(prediction.customer_id)
        if customer is None:
            raise NotFoundError(
                f"Client {prediction.customer_id} introuvable : explication impossible."
            )

        # On remplace les explications précédentes pour éviter les doublons.
        self.db.query(PredictionExplanation).filter(
            PredictionExplanation.prediction_id == prediction_id
        ).delete(synchronize_session=False)

        notes: list[str] = []
        if prediction.ml_probability is not None:
            notes.extend(self._explain_ml(prediction_id, customer, top_k))
        if prediction.dl_probability is not None:
            notes.extend(self._explain_dl(prediction_id, customer, top_k))
        if prediction.fusion_probability is not None:
            notes.extend(self._explain_fusion(prediction))

        # ``notes`` ne contient que les avertissements : c'est le nombre
        # d'explications réellement produites qui détermine le succès.
        if self.predictions.count_explanations(prediction_id) == 0:
            self.db.rollback()
            raise ValidationError(
                "Aucune explication n'a pu être produite : le client ne dispose ni de "
                "données structurées exploitables ni de textes, ou aucun modèle n'est disponible."
            )

        self.db.commit()
        result = self.get(prediction_id)
        result["notes"] = notes
        return result

    # ------------------------------------------------------------------
    # Explications par modalité
    # ------------------------------------------------------------------
    def _background_frame(self):
        customers = self.customers.get_many_by_customer_ids(self.customers.all_customer_ids())
        frame = customers_to_dataframe(customers)
        if frame.empty:
            return frame
        return frame.loc[frame["churn_label"].notna()].reset_index(drop=True)

    def _explain_ml(self, prediction_id: int, customer, top_k: int) -> list[str]:
        try:
            predictor, _record = self.ml.load_predictor()
        except ModelNotAvailableError as exc:
            return [f"Explication ML indisponible : {exc.message}"]

        background = self._background_frame()
        customer_frame = customers_to_dataframe([customer])
        try:
            result = explain_ml_prediction(predictor, customer_frame, background, top_k=top_k)
        except Exception as exc:  # noqa: BLE001 - SHAP peut échouer selon l'algorithme
            logger.warning("Échec de l'explication ML : %s", exc)
            return [f"L'explication SHAP n'a pas pu être calculée ({exc})."]

        for item in result.get("all_contributions", result.get("contributions", [])):
            self.predictions.add_explanation(
                prediction_id=prediction_id,
                explanation_type="ML",
                feature_name=item["feature"],
                feature_value=item.get("value"),
                feature_contribution=item.get("contribution"),
                explanation_details={
                    "direction": item.get("direction"),
                    "base_value": result.get("base_value"),
                    "method": result.get("method"),
                    "probability": result.get("probability"),
                },
            )
        return []

    def _explain_dl(self, prediction_id: int, customer, top_k: int) -> list[str]:
        try:
            predictor, _record = self.dl.load_predictor()
        except ModelNotAvailableError as exc:
            return [f"Explication DL indisponible : {exc.message}"]

        documents = self.dl.documents_for_customers([customer.customer_id])
        document = documents.get(customer.customer_id)
        if not document:
            return ["Aucun texte disponible pour ce client : explication DL non calculée."]

        try:
            result = explain_dl_prediction(predictor, document, top_k=top_k, batch_size=256)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Échec de l'explication DL : %s", exc)
            return [f"L'attribution par token n'a pas pu être calculée ({exc})."]

        for item in result.get("tokens", []):
            self.predictions.add_explanation(
                prediction_id=prediction_id,
                explanation_type="DL",
                feature_name=item["token"],
                feature_value=None,
                feature_contribution=item.get("weight"),
                explanation_details={
                    "direction": item.get("direction"),
                    "perturbed_probability": item.get("perturbed_probability"),
                    "method": result.get("method"),
                    "probability": result.get("probability"),
                },
            )
        if result.get("attention"):
            self.predictions.add_explanation(
                prediction_id=prediction_id,
                explanation_type="DL",
                feature_name="— poids d'attention (aperçu) —",
                feature_value=None,
                feature_contribution=None,
                explanation_details={"attention": result["attention"], "method": "Attention du BiLSTM"},
            )
        return []

    def _explain_fusion(self, prediction) -> list[str]:
        try:
            fusion_model, _record, artifact = self.fusion.load_fusion()
        except ModelNotAvailableError as exc:
            return [f"Explication de la fusion indisponible : {exc.message}"]

        context = prediction.context or {}
        coefficients = artifact.get("coefficients") or {}
        result = explain_fusion(
            ml_probability=prediction.ml_probability,
            dl_probability=prediction.dl_probability,
            alpha=fusion_model.alpha,
            beta=fusion_model.beta,
            strategy=fusion_model.strategy,
            meta_coefficients=coefficients,
            fusion_probability=prediction.fusion_probability,
            strategy_used=context.get("strategy_used"),
        )

        self.predictions.add_explanation(
            prediction_id=prediction.id,
            explanation_type="FUSION",
            feature_name="Modèle Machine Learning",
            feature_value=None,
            feature_contribution=result.get("ml_contribution"),
            explanation_details={**result, "modality": "ML"},
        )
        self.predictions.add_explanation(
            prediction_id=prediction.id,
            explanation_type="FUSION",
            feature_name="Modèle Deep Learning",
            feature_value=None,
            feature_contribution=result.get("dl_contribution"),
            explanation_details={**result, "modality": "DL"},
        )
        return []

    # ------------------------------------------------------------------
    # Importance globale
    # ------------------------------------------------------------------
    def global_importance(self, max_rows: int = 200) -> dict[str, Any]:
        try:
            predictor, record = self.ml.load_predictor()
        except ModelNotAvailableError as exc:
            raise exc
        background = self._background_frame()
        if background.empty:
            raise ValidationError(
                "Aucune donnée étiquetée disponible pour estimer l'importance globale des variables."
            )
        ranked = global_feature_importance(predictor, background, max_rows=max_rows)
        return {
            "model_id": record.id,
            "algorithm": record.algorithm,
            "version": record.version,
            "method": "SHAP — moyenne des |valeurs de Shapley|",
            "features": ranked,
        }
