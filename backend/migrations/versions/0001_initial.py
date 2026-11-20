"""Schéma initial : utilisateurs, clients, textes, jeux de données, modèles,
prédictions, explications et journal d'audit.

Revision ID: 0001_initial
Revises:
Date de création : 2026-11-20
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # users
    # ------------------------------------------------------------------
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    # ------------------------------------------------------------------
    # customers
    # ------------------------------------------------------------------
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("gender", sa.String(length=32), nullable=True),
        sa.Column("tenure", sa.Float(), nullable=True),
        sa.Column("monthly_charges", sa.Float(), nullable=True),
        sa.Column("total_charges", sa.Float(), nullable=True),
        sa.Column("contract_type", sa.String(length=64), nullable=True),
        sa.Column("payment_method", sa.String(length=64), nullable=True),
        sa.Column("internet_service", sa.String(length=64), nullable=True),
        sa.Column("number_of_complaints", sa.Integer(), nullable=True),
        sa.Column("churn_label", sa.Boolean(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_customers_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_customers"),
    )
    op.create_index("ix_customers_customer_id", "customers", ["customer_id"], unique=True)
    op.create_index("ix_customers_user_id", "customers", ["user_id"], unique=False)

    # ------------------------------------------------------------------
    # customer_texts
    # ------------------------------------------------------------------
    op.create_table(
        "customer_texts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.String(length=64), nullable=False),
        sa.Column("text_content", sa.Text(), nullable=False),
        sa.Column("text_type", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.customer_id"],
            name="fk_customer_texts_customer_id_customers",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_customer_texts"),
    )
    op.create_index("ix_customer_texts_customer_id", "customer_texts", ["customer_id"], unique=False)
    op.create_index("ix_customer_texts_text_type", "customer_texts", ["text_type"], unique=False)
    op.create_index(
        "ix_customer_texts_customer_type",
        "customer_texts",
        ["customer_id", "text_type"],
        unique=False,
    )

    # ------------------------------------------------------------------
    # datasets
    # ------------------------------------------------------------------
    op.create_table(
        "datasets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("dataset_type", sa.String(length=20), nullable=False),
        sa.Column("total_records", sa.Integer(), nullable=False),
        sa.Column("valid_records", sa.Integer(), nullable=False),
        sa.Column("rejected_records", sa.Integer(), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("validation_report", sa.JSON(), nullable=True),
        sa.Column("preprocessing_report", sa.JSON(), nullable=True),
        sa.Column("imported_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["imported_by"],
            ["users.id"],
            name="fk_datasets_imported_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_datasets"),
    )
    op.create_index("ix_datasets_dataset_type", "datasets", ["dataset_type"], unique=False)
    op.create_index("ix_datasets_status", "datasets", ["status"], unique=False)
    op.create_index("ix_datasets_imported_by", "datasets", ["imported_by"], unique=False)

    # ------------------------------------------------------------------
    # models_registry
    # ------------------------------------------------------------------
    op.create_table(
        "models_registry",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("model_type", sa.String(length=20), nullable=False),
        sa.Column("algorithm", sa.String(length=64), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("hyperparameters", sa.JSON(), nullable=True),
        sa.Column("feature_columns", sa.JSON(), nullable=True),
        sa.Column("training_time", sa.Float(), nullable=True),
        sa.Column("inference_time", sa.Float(), nullable=True),
        sa.Column("memory_usage", sa.Float(), nullable=True),
        sa.Column("model_size_bytes", sa.Integer(), nullable=True),
        sa.Column("model_path", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("trained_by", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["trained_by"],
            ["users.id"],
            name="fk_models_registry_trained_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_models_registry"),
    )
    op.create_index("ix_models_registry_model_type", "models_registry", ["model_type"], unique=False)
    op.create_index("ix_models_registry_status", "models_registry", ["status"], unique=False)

    # ------------------------------------------------------------------
    # predictions
    # ------------------------------------------------------------------
    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.String(length=64), nullable=False),
        sa.Column("ml_probability", sa.Float(), nullable=True),
        sa.Column("dl_probability", sa.Float(), nullable=True),
        sa.Column("fusion_probability", sa.Float(), nullable=True),
        sa.Column("predicted_class", sa.Boolean(), nullable=True),
        sa.Column("risk_level", sa.String(length=10), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column("context", sa.JSON(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.customer_id"],
            name="fk_predictions_customer_id_customers",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_predictions"),
    )
    op.create_index("ix_predictions_customer_id", "predictions", ["customer_id"], unique=False)
    op.create_index("ix_predictions_risk_level", "predictions", ["risk_level"], unique=False)
    op.create_index("ix_predictions_created_at", "predictions", ["created_at"], unique=False)

    # ------------------------------------------------------------------
    # prediction_explanations
    # ------------------------------------------------------------------
    op.create_table(
        "prediction_explanations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("prediction_id", sa.Integer(), nullable=False),
        sa.Column("explanation_type", sa.String(length=20), nullable=False),
        sa.Column("feature_name", sa.String(length=200), nullable=False),
        sa.Column("feature_value", sa.Text(), nullable=True),
        sa.Column("feature_contribution", sa.Float(), nullable=True),
        sa.Column("explanation_details", sa.JSON(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["prediction_id"],
            ["predictions.id"],
            name="fk_prediction_explanations_prediction_id_predictions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_prediction_explanations"),
    )
    op.create_index(
        "ix_prediction_explanations_prediction_id",
        "prediction_explanations",
        ["prediction_id"],
        unique=False,
    )
    op.create_index(
        "ix_prediction_explanations_explanation_type",
        "prediction_explanations",
        ["explanation_type"],
        unique=False,
    )

    # ------------------------------------------------------------------
    # audit_logs
    # ------------------------------------------------------------------
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_audit_logs_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_audit_logs"),
    )
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"], unique=False)
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_user_id", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index(
        "ix_prediction_explanations_explanation_type", table_name="prediction_explanations"
    )
    op.drop_index("ix_prediction_explanations_prediction_id", table_name="prediction_explanations")
    op.drop_table("prediction_explanations")

    op.drop_index("ix_predictions_created_at", table_name="predictions")
    op.drop_index("ix_predictions_risk_level", table_name="predictions")
    op.drop_index("ix_predictions_customer_id", table_name="predictions")
    op.drop_table("predictions")

    op.drop_index("ix_models_registry_status", table_name="models_registry")
    op.drop_index("ix_models_registry_model_type", table_name="models_registry")
    op.drop_table("models_registry")

    op.drop_index("ix_datasets_imported_by", table_name="datasets")
    op.drop_index("ix_datasets_status", table_name="datasets")
    op.drop_index("ix_datasets_dataset_type", table_name="datasets")
    op.drop_table("datasets")

    op.drop_index("ix_customer_texts_customer_type", table_name="customer_texts")
    op.drop_index("ix_customer_texts_text_type", table_name="customer_texts")
    op.drop_index("ix_customer_texts_customer_id", table_name="customer_texts")
    op.drop_table("customer_texts")

    op.drop_index("ix_customers_user_id", table_name="customers")
    op.drop_index("ix_customers_customer_id", table_name="customers")
    op.drop_table("customers")

    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
