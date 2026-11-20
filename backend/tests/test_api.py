"""Tests de base de l'API : santé, authentification, rôles, import de fichiers."""

from __future__ import annotations

from tests.conftest import (
    COMPTE_CLIENT,
    MOT_DE_PASSE_DEMO,
    TABULAR_HEADER,
    encoder_csv,
)


def test_sante_et_racine(client) -> None:
    """L'API répond et documente son point d'entrée."""
    sante = client.get("/api/health")
    assert sante.status_code == 200
    assert sante.json()["status"] == "ok"

    racine = client.get("/")
    assert racine.status_code == 200
    assert racine.json()["documentation"] == "/docs"


def test_referentiels_exposes(client) -> None:
    """Les référentiels (rôles, seuils, algorithmes) sont disponibles en français."""
    response = client.get("/api/meta")
    assert response.status_code == 200
    corps = response.json()

    assert [role["value"] for role in corps["roles"]] == ["ADMIN", "ANALYST", "CLIENT"]
    assert set(corps["risk_thresholds"]) == {"medium", "high"}
    assert "logistic_regression" in [item["value"] for item in corps["ml_algorithms"]]
    assert corps["fusion_strategies"] == ["weighted", "stacking"]


def test_connexion_invalide(client) -> None:
    """Un mot de passe erroné est refusé avec un message en français."""
    response = client.post(
        "/api/auth/login",
        json={"email": COMPTE_CLIENT, "password": "mauvais_mot_de_passe"},
    )
    assert response.status_code == 401
    assert "detail" in response.json()


def test_profil_courant(client, entetes_admin) -> None:
    """Le jeton permet de récupérer le profil de l'utilisateur connecté."""
    response = client.get("/api/auth/me", headers=entetes_admin)
    assert response.status_code == 200
    assert response.json()["role"] == "ADMIN"


def test_acces_sans_jeton_refuse(client) -> None:
    """Les routes protégées exigent un jeton."""
    response = client.get("/api/datasets")
    assert response.status_code == 401


def test_un_client_ne_peut_pas_acceder_aux_jeux_de_donnees(client, entetes_client) -> None:
    """Le rôle CLIENT est exclu des routes d'analyse."""
    response = client.get("/api/datasets", headers=entetes_client)
    assert response.status_code == 403


def test_un_analyste_ne_peut_pas_gerer_les_utilisateurs(client, entetes_analyste) -> None:
    """La gestion des utilisateurs est réservée à l'administrateur."""
    response = client.get("/api/users", headers=entetes_analyste)
    assert response.status_code == 403


def test_import_refuse_si_colonnes_obligatoires_manquantes(client, entetes_analyste) -> None:
    """Un CSV incomplet est rejeté sans importer de ligne."""
    contenu = encoder_csv(
        [{"customer_id": "X1", "age": "30"}],
        ["customer_id", "age"],
    )
    response = client.post(
        "/api/datasets/import",
        headers=entetes_analyste,
        files={"file": ("incomplet.csv", contenu, "text/csv")},
        data={"dataset_type": "TABULAR", "name": "CSV incomplet"},
    )
    assert response.status_code == 200, response.text
    corps = response.json()
    assert corps["accepted_rows"] == 0
    assert corps["rejected_rows"] == 1
    assert corps["missing_columns"]


def test_import_csv_non_supporte(client, entetes_analyste) -> None:
    """Seuls les fichiers CSV sont acceptés."""
    response = client.post(
        "/api/datasets/import",
        headers=entetes_analyste,
        files={"file": ("donnees.txt", b"a,b\n1,2\n", "text/plain")},
        data={"dataset_type": "TABULAR"},
    )
    assert response.status_code == 422, response.text
    assert "CSV" in response.json()["detail"]


def test_jeu_de_donnees_importe_et_apercu(client, entetes_analyste, donnees_importees) -> None:
    """Le jeu de démonstration est importé, validé et consultable."""
    assert len(donnees_importees["customer_ids"]) == 200

    liste = client.get("/api/datasets", headers=entetes_analyste, params={"page_size": 50})
    assert liste.status_code == 200
    items = liste.json()["items"]
    assert items, "Aucun jeu de données listé."
    assert items[0]["valid_records"] > 0

    identifiant = items[0]["id"]
    apercu = client.get(f"/api/datasets/{identifiant}/preview", headers=entetes_analyste)
    assert apercu.status_code == 200
    assert apercu.json(), "L'aperçu ne doit pas être vide."

    validation = client.post(
        f"/api/datasets/{identifiant}/validate", headers=entetes_analyste
    )
    assert validation.status_code == 200
    assert validation.json()["is_valid"] is True


def test_gabarits_csv_disponibles(client, entetes_analyste) -> None:
    """Les gabarits CSV fournis sont listés."""
    response = client.get("/api/datasets/templates", headers=entetes_analyste)
    assert response.status_code == 200
    noms = [gabarit["filename"] for gabarit in response.json()]
    assert any("tabular" in nom for nom in noms)


def test_statistiques_clients(client, entetes_analyste, donnees_importees) -> None:
    """Les statistiques clients reflètent les données importées."""
    response = client.get("/api/customers/stats", headers=entetes_analyste)
    assert response.status_code == 200
    corps = response.json()
    assert corps["total_customers"] >= 200


def test_entete_csv_utilise_dans_les_tests() -> None:
    """Garde-fou : l'en-tête de test correspond bien aux colonnes attendues."""
    assert "churn_label" in TABULAR_HEADER
