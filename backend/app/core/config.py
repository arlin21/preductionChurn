"""Configuration centrale de l'application (lue depuis les variables d'environnement)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Racine du dossier backend (…/customer-churn-prediction/backend)
BACKEND_ROOT = Path(__file__).resolve().parents[2]
# Racine du projet (…/customer-churn-prediction)
PROJECT_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    """Paramètres applicatifs.

    Les valeurs sont surchargées par les variables d'environnement puis par
    les fichiers ``.env`` (racine du projet et dossier backend).
    """

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application -------------------------------------------------
    APP_NAME: str = "Prédiction du désabonnement client"
    API_PREFIX: str = "/api"
    DEBUG: bool = False

    # --- Base de données ---------------------------------------------
    DATABASE_URL: str = "postgresql+psycopg2://churn:churn_password@localhost:5432/churn_db"
    AUTO_CREATE_TABLES: bool = True

    # --- Sécurité ------------------------------------------------------
    SECRET_KEY: str = "change_me_en_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # --- CORS ---------------------------------------------------------
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Répertoires de travail ---------------------------------------
    STORAGE_DIR: str = str(PROJECT_ROOT / "storage")
    DATA_DIR: str = str(PROJECT_ROOT / "data")

    # --- Import de fichiers -------------------------------------------
    MAX_UPLOAD_SIZE_MB: int = 50

    # --- Seuils de risque ---------------------------------------------
    RISK_THRESHOLD_MEDIUM: float = 0.35
    RISK_THRESHOLD_HIGH: float = 0.65

    # --- Données de démonstration -------------------------------------
    SEED_DEMO_ACCOUNTS: bool = True
    DEMO_PASSWORD: str = "Demo1234!"

    # --- Fusion -------------------------------------------------------
    FUSION_DEFAULT_ALPHA: float = 0.5
    FUSION_DEFAULT_BETA: float = 0.5

    @field_validator("SECRET_KEY")
    @classmethod
    def _secret_key_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("SECRET_KEY ne peut pas être vide.")
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # --- Chemins dérivés ----------------------------------------------
    @property
    def storage_path(self) -> Path:
        return Path(self.STORAGE_DIR).resolve()

    @property
    def data_path(self) -> Path:
        return Path(self.DATA_DIR).resolve()

    @property
    def models_path(self) -> Path:
        return self.storage_path / "models"

    @property
    def reports_path(self) -> Path:
        return self.storage_path / "reports"

    @property
    def datasets_path(self) -> Path:
        return self.storage_path / "datasets"

    @property
    def templates_path(self) -> Path:
        return self.data_path / "templates"

    def ensure_directories(self) -> None:
        """Crée les répertoires de travail s'ils n'existent pas."""
        for path in (
            self.storage_path,
            self.models_path,
            self.reports_path,
            self.datasets_path,
            self.data_path,
            self.templates_path,
        ):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
