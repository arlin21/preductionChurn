"""Génération déterministe du jeu de données de démonstration.

Ce script produit :

* ``data/templates/gabarit_tabular.csv`` : gabarit CSV des données structurées ;
* ``data/templates/gabarit_text.csv`` : gabarit CSV des données textuelles ;
* ``data/demo/clients_structures.csv`` : jeu structuré de démonstration ;
* ``data/demo/textes_clients.csv`` : textes de démonstration.

Les données sont **entièrement synthétiques** et clairement identifiées comme
telles. Elles sont générées par relation statistique : la probabilité de
désabonnement dépend réellement des variables structurées et des textes, ce
qui permet d'entraîner puis d'évaluer les modèles sur un signal vérifiable.
Le tirage est reproductible (graine fixée).

Usage :
    python scripts/generate_demo_data.py [--customers 800] [--seed 42]
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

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

GENDERS = ["Homme", "Femme"]
CONTRACT_TYPES = ["Mensuel", "Un an", "Deux ans"]
PAYMENT_METHODS = ["Carte bancaire", "Virement", "Prélèvement automatique", "Chèque"]
INTERNET_SERVICES = ["Fibre", "ADSL", "Câble", "Aucun"]

# Textes négatifs : signal de désabonnement (insatisfaction, résiliation).
NEGATIVE_TEXTS = [
    "Je suis très déçu, la connexion est instable et le service client ne répond jamais.",
    "Le tarif a augmenté sans aucune justification, je vais résilier mon abonnement.",
    "Facturation erronée depuis trois mois et personne ne corrige le problème.",
    "Impossible de travailler correctement, les coupures sont quotidiennes.",
    "Le support technique me fait tourner en rond depuis des semaines, je veux partir.",
    "Je souhaite résilier, le service ne correspond plus du tout à mes besoins.",
    "Prestation très en dessous de mes attentes, je cherche un autre opérateur.",
    "Encore une panne aujourd'hui, c'est la quatrième ce mois-ci.",
    "On m'a facturé des options que je n'ai jamais demandées.",
    "Aucun suivi de ma réclamation, je suis extrêmement mécontent.",
    "La qualité du réseau se dégrade, je ne recommande pas du tout.",
    "Je vais changer d'opérateur dès la fin de mon engagement.",
    "Le service est devenu trop cher pour ce qu'il propose réellement.",
    "Mes appels sont coupés en permanence, c'est inacceptable.",
    "Trois semaines sans connexion, aucune compensation proposée.",
    "Le conseiller a raccroché au nez, je suis furieux.",
    "Je demande la résiliation immédiate de mon contrat.",
    "Débit très faible le soir, impossible de regarder une vidéo correctement.",
    "Les engagements de débit ne sont jamais respectés.",
    "Je regrette vraiment d'avoir choisi cet opérateur.",
]

# Textes positifs : satisfaction, fidélité.
POSITIVE_TEXTS = [
    "Service client réactif et efficace, je recommande vivement.",
    "La connexion est rapide et parfaitement stable depuis plusieurs mois.",
    "Très satisfait de mon abonnement, excellent rapport qualité-prix.",
    "Installation rapide et technicien très professionnel, merci.",
    "Aucun problème depuis un an, je suis pleinement satisfait.",
    "Le support a résolu ma question en quelques minutes.",
    "Très bon suivi commercial, je renouvelle mon abonnement avec plaisir.",
    "Le débit est conforme à ce qui était annoncé.",
    "Équipe à l'écoute et vraiment arrangeante, un grand merci.",
    "Le service correspond exactement à mes attentes.",
    "Je recommande cet opérateur à mon entourage sans hésiter.",
    "Excellente qualité de service, je suis client depuis des années.",
    "La facturation est claire et sans surprise, c'est appréciable.",
    "Rapport qualité-prix très intéressant pour cette offre.",
    "Assistant technique patient et compétent, problème résolu.",
]

NEUTRAL_TEXTS = [
    "Je voudrais connaître les modalités de changement d'option tarifaire.",
    "Ma facture du mois semble différente de d'habitude, pouvez-vous vérifier ?",
    "Comment activer le contrôle parental sur ma box ?",
    "Je souhaite mettre à jour mon adresse de facturation.",
    "Quels sont les délais pour un déménagement de ligne ?",
    "J'ai une question sur les frais de résiliation anticipée.",
]

TEXT_TYPES = ["REVIEW", "COMPLAINT", "SUPPORT_TICKET"]


def _sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def _churn_probability(row: dict[str, object]) -> float:
    """Probabilité de désabonnement issue d'une relation logistique explicite."""
    score = -0.4
    score += {"Mensuel": 1.6, "Un an": 0.2, "Deux ans": -1.1}[str(row["contract_type"])]
    score += -0.045 * float(row["tenure"])
    score += 0.022 * (float(row["monthly_charges"]) - 60.0)
    score += 0.42 * float(row["number_of_complaints"])
    score += {"Fibre": 0.35, "ADSL": 0.1, "Câble": -0.2, "Aucun": -0.6}[str(row["internet_service"])]
    score += {
        "Prélèvement automatique": 0.3,
        "Virement": 0.05,
        "Carte bancaire": -0.15,
        "Chèque": 0.25,
    }[str(row["payment_method"])]
    score += 0.012 * (float(row["age"]) - 45.0)
    return _sigmoid(score)


