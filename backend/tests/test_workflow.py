"""Tests du parcours fonctionnel : prédictions, explicabilité, évaluation,
tableaux de bord et espace client.

Ces tests s'appuient sur des modèles réellement entraînés via l'API (fixtures
``modele_ml``, ``modele_dl``, ``modele_fusion``) et sur le jeu de démonstration
importé. Aucune valeur n'est simulée : les probabilités proviennent des modèles.
"""

from __future__ import annotations

import pytest

from tests.conftest import COMPTE_CLIENT

NIVEAUX_RISQUE = {"LOW", "MEDIUM", "HIGH"}


# ---------------------------------------------------------------------------
# Fixtures de prédiction (session : on ne prédit qu'une fois par modalité)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def resultat_ml(client, entetes_analyste, modele_ml, donnees_importees) -> dict:
    identifiants = donnees_importees["customer_ids"][:40]
    reponse = client.post(
        "/api/predictions/ml",
        headers=entetes_analyste,
        json={"customer_ids": identifiants, "persist": True},
    )
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


@pytest.fixture(scope="session")
def resultat_dl(client, entetes_analyste, modele_dl, donnees_importees) -> dict:
    reponse = client.post(
        "/api/predictions/dl",
        headers=entetes_analyste,
        json={"persist": True},
    )
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


@pytest.fixture(scope="session")
def resultat_fusion(client, entetes_analyste, modele_fusion) -> dict:
    reponse = client.post(
        "/api/predictions/fusion",
        headers=entetes_analyste,
        json={"persist": True},
    )
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


# ---------------------------------------------------------------------------
# Prédictions
# ---------------------------------------------------------------------------
def test_prediction_ml(resultat_ml) -> None:
    """Le modèle ML produit des probabilités valides pour les clients demandés."""
    assert resultat_ml["count"] > 0
    assert resultat_ml["modality"] == "ML"
    for prediction in resultat_ml["predictions"]:
        assert prediction["ml_probability"] is not None
        assert 0.0 <= prediction["ml_probability"] <= 1.0
        assert prediction["risk_level"] in NIVEAUX_RISQUE


def test_prediction_dl(resultat_dl) -> None:
    """Le modèle DL prédit à partir des textes clients."""
    assert resultat_dl["count"] > 0
    assert resultat_dl["modality"] == "DL"
    for prediction in resultat_dl["predictions"]:
        assert prediction["dl_probability"] is not None
        assert 0.0 <= prediction["dl_probability"] <= 1.0


def test_prediction_fusion(resultat_fusion) -> None:
    """La fusion combine les scores ML et DL et conserve la traçabilité."""
    assert resultat_fusion["count"] > 0
    assert resultat_fusion["strategy"] == "weighted"
    assert set(resultat_fusion["models"]) == {"ml", "dl", "fusion"}

    fusionnees = [
        prediction
        for prediction in resultat_fusion["predictions"]
        if prediction["ml_probability"] is not None and prediction["dl_probability"] is not None
    ]
    assert fusionnees, "Aucune prédiction ne combine les deux modalités."
    for prediction in fusionnees:
        assert prediction["fusion_probability"] is not None
        assert prediction["risk_level"] in NIVEAUX_RISQUE


def test_liste_predictions_et_clients_a_risque(client, entetes_analyste, resultat_fusion) -> None:
    """Les prédictions persistées sont listables et filtrables."""
    liste = client.get("/api/predictions", headers=entetes_analyste, params={"page_size": 20})
    assert liste.status_code == 200
    corps = liste.json()
    assert corps["items"]
    assert corps["meta"]["total"] >= resultat_fusion["count"]

    a_risque = client.get(
        "/api/predictions/risk-customers", headers=entetes_analyste, params={"page_size": 20}
    )
    assert a_risque.status_code == 200
    lignes = a_risque.json()["items"]
    assert lignes
    assert {"prediction_id", "customer_id", "fusion_probability", "risk_level"} <= set(lignes[0])


# ---------------------------------------------------------------------------
# Explicabilité
# ---------------------------------------------------------------------------
def test_detail_prediction_et_explications(client, entetes_analyste, resultat_fusion) -> None:
    """Le détail d'une prédiction expose les modalités disponibles et les explications."""
    # On cible une prédiction qui combine les deux modalités : un client issu
    # d'un repli (données seules ou textes seuls) ne peut pas être expliqué.
    prediction = next(
        item
        for item in resultat_fusion["predictions"]
        if item["ml_probability"] is not None and item["dl_probability"] is not None
    )
    prediction_id = prediction["id"]

    detail = client.get(f"/api/predictions/{prediction_id}", headers=entetes_analyste)
    assert detail.status_code == 200
    corps = detail.json()
    assert corps["customer"]["customer_id"] == corps["customer_id"]
    assert corps["available_modalities"]

    explications = client.post(
        f"/api/explanations/predictions/{prediction_id}",
        headers=entetes_analyste,
        params={"top_k": 5},
    )
    assert explications.status_code == 200, explications.text
    contenu = explications.json()
    assert contenu["prediction_id"] == prediction_id
    assert contenu["disclaimer"]
    assert contenu["ml_explanations"] or contenu["fusion_explanations"]

    archivees = client.get(f"/api/explanations/predictions/{prediction_id}", headers=entetes_analyste)
    assert archivees.status_code == 200
    assert archivees.json()["customer_id"] == corps["customer_id"]


