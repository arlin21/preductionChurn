"""Configuration des tests du backend.

Les tests s'exécutent sur une base **SQLite dédiée** (fichier local) afin de ne
jamais toucher à PostgreSQL. Les routes sont exercées via ``TestClient``, donc
réellement, avec l'authentification JWT et les contrôles de rôle.

Lancement :
    python -m pytest -q
"""

from __future__ import annotations

import csv
import io
import os
import pathlib
import time
from typing import Any, Iterable, Sequence

import pytest

# ---------------------------------------------------------------------------
# Environnement de test (doit être défini AVANT l'import de l'application)
# ---------------------------------------------------------------------------
TEST_DIR = pathlib.Path(__file__).resolve().parent
TEST_DB = TEST_DIR / "churn_test.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DB.as_posix()}?check_same_thread=false"
os.environ["SECRET_KEY"] = "cle_de_test_non_sensible"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEMO_ACCOUNTS"] = "true"
os.environ["DEMO_PASSWORD"] = "Demo1234!"

PROJECT_ROOT = TEST_DIR.parents[1]
DEMO_DIR = PROJECT_ROOT / "data" / "demo"
DEMO_TABULAR = DEMO_DIR / "clients_structures.csv"
DEMO_TEXTS = DEMO_DIR / "textes_clients.csv"

MOT_DE_PASSE_DEMO = "Demo1234!"
COMPTE_ADMIN = "admin@churn-demo.fr"
COMPTE_ANALYSTE = "analyste@churn-demo.fr"
COMPTE_CLIENT = "client@churn-demo.fr"

TABULAR_HEADER = [
    "customer_id",
    "age",
    "gender",
    "tenure",
    "monthly_charges",
    "total_charges",
    "contract_type",
    "payment_method",
    "internet_service",
    "number_of_complaints",
    "churn_label",
]
TEXT_HEADER = ["customer_id", "text_content", "text_type"]

# Nombre de clients utilisés pour les tests (sous-ensemble du jeu de démonstration).
ECHANTILLON_CLIENTS = 200

# Hyperparamètres DL réduits : les tests doivent être rapides.
HYPERPARAMETRES_DL_TEST = {
    "embedding_dim": 32,
    "hidden_dim": 32,
    "num_layers": 1,
    "epochs": 3,
    "patience": 2,
    "batch_size": 32,
}


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------
def lire_csv(path: pathlib.Path, limite: int | None = None) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return rows[:limite] if limite else rows


