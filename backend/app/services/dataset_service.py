"""Service d'importation, de validation et de préparation des jeux de données."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import (
    TABULAR_CATEGORICAL_FEATURES,
    TABULAR_NUMERIC_FEATURES,
    TABULAR_REQUIRED_COLUMNS,
    TEXT_REQUIRED_COLUMNS,
    DatasetStatus,
    DatasetType,
    TextType,
)
from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.dl.text_cleaning import TEXT_CLEANING_DESCRIPTION, tokenize
from app.ml.dataset import FEATURE_COLUMNS, customers_to_dataframe
from app.models.dataset import Dataset
from app.models.user import User
from app.repositories.customer_repository import CustomerRepository
from app.repositories.dataset_repository import DatasetRepository
from app.services.audit_service import AuditService

logger = get_logger(__name__)

NA_VALUES = ["", "NA", "N/A", "na", "null", "NULL", "None", "none", "nan", "NaN", " "]

CHURN_TRUE_VALUES = {"1", "true", "vrai", "oui", "yes", "y", "désabonné", "desabonne", "churn", "résilié"}
CHURN_FALSE_VALUES = {"0", "false", "faux", "non", "no", "n", "actif", "active", "fidèle", "fidele"}


class DatasetService:
    """Importation CSV, validation, import en base et préparation des données."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.datasets = DatasetRepository(db)
        self.customers = CustomerRepository(db)
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Importation
    # ------------------------------------------------------------------
    def import_csv(
        self,
        *,
        filename: str,
        content: bytes,
        dataset_type: str,
        name: str | None,
        description: str | None,
        actor: User | None,
    ) -> dict[str, Any]:
        """Enregistre le fichier, le valide et importe les lignes valides."""
        if dataset_type not in (DatasetType.TABULAR.value, DatasetType.TEXT.value):
            raise ValidationError(
                "Type de jeu de données invalide : attendu TABULAR ou TEXT."
            )
        if len(content) > settings.max_upload_size_bytes:
            raise ValidationError(
                f"Fichier trop volumineux ({len(content) / 1024 / 1024:.1f} Mo). "
                f"Limite autorisée : {settings.MAX_UPLOAD_SIZE_MB} Mo."
            )
        if not filename.lower().endswith(".csv"):
            raise ValidationError("Seuls les fichiers CSV sont acceptés.")

        frame = self._read_csv(content)
        if frame.empty:
            raise ValidationError("Le fichier CSV ne contient aucune ligne exploitable.")

        frame.columns = [str(column).strip() for column in frame.columns]
        required = (
            TABULAR_REQUIRED_COLUMNS if dataset_type == DatasetType.TABULAR.value else TEXT_REQUIRED_COLUMNS
        )
        missing_columns = [column for column in required if column not in frame.columns]
        extra_columns = [column for column in frame.columns if column not in required]

        stored_path = self._store_file(filename, content)

        dataset = self.datasets.create(
            name=name or Path(filename).stem,
            file_path=str(stored_path),
            dataset_type=dataset_type,
            description=description,
            total_records=len(frame),
            file_size_bytes=len(content),
            imported_by=actor.id if actor else None,
            status=DatasetStatus.IMPORTED.value,
        )

        errors: list[str] = []
        warnings: list[str] = []
        accepted_rows = 0
        rejected_rows = 0

        if missing_columns:
            errors.append(
                "Colonnes obligatoires manquantes : " + ", ".join(missing_columns)
                + ". Aucune ligne n'a été importée."
            )
            self.datasets.update(
                dataset,
                status=DatasetStatus.REJECTED.value,
                valid_records=0,
                rejected_records=len(frame),
                validation_report={
                    "missing_columns": missing_columns,
                    "extra_columns": extra_columns,
                    "errors": errors,
                    "total_rows": int(len(frame)),
                },
            )
            self.audit.log(
                actor.id if actor else None,
                "DATASET_REJECTED",
                f"Import refusé : {filename} (colonnes manquantes).",
            )
            self.db.commit()
            return self._import_result(
                dataset, frame, 0, len(frame), missing_columns, extra_columns, warnings, errors
            )

        if dataset_type == DatasetType.TABULAR.value:
            accepted_rows, rejected_rows, errors, warnings = self._import_tabular_rows(
                frame, errors, warnings
            )
        else:
            accepted_rows, rejected_rows, errors, warnings = self._import_text_rows(
                frame, errors, warnings
            )

        status = DatasetStatus.VALIDATED.value if accepted_rows else DatasetStatus.REJECTED.value
        self.datasets.update(
            dataset,
            status=status,
            valid_records=accepted_rows,
            rejected_records=rejected_rows,
            validation_report={
                "missing_columns": missing_columns,
                "extra_columns": extra_columns,
                "errors": errors,
                "warnings": warnings,
                "total_rows": int(len(frame)),
                "accepted_rows": accepted_rows,
                "rejected_rows": rejected_rows,
                "duplicate_customer_ids": int(frame["customer_id"].duplicated().sum())
                if "customer_id" in frame.columns
                else 0,
            },
        )
        self.audit.log(
            actor.id if actor else None,
            "DATASET_IMPORTED",
            f"Import de {filename} : {accepted_rows} ligne(s) acceptée(s), {rejected_rows} rejetée(s).",
        )
        self.db.commit()
        return self._import_result(
            dataset, frame, accepted_rows, rejected_rows, missing_columns, extra_columns, warnings, errors
        )

    def _import_tabular_rows(
        self, frame: pd.DataFrame, errors: list[str], warnings: list[str]
    ) -> tuple[int, int, list[str], list[str]]:
        accepted = 0
        rejected = 0
        duplicate_ids = set(frame.loc[frame["customer_id"].duplicated(), "customer_id"].astype(str))
        if duplicate_ids:
            warnings.append(
                f"{len(duplicate_ids)} identifiant(s) client présent(s) plusieurs fois : "
                "seule la dernière occurrence est conservée."
            )

        for _, row in frame.iterrows():
            customer_id = str(row.get("customer_id", "")).strip()
            if not customer_id or customer_id.lower() in {"nan", "none"}:
                rejected += 1
                errors.append("Ligne ignorée : identifiant client manquant.")
                continue
            try:
                payload = self._tabular_payload(row)
            except ValidationError as exc:
                rejected += 1
                errors.append(f"Client {customer_id} : {exc.message}")
                continue
            self.customers.upsert(customer_id, payload)
            accepted += 1
        return accepted, rejected, errors, warnings

    def _import_text_rows(
        self, frame: pd.DataFrame, errors: list[str], warnings: list[str]
    ) -> tuple[int, int, list[str], list[str]]:
        accepted = 0
        rejected = 0
        known_ids = set(self.customers.all_customer_ids())
        allowed_types = {item.value for item in TextType}
        unknown_customers = 0

        for index, row in frame.iterrows():
            customer_id = str(row.get("customer_id", "")).strip()
            text_content = str(row.get("text_content", "") or "").strip()
            text_type = str(row.get("text_type", "") or "").strip().upper()

            if not customer_id or customer_id.lower() == "nan":
                rejected += 1
                errors.append(f"Ligne {index + 1} ignorée : identifiant client manquant.")
                continue
            if customer_id not in known_ids:
                rejected += 1
                unknown_customers += 1
                errors.append(
                    f"Ligne {index + 1} rejetée : aucun client structuré ne correspond à "
                    f"l'identifiant « {customer_id} »."
                )
                continue
            if len(text_content) < 3:
                rejected += 1
                errors.append(f"Ligne {index + 1} rejetée : contenu textuel vide ou trop court.")
                continue
            if text_type not in allowed_types:
                rejected += 1
                errors.append(
                    f"Ligne {index + 1} rejetée : type de texte inconnu « {text_type} ». "
                    f"Valeurs acceptées : {', '.join(sorted(allowed_types))}."
                )
                continue

            self.customers.add_text(customer_id, text_content, text_type)
            accepted += 1

        if unknown_customers:
            warnings.append(
                f"{unknown_customers} ligne(s) référencent un identifiant client absent des "
                "données structurées. Importez d'abord le fichier structuré."
            )
        return accepted, rejected, errors, warnings

    @staticmethod
    def _tabular_payload(row: pd.Series) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        for column in TABULAR_NUMERIC_FEATURES:
            if column not in row:
                continue
            value = row.get(column)
            if value is None or (isinstance(value, float) and np.isnan(value)) or str(value).strip() == "":
                payload[column] = None
                continue
            try:
                numeric = float(value)
            except (TypeError, ValueError) as exc:
                raise ValidationError(
                    f"la valeur « {value} » de la colonne {column} n'est pas numérique"
                ) from exc
            payload[column] = int(numeric) if column in ("age", "number_of_complaints") else numeric

        for column in TABULAR_CATEGORICAL_FEATURES:
            value = row.get(column)
            if value is None or (isinstance(value, float) and np.isnan(value)):
                payload[column] = None
            else:
                text = str(value).strip()
                payload[column] = text if text else None

        churn_value = row.get("churn_label")
        payload["churn_label"] = DatasetService._parse_churn_label(churn_value)
        return payload

    @staticmethod
    def _parse_churn_label(value: Any) -> bool | None:
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return None
        text = str(value).strip().lower()
        if text in CHURN_TRUE_VALUES:
            return True
        if text in CHURN_FALSE_VALUES:
            return False
        return None

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def validate(self, dataset_id: int, actor: User | None = None) -> dict[str, Any]:
        """Re-vérifie un jeu de données importé et met à jour son rapport."""
        dataset = self._get_dataset(dataset_id)
        frame = self._read_csv(Path(dataset.file_path).read_bytes())
        frame.columns = [str(column).strip() for column in frame.columns]

        required = (
            TABULAR_REQUIRED_COLUMNS if dataset.dataset_type == DatasetType.TABULAR.value else TEXT_REQUIRED_COLUMNS
        )
        missing_columns = [column for column in required if column not in frame.columns]
        missing_values = {
            column: int(frame[column].isna().sum()) for column in frame.columns
        }
        duplicate_customer_ids = (
            int(frame["customer_id"].duplicated().sum()) if "customer_id" in frame.columns else 0
        )

        warnings: list[str] = []
        errors: list[str] = []
        unknown_customers = 0
        matched_customers = 0

        if missing_columns:
            errors.append("Colonnes obligatoires manquantes : " + ", ".join(missing_columns))
        if duplicate_customer_ids:
            warnings.append(
                f"{duplicate_customer_ids} identifiant(s) client dupliqué(s) dans le fichier."
            )
        for column, count in missing_values.items():
            if count:
                warnings.append(f"{count} valeur(s) manquante(s) dans la colonne « {column} ».")

        if dataset.dataset_type == DatasetType.TEXT.value and "customer_id" in frame.columns:
            known_ids = set(self.customers.all_customer_ids())
            file_ids = set(frame["customer_id"].astype(str).str.strip())
            matched_customers = len(file_ids & known_ids)
            unknown_customers = len(file_ids - known_ids)
            if unknown_customers:
                warnings.append(
                    f"{unknown_customers} identifiant(s) client du fichier n'existent pas dans "
                    "les données structurées."
                )

        is_valid = not missing_columns and not errors
        report = {
            "dataset_id": dataset.id,
            "dataset_type": dataset.dataset_type,
            "is_valid": bool(is_valid),
            "total_rows": int(len(frame)),
            "valid_rows": dataset.valid_records,
            "invalid_rows": dataset.rejected_records,
            "missing_columns": missing_columns,
            "duplicate_customer_ids": duplicate_customer_ids,
            "missing_values": {column: count for column, count in missing_values.items() if count},
            "unknown_customer_ids": unknown_customers,
            "matched_customer_ids": matched_customers,
            "warnings": warnings,
            "errors": errors,
        }
        self.datasets.update(dataset, validation_report={**(dataset.validation_report or {}), **report})
        self.audit.log(
            actor.id if actor else None,
            "DATASET_VALIDATED",
            f"Validation du jeu de données #{dataset.id} ({dataset.name}) : "
            f"{'valide' if is_valid else 'invalide'}.",
        )
        self.db.commit()
        return report

    # ------------------------------------------------------------------
    # Préparation des données
    # ------------------------------------------------------------------
    def preprocess(self, actor: User | None = None, progress=None) -> dict[str, Any]:
        """Analyse et nettoie les données disponibles puis produit un rapport.

        Aucune transformation apprise (imputation, standardisation, encodage)
        n'est ajustée ici : ces ajustements sont réalisés exclusivement sur le
        jeu d'entraînement lors de l'entraînement des modèles, afin d'éviter
        toute fuite de données.
        """
        if progress:
            progress(10, "Lecture des clients structurés…")

        customers = list(self.customers.get_many_by_customer_ids(self.customers.all_customer_ids()))
        frame = customers_to_dataframe(customers)

        report: dict[str, Any] = {
            "initial_rows": int(len(frame)),
            "missing_values_by_column": {},
            "missing_values_total": 0,
            "dropped_duplicates": 0,
            "valid_rows": int(len(frame)),
            "customers_total": int(self.customers.count()),
            "customers_with_texts": int(self.customers.count_with_texts()),
            "churn_class_distribution": self.customers.churn_class_distribution(),
            "text_type_distribution": self.customers.text_type_distribution(),
            "imputation_strategy": {
                **{column: "médiane (ajustée sur l'entraînement)" for column in TABULAR_NUMERIC_FEATURES},
                **{
                    column: "modalité la plus fréquente (ajustée sur l'entraînement)"
                    for column in TABULAR_CATEGORICAL_FEATURES
                },
            },
            "encoding_strategy": "OneHotEncoder (ajusté sur l'entraînement)",
            "scaling_strategy": "StandardScaler (ajusté sur l'entraînement)",
            "text_cleaning": TEXT_CLEANING_DESCRIPTION,
            "warnings": [],
            "readiness": "",
        }

        if not frame.empty:
            missing = frame[FEATURE_COLUMNS].isna().sum().to_dict()
            report["missing_values_by_column"] = {k: int(v) for k, v in missing.items() if v}
            report["missing_values_total"] = int(sum(missing.values()))
            report["dropped_duplicates"] = int(
                max(0, len(frame) - len(frame.drop_duplicates(subset=["customer_id"])))
            )

        if progress:
            progress(45, "Nettoyage et tokenisation des textes…")

        text_stats = self._text_preprocessing_stats()
        report["text_statistics"] = text_stats

        if progress:
            progress(80, "Vérification de la cohérence…")

        labeled_count = int(frame["churn_label"].notna().sum()) if not frame.empty else 0
        report["labeled_customers"] = labeled_count
        report["unlabeled_customers"] = int(len(frame)) - labeled_count
        report["customers_with_texts_and_label"] = self._customers_with_texts_and_label()

        if len(frame) == 0:
            report["readiness"] = "aucune donnée structurée importée"
            report["warnings"].append(
                "Aucune donnée structurée n'est disponible : importez un fichier CSV structuré."
            )
        elif labeled_count < 20:
            report["readiness"] = "insuffisant pour l'entraînement supervisé"
            report["warnings"].append(
                f"Seuls {labeled_count} clients disposent d'une étiquette de désabonnement "
                "(minimum 20 recommandés)."
            )
        elif report["customers_with_texts"] == 0:
            report["readiness"] = "prêt pour le ML, données textuelles manquantes"
            report["warnings"].append(
                "Aucun texte client importé : le modèle DL et la fusion ne pourront pas être entraînés."
            )
        else:
            report["readiness"] = "prêt pour l'entraînement ML, DL et fusion"

        if report["churn_class_distribution"].get("1") and report["churn_class_distribution"].get("0"):
            positive = report["churn_class_distribution"]["1"]
            negative = report["churn_class_distribution"]["0"]
            ratio = positive / max(negative, 1)
            if ratio < 0.2 or ratio > 5:
                report["warnings"].append(
                    "Déséquilibre marqué des classes de désabonnement "
                    f"(positifs : {positive}, négatifs : {negative}). "
                    "Une pondération des classes est appliquée à l'entraînement."
                )

        for dataset in self._list_validated_datasets():
            self.datasets.update(dataset, status=DatasetStatus.PREPROCESSED.value)

        self.audit.log(
            actor.id if actor else None,
            "DATA_PREPROCESSED",
            f"Préparation des données effectuée ({report['initial_rows']} client(s), "
            f"état : {report['readiness']}).",
        )
        self.db.commit()
        if progress:
            progress(100, "Préparation terminée")
        return report

    def _text_preprocessing_stats(self) -> dict[str, Any]:
        """Statistiques de nettoyage/tokenisation des textes."""
        texts = self.customers.all_texts_with_customer()
        if not texts:
            return {"documents": 0, "average_tokens": 0.0, "total_tokens": 0}

        token_counts = [len(tokenize(text.text_content)) for text in texts]
        customers_with_texts: dict[str, list[str]] = {}
        for text in texts:
            customers_with_texts.setdefault(text.customer_id, []).append(text.text_content)

        return {
            "documents": len(texts),
            "customers_with_texts": len(customers_with_texts),
            "average_tokens": round(float(np.mean(token_counts)), 2) if token_counts else 0.0,
            "median_tokens": float(np.median(token_counts)) if token_counts else 0.0,
            "total_tokens": int(sum(token_counts)),
        }

    def _customers_with_texts_and_label(self) -> int:
        texts = self.customers.all_texts_with_customer()
        with_texts = {text.customer_id for text in texts}
        if not with_texts:
            return 0
        customers = self.customers.get_many_by_customer_ids(with_texts)
        return sum(1 for customer in customers if customer.churn_label is not None)

    # ------------------------------------------------------------------
    # Utilitaires
    # ------------------------------------------------------------------
    def list_datasets(
        self, page: int, page_size: int, dataset_type: str | None, status: str | None
    ) -> tuple[Sequence[Dataset], int]:
        return self.datasets.list_datasets(
            skip=(page - 1) * page_size, limit=page_size, dataset_type=dataset_type, status=status
        )

    def get_dataset(self, dataset_id: int) -> Dataset:
        return self._get_dataset(dataset_id)

    def preview(self, dataset_id: int, limit: int = 20) -> list[dict[str, Any]]:
        dataset = self._get_dataset(dataset_id)
        frame = self._read_csv(Path(dataset.file_path).read_bytes())
        frame.columns = [str(column).strip() for column in frame.columns]
        return self._preview(frame, limit)

    def import_history(self) -> list[dict[str, Any]]:
        datasets = self.datasets.list_datasets(skip=0, limit=100)[0]
        return [
            {
                "id": dataset.id,
                "name": dataset.name,
                "dataset_type": dataset.dataset_type,
                "status": dataset.status,
                "total_records": dataset.total_records,
                "valid_records": dataset.valid_records,
                "rejected_records": dataset.rejected_records,
                "created_at": dataset.created_at,
            }
            for dataset in datasets
        ]

    def _list_validated_datasets(self) -> list[Dataset]:
        return list(
            self.datasets.list_datasets(
                skip=0, limit=500, status=DatasetStatus.VALIDATED.value
            )[0]
        )

    def _get_dataset(self, dataset_id: int) -> Dataset:
        dataset = self.datasets.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Jeu de données {dataset_id} introuvable.")
        return dataset

    @staticmethod
    def _store_file(filename: str, content: bytes) -> Path:
        directory = settings.datasets_path
        directory.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(character for character in filename if character.isalnum() or character in "._-")
        stored = directory / f"{datetime.now(tz=timezone.utc).strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}_{safe_name or 'data.csv'}"
        stored.write_bytes(content)
        return stored

    @staticmethod
    def _read_csv(content: bytes) -> pd.DataFrame:
        """Lit un CSV en détectant l'encodage et le séparateur."""
        text = DatasetService._decode(content)
        separator = DatasetService._detect_separator(text)
        frame = pd.read_csv(
            io.StringIO(text),
            sep=separator,
            dtype=str,
            keep_default_na=False,
            na_values=NA_VALUES,
            engine="python",
        )
        frame.columns = [str(column).strip() for column in frame.columns]
        return frame

    @staticmethod
    def _decode(content: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise ValidationError("Encodage du fichier non reconnu (formats acceptés : UTF-8, Latin-1).")

    @staticmethod
    def _detect_separator(text: str) -> str:
        sample = text[:8192]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            return dialect.delimiter
        except csv.Error:
            counts = {separator: sample.count(separator) for separator in (",", ";", "\t")}
            return max(counts, key=counts.get) if max(counts.values()) > 0 else ","

    @staticmethod
    def _preview(frame: pd.DataFrame, limit: int = 20) -> list[dict[str, Any]]:
        head = frame.head(limit).replace({np.nan: None})
        return head.astype(object).where(pd.notna(head), None).to_dict(orient="records")

    def _import_result(
        self,
        dataset: Dataset,
        frame: pd.DataFrame,
        accepted_rows: int,
        rejected_rows: int,
        missing_columns: list[str],
        extra_columns: list[str],
        warnings: list[str],
        errors: list[str],
    ) -> dict[str, Any]:
        return {
            "dataset": dataset,
            "total_rows": int(len(frame)),
            "accepted_rows": accepted_rows,
            "rejected_rows": rejected_rows,
            "missing_columns": missing_columns,
            "extra_columns": extra_columns,
            "preview": self._preview(frame, 10),
            "warnings": warnings,
            "errors": errors[:50],
        }