def test_importance_globale_shap(client, entetes_analyste, modele_ml) -> None:
    """L'importance globale des variables est calculée avec SHAP."""
    reponse = client.get("/api/explanations/global-importance", headers=entetes_analyste)
    assert reponse.status_code == 200, reponse.text
    corps = reponse.json()
    assert corps["features"]
    assert "SHAP" in corps["method"]


def test_attribution_par_token(client, entetes_analyste, resultat_dl) -> None:
    """L'attribution par token est disponible pour un client disposant de textes."""
    prediction = next(
        item for item in resultat_dl["predictions"] if item["dl_probability"] is not None
    )
    prediction_id = prediction["id"]
    reponse = client.get(
        f"/api/explanations/predictions/{prediction_id}/text",
        headers=entetes_analyste,
        params={"top_k": 5},
    )
    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["tokens"]


# ---------------------------------------------------------------------------
# Évaluation comparative
# ---------------------------------------------------------------------------
def test_evaluation_comparaison(client, entetes_analyste, modele_ml, modele_dl) -> None:
    """La comparaison ML / DL est recalculée sur une population de test commune."""
    reponse = client.get("/api/evaluation/comparison", headers=entetes_analyste)
    assert reponse.status_code == 200, reponse.text
    corps = reponse.json()

    approches = {ligne["approach"] for ligne in corps["comparison"]}
    assert {"ML", "DL"} <= approches
    assert corps["common_test_size"] > 0
    assert corps["same_test_population"] is True
    assert corps["recommended_approach"] in approches


def test_evaluation_couts(client, entetes_analyste, modele_ml, modele_dl) -> None:
    """Les coûts (temps, mémoire, taille) sont mesurés pour chaque approche."""
    reponse = client.get("/api/evaluation/costs", headers=entetes_analyste)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["rows"]
    assert set(corps["summary"]) == {"ML", "DL", "FUSION"}
    assert corps["summary"]["ML"]["count"] >= 1


# ---------------------------------------------------------------------------
# Tableaux de bord
# ---------------------------------------------------------------------------
def test_tableaux_de_bord(client, entetes_analyste, entetes_admin, entetes_client) -> None:
    """Chaque rôle accède à son tableau de bord, et à lui seul."""
    analyste = client.get("/api/dashboards/analyst", headers=entetes_analyste)
    assert analyste.status_code == 200
    assert analyste.json()["total_customers"] >= 200

    admin = client.get("/api/dashboards/admin", headers=entetes_admin)
    assert admin.status_code == 200
    assert admin.json()["total_users"] >= 3

    interdit = client.get("/api/dashboards/analyst", headers=entetes_client)
    assert interdit.status_code == 403


# ---------------------------------------------------------------------------
# Espace client
# ---------------------------------------------------------------------------
def test_espace_client_sans_exposition_de_score(
    client, entetes_admin, entetes_analyste, entetes_client, donnees_importees
) -> None:
    """L'espace client expose uniquement des informations non sensibles."""
    utilisateurs = client.get("/api/users", headers=entetes_admin, params={"page_size": 100})
    assert utilisateurs.status_code == 200
    client_user = next(
        item for item in utilisateurs.json()["items"] if item["email"] == COMPTE_CLIENT
    )

    customer_id = donnees_importees["customer_ids"][0]
    rattachement = client.post(
        f"/api/customers/{customer_id}/link-user",
        headers=entetes_analyste,
        params={"user_id": client_user["id"]},
    )
    assert rattachement.status_code == 200, rattachement.text

    profil = client.get("/api/client/profile", headers=entetes_client)
    assert profil.status_code == 200, profil.text
    corps = profil.json()
    assert corps["customer_id"] == customer_id
    assert "churn_label" not in corps
    assert not any("probab" in cle or "risk" in cle or "score" in cle for cle in corps)

    depot = client.post(
        "/api/client/texts",
        headers=entetes_client,
        json={"text_content": "Mon abonnement est trop cher.", "text_type": "COMPLAINT"},
    )
    assert depot.status_code == 201, depot.text

    retours = client.get("/api/client/texts", headers=entetes_client)
    assert retours.status_code == 200
    assert any(item["text_type"] == "COMPLAINT" for item in retours.json())

    tableau = client.get("/api/client/dashboard", headers=entetes_client)
    assert tableau.status_code == 200
    assert tableau.json()["customer_id"] == customer_id


def test_un_client_ne_peut_pas_consulter_les_predictions(client, entetes_client) -> None:
    """Les scores restent inaccessibles au rôle CLIENT."""
    assert client.get("/api/predictions", headers=entetes_client).status_code == 403
    assert client.get("/api/evaluation/comparison", headers=entetes_client).status_code == 403
    assert client.get("/api/client/profile", headers={"Authorization": "Bearer invalide"}).status_code == 401