def build_customers(count: int, rng: random.Random) -> list[dict[str, object]]:
    customers: list[dict[str, object]] = []
    for index in range(1, count + 1):
        tenure = round(rng.uniform(0, 72), 1)
        monthly = round(rng.uniform(19.99, 119.99), 2)
        row: dict[str, object] = {
            "customer_id": f"C{index:04d}",
            "age": rng.randint(18, 78),
            "gender": rng.choice(GENDERS),
            "tenure": tenure,
            "monthly_charges": monthly,
            "contract_type": rng.choice(CONTRACT_TYPES),
            "payment_method": rng.choice(PAYMENT_METHODS),
            "internet_service": rng.choice(INTERNET_SERVICES),
            "number_of_complaints": min(rng.choices(range(0, 9), weights=[22, 20, 17, 14, 11, 8, 5, 2, 1])[0], 8),
        }
        # Le montant total cumulé est cohérent avec l'ancienneté et la mensualité.
        noise = rng.uniform(0.9, 1.1)
        row["total_charges"] = round(float(tenure) * float(monthly) * noise, 2)

        probability = _churn_probability(row)
        row["churn_label"] = 1 if rng.random() < probability else 0
        customers.append(row)
    return customers


def build_texts(customers: list[dict[str, object]], rng: random.Random) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for customer in customers:
        churn = int(customer["churn_label"])  # type: ignore[arg-type]
        complaints = int(customer["number_of_complaints"])  # type: ignore[arg-type]
        text_count = rng.choices([0, 1, 2, 3, 4], weights=[6, 30, 32, 22, 10])[0]
        if complaints >= 3 and text_count < 2:
            text_count = 2

        for _ in range(text_count):
            draw = rng.random()
            if churn == 1:
                # Client à risque : majorité de retours négatifs.
                if draw < 0.75:
                    content, text_type = rng.choice(NEGATIVE_TEXTS), rng.choice(
                        ["COMPLAINT", "REVIEW", "SUPPORT_TICKET"]
                    )
                elif draw < 0.92:
                    content, text_type = rng.choice(NEUTRAL_TEXTS), "SUPPORT_TICKET"
                else:
                    content, text_type = rng.choice(POSITIVE_TEXTS), "REVIEW"
            else:
                if draw < 0.72:
                    content, text_type = rng.choice(POSITIVE_TEXTS), "REVIEW"
                elif draw < 0.94:
                    content, text_type = rng.choice(NEUTRAL_TEXTS), rng.choice(
                        ["SUPPORT_TICKET", "REVIEW"]
                    )
                else:
                    content, text_type = rng.choice(NEGATIVE_TEXTS), rng.choice(
                        ["COMPLAINT", "SUPPORT_TICKET"]
                    )

            rows.append(
                {
                    "customer_id": str(customer["customer_id"]),
                    "text_content": content,
                    "text_type": text_type,
                }
            )
    return rows


def _write_csv(path: Path, header: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_templates() -> None:
    tabular_example = [
        {
            "customer_id": "C0001",
            "age": 34,
            "gender": "Femme",
            "tenure": 12.0,
            "monthly_charges": 49.99,
            "total_charges": 599.88,
            "contract_type": "Un an",
            "payment_method": "Carte bancaire",
            "internet_service": "Fibre",
            "number_of_complaints": 1,
            "churn_label": 0,
        },
        {
            "customer_id": "C0002",
            "age": 58,
            "gender": "Homme",
            "tenure": 3.0,
            "monthly_charges": 89.5,
            "total_charges": 268.5,
            "contract_type": "Mensuel",
            "payment_method": "Prélèvement automatique",
            "internet_service": "ADSL",
            "number_of_complaints": 5,
            "churn_label": 1,
        },
    ]
    text_example = [
        {
            "customer_id": "C0001",
            "text_content": "Service client réactif et efficace, je recommande.",
            "text_type": "REVIEW",
        },
        {
            "customer_id": "C0002",
            "text_content": "Le tarif a augmenté sans justification, je vais résilier.",
            "text_type": "COMPLAINT",
        },
    ]
    _write_csv(DATA_DIR / "templates" / "gabarit_tabular.csv", TABULAR_HEADER, tabular_example)
    _write_csv(DATA_DIR / "templates" / "gabarit_text.csv", TEXT_HEADER, text_example)


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère le jeu de données de démonstration.")
    parser.add_argument("--customers", type=int, default=800, help="Nombre de clients à générer.")
    parser.add_argument("--seed", type=int, default=42, help="Graine aléatoire (reproductibilité).")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    customers = build_customers(args.customers, rng)
    texts = build_texts(customers, rng)

    _write_csv(
        DATA_DIR / "demo" / "clients_structures.csv",
        TABULAR_HEADER,
        customers,
    )
    _write_csv(DATA_DIR / "demo" / "textes_clients.csv", TEXT_HEADER, texts)
    write_templates()

    churners = sum(int(row["churn_label"]) for row in customers)
    print(f"Clients générés : {len(customers)} (désabonnés : {churners}, taux : {churners / len(customers):.1%})")
    print(f"Textes générés : {len(texts)}")
    print(f"Répertoire de sortie : {DATA_DIR}")


if __name__ == "__main__":
    main()