def encoder_csv(rows: Iterable[dict[str, Any]], fieldnames: Sequence[str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(fieldnames))
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def attendre_job(
    client, headers: dict[str, str], url: str, timeout: float = 900.0, intervalle: float = 1.0
) -> dict[str, Any]:
    """Interroge une tâche longue jusqu'à son terme."""
    deadline = time.monotonic() + timeout
    dernier: dict[str, Any] = {}
    while time.monotonic() < deadline:
        response = client.get(url, headers=headers)
        assert response.status_code == 200, response.text
        dernier = response.json()
        if dernier.get("status") in {"SUCCEEDED", "FAILED"}:
            return dernier
        time.sleep(intervalle)
    raise AssertionError(f"La tâche {url} n'a pas abouti dans le délai imparti ({dernier}).")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def client():
    """Client de test FastAPI (le « lifespan » crée les tables et les comptes)."""
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def connexion(client):
    """Retourne les en-têtes d'authentification pour un compte donné."""

    def _connexion(email: str, mot_de_passe: str = MOT_DE_PASSE_DEMO) -> dict[str, str]:
        response = client.post(
            "/api/auth/login", json={"email": email, "password": mot_de_passe}
        )
        assert response.status_code == 200, response.text
        jeton = response.json()["access_token"]
        return {"Authorization": f"Bearer {jeton}"}

    return _connexion


@pytest.fixture(scope="session")
def entetes_admin(connexion) -> dict[str, str]:
    return connexion(COMPTE_ADMIN)


@pytest.fixture(scope="session")
def entetes_analyste(connexion) -> dict[str, str]:
    return connexion(COMPTE_ANALYSTE)


@pytest.fixture(scope="session")
def entetes_client(connexion) -> dict[str, str]:
    return connexion(COMPTE_CLIENT)


@pytest.fixture(scope="session")
def donnees_importees(client, entetes_analyste) -> dict[str, Any]:
    """Importe un sous-ensemble réel du jeu de démonstration via l'API."""
    assert DEMO_TABULAR.exists(), (
        "Jeu de démonstration absent. Lancez : python scripts/generate_demo_data.py"
    )
    lignes = lire_csv(DEMO_TABULAR, ECHANTILLON_CLIENTS)
    identifiants = {ligne["customer_id"] for ligne in lignes}
    textes = [
        ligne
        for ligne in lire_csv(DEMO_TEXTS)
        if ligne["customer_id"] in identifiants
    ][:600]
    assert lignes and textes, "Le jeu de démonstration est vide."

    reponse = client.post(
        "/api/datasets/import",
        headers=entetes_analyste,
        files={"file": ("clients_demo.csv", encoder_csv(lignes, TABULAR_HEADER), "text/csv")},
        data={"dataset_type": "TABULAR", "name": "Clients de test"},
    )
    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["accepted_rows"] == len(lignes)

    reponse = client.post(
        "/api/datasets/import",
        headers=entetes_analyste,
        files={"file": ("textes_demo.csv", encoder_csv(textes, TEXT_HEADER), "text/csv")},
        data={"dataset_type": "TEXT", "name": "Textes de test"},
    )
    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["accepted_rows"] > 0

    return {
        "customer_ids": [ligne["customer_id"] for ligne in lignes],
        "textes": len(textes),
    }


@pytest.fixture(scope="session")
def modele_ml(client, entetes_analyste, donnees_importees) -> dict[str, Any]:
    """Entraîne réellement un modèle ML (Random Forest) via l'API."""
    reponse = client.post(
        "/api/models/ml/train",
        headers=entetes_analyste,
        json={"algorithm": "random_forest", "test_size": 0.2, "validation_size": 0.1},
    )
    assert reponse.status_code == 200, reponse.text
    job_id = reponse.json()["job_id"]
    job = attendre_job(client, entetes_analyste, f"/api/models/jobs/{job_id}")
    assert job["status"] == "SUCCEEDED", job.get("error")
    return job["result"]


@pytest.fixture(scope="session")
def modele_dl(client, entetes_analyste, donnees_importees, modele_ml) -> dict[str, Any]:
    """Entraîne réellement un modèle DL (BiLSTM) via l'API."""
    reponse = client.post(
        "/api/models/dl/train",
        headers=entetes_analyste,
        json={
            "algorithm": "bilstm",
            "test_size": 0.2,
            "validation_size": 0.1,
            "hyperparameters": HYPERPARAMETRES_DL_TEST,
        },
    )
    assert reponse.status_code == 200, reponse.text
    job_id = reponse.json()["job_id"]
    job = attendre_job(client, entetes_analyste, f"/api/models/jobs/{job_id}")
    assert job["status"] == "SUCCEEDED", job.get("error")
    return job["result"]


@pytest.fixture(scope="session")
def modele_fusion(client, entetes_analyste, modele_ml, modele_dl) -> dict[str, Any]:
    """Entraîne réellement un modèle de fusion pondérée via l'API."""
    reponse = client.post(
        "/api/models/fusion/train",
        headers=entetes_analyste,
        json={
            "strategy": "weighted",
            "ml_model_id": modele_ml["best_model_id"],
            "dl_model_id": modele_dl["model_id"],
        },
    )
    assert reponse.status_code == 200, reponse.text
    job_id = reponse.json()["job_id"]
    job = attendre_job(client, entetes_analyste, f"/api/models/jobs/{job_id}")
    assert job["status"] == "SUCCEEDED", job.get("error")
    return job["result"]
