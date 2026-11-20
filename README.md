# Prédiction du désabonnement client (Churn) — ML, Deep Learning et Fusion

Application web complète de prédiction du désabonnement client. Elle compare
**trois approches** sur une même population de test :

| Approche | Entrées | Modèles |
| --- | --- | --- |
| **Machine Learning (ML)** | Données structurées (contrat, ancienneté, facturation, réclamations…) | Régression logistique, Random Forest, XGBoost |
| **Deep Learning (DL)** | Textes clients (avis, réclamations, tickets) | BiLSTM avec attention |
| **Fusion** | Scores ML + DL | Pondération (α sélectionné sur validation) ou *stacking* |

L'objectif scientifique est de comparer les approches **en performance**
(accuracy, précision, rappel, F1, ROC-AUC, PR-AUC) **et en coût**
(temps d'entraînement, temps d'inférence, mémoire, taille des artefacts).

> **Intégrité des résultats.** Aucune métrique n'est inventée. Les métriques
> indéfinies (par exemple un ROC-AUC avec une seule classe présente) sont
> renvoyées à `null` et signalées. Les probabilités proviennent toujours de
> modèles réellement entraînés ; en l'absence d'une modalité, la fusion
> effectue un **repli documenté** (`ml_only` / `dl_only`) au lieu de fabriquer
> une valeur.

---

## 1. Fonctionnalités

### Rôles
- **ADMIN** — gestion des utilisateurs, rattachement client/utilisateur, tableau de bord administrateur.
- **ANALYST** — import des données, préparation, entraînement ML/DL/fusion, prédictions, explicabilité, évaluation comparative, tableau de bord analyste.
- **CLIENT** — espace personnel : profil, dépôt de retours textuels, tableau de bord. **Aucun score, probabilité ou explication n'est exposé au client.**

### Modules
1. **Jeux de données** — import CSV (détection d'encodage et de séparateur), gabarits fournis, aperçu, validation, historique, préparation (tâche longue).
2. **Modèles** — entraînement ML (1 algorithme ou tous), DL (BiLSTM), fusion ; sélection automatique du meilleur modèle ML (F1 puis ROC-AUC) ; activation, suppression, suivi des tâches.
3. **Prédictions** — ML seul, DL seul, fusion ; persistance, liste filtrable, clients à risque, détail par prédiction.
4. **Explicabilité** — SHAP (ML), occlusion par token (DL), décomposition des contributions (fusion), importance globale des variables.
5. **Évaluation** — recalcul des métriques sur la **population de test commune**, recommandation d'approche argumentée, comparaison des coûts.
6. **Tableaux de bord** — vues distinctes par rôle, avec graphiques (Recharts).

L'interface utilisateur est **entièrement en français**.

---

## 2. Architecture

```
customer-churn-prediction/
├── backend/                  # API FastAPI (Python)
│   ├── app/
│   │   ├── api/              # routes, dépendances (auth/roles), tâches de fond
│   │   ├── core/             # configuration, constantes, sécurité, métriques, seuils
│   │   ├── database/         # moteur et sessions SQLAlchemy 2.0
│   │   ├── models/           # entités ORM (users, customers, datasets, models, predictions…)
│   │   ├── repositories/     # accès aux données
│   │   ├── schemas/          # schémas Pydantic v2
│   │   ├── services/         # logique métier (ML, DL, fusion, prédiction, évaluation…)
│   │   ├── ml/ dl/ fusion/   # entraînement et prédiction par approche
│   │   ├── explainability/   # SHAP, occlusion, contributions de fusion
│   │   ├── evaluation/       # comparaison sur population commune, coûts
│   │   └── main.py           # point d'entrée + gestion d'erreurs en français
│   ├── migrations/           # Alembic (env.py + migration initiale)
│   ├── scripts/              # generate_demo_data.py, seed.py
│   ├── tests/                # pytest (API + parcours fonctionnel)
│   └── Dockerfile
├── frontend/                 # Interface React + TypeScript + Vite
│   ├── src/components/       # UI (Card, Table, Dialog, Tabs…) et layout
│   ├── src/context/          # authentification (JWT)
│   ├── src/lib/              # client API typé, formatage fr-FR, libellés
│   ├── src/pages/            # 14 pages (français)
│   └── Dockerfile
├── data/
│   ├── demo/                 # jeu de démonstration (généré, synthétique)
│   └── templates/            # gabarits CSV d'import
├── storage/                  # artefacts de modèles, rapports (créé à l'exécution)
├── docker-compose.yml        # PostgreSQL + backend + frontend
└── .env.example
```

**Pile technique** — Backend : FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2,
PostgreSQL, PyJWT, Argon2, scikit-learn, XGBoost, PyTorch, SHAP.
Frontend : React 18, TypeScript, Vite, Tailwind CSS, Recharts.

---

## 3. Démarrage avec Docker (recommandé)

Prérequis : Docker Desktop (ou moteur Docker) en fonctionnement.

```bash
cp .env.example .env          # adapter si nécessaire (SECRET_KEY, mots de passe)
docker compose up --build
```

| Service | URL |
| --- | --- |
| Interface web | http://localhost:5173 |
| API | http://localhost:8000 |
| Documentation interactive | http://localhost:8000/docs |

Au premier démarrage, le backend crée les tables et les **comptes de
démonstration**. Les répertoires `./data` et `./storage` sont montés dans le
conteneur.

Pour arrêter : `docker compose down` (ajouter `-v` pour supprimer aussi le
volume PostgreSQL).

---

## 4. Démarrage local (hors Docker)

### Prérequis
- Python 3.11+ (le venv de développement utilisé ici : Python 3.13)
- Node.js 18+
- Une instance PostgreSQL accessible (ou le service `db` de Docker Compose :
  `docker compose up -d db`)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate                  # Windows
# source .venv/bin/activate             # Linux / macOS
pip install -r requirements.txt

cp .env.example .env                    # renseigner DATABASE_URL
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev                             # http://localhost:5173
```

Le frontend lit `VITE_API_BASE_URL` (par défaut `http://localhost:8000/api`,
voir `frontend/.env.example`).

---

## 5. Comptes de démonstration

Créés automatiquement au démarrage (désactivables via `SEED_DEMO_ACCOUNTS=false`).
Le mot de passe est configurable par `DEMO_PASSWORD`.

| Rôle | Identifiant | Mot de passe |
| --- | --- | --- |
| Administrateur | `admin@churn-demo.fr` | `Demo1234!` |
| Analyste | `analyste@churn-demo.fr` | `Demo1234!` |
| Client | `client@churn-demo.fr` | `Demo1234!` |

Ces comptes sont **strictement destinés à la démonstration**.

---

## 6. Données de démonstration

Le jeu de démonstration est **synthétique et généré de façon déterministe**
(graine fixée) par `backend/scripts/generate_demo_data.py` :

```bash
cd backend
python scripts/generate_demo_data.py --customers 800 --seed 42
```

Il produit :
- `data/demo/clients_structures.csv` — clients avec une étiquette de
  désabonnement construite à partir d'une **relation logistique explicite**
  (type de contrat, ancienneté, réclamations, service Internet, mode de
  paiement, âge) ;
- `data/demo/textes_clients.csv` — retours textuels français corrélés au
  risque (les clients à risque reçoivent majoritairement des retours négatifs).

Ces données servent uniquement à **démontrer le fonctionnement de la chaîne
complète**. Elles ne remplacent pas des données réelles et ne doivent pas être
présentées comme des résultats expérimentaux.

Pour initialiser la base (comptes + import du jeu de démonstration + rattachement
du compte client) :

```bash
cd backend
python scripts/seed.py
```

### Gabarits d'import
`data/templates/gabarit_tabular.csv` et `data/templates/gabarit_text.csv`
décrivent les colonnes attendues. Colonnes obligatoires (données structurées) :
`customer_id`, `age`, `gender`, `tenure`, `monthly_charges`, `total_charges`,
`contract_type`, `payment_method`, `internet_service`, `number_of_complaints`,
`churn_label`.

---

## 7. Migrations de base de données

La migration initiale (`backend/migrations/versions/0001_initial.py`) crée
l'ensemble des tables. Les tables sont également créées au démarrage lorsque
`AUTO_CREATE_TABLES=true` (pratique pour la démonstration).

```bash
cd backend
alembic upgrade head                    # appliquer les migrations
alembic revision --autogenerate -m "…"  # créer une nouvelle révision
alembic downgrade -1                    # revenir en arrière
```

---

## 8. Tests

Les tests s'exécutent sur une base **SQLite dédiée** (fichier local, détruit au
démarrage) et exercent réellement les routes via `TestClient` — authentification
JWT, contrôle des rôles, import CSV, **entraînements ML/DL/fusion**, prédictions,
explicabilité, évaluation et espace client.

```bash
cd backend
python -m pytest -q
```

Les hyperparamètres du modèle DL y sont réduits pour accélérer l'exécution ; les
entraînements restent réels.

---

## 9. API

Documentation interactive : http://localhost:8000/docs — préfixe : `/api`.

| Domaine | Routes principales |
| --- | --- |
| Métadonnées | `GET /api/health`, `GET /api/meta` |
| Authentification | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` |
| Utilisateurs *(ADMIN)* | `GET/POST /api/users`, `GET/PATCH/DELETE /api/users/{id}`, `GET /api/users/stats` |
| Clients *(ANALYST, ADMIN)* | `GET /api/customers`, `GET /api/customers/{id}`, `GET /api/customers/stats`, `POST /api/customers/{id}/link-user` |
| Jeux de données *(ANALYST, ADMIN)* | `POST /api/datasets/import`, `GET /api/datasets`, `GET /api/datasets/templates`, `POST /api/datasets/{id}/validate`, `POST /api/datasets/preprocess` |
| Modèles *(ANALYST, ADMIN)* | `POST /api/models/ml/train`, `POST /api/models/dl/train`, `POST /api/models/fusion/train`, `GET /api/models`, `POST /api/models/{id}/activate`, `GET /api/models/jobs/{job_id}` |
| Prédictions *(ANALYST, ADMIN)* | `POST /api/predictions/ml`, `POST /api/predictions/dl`, `POST /api/predictions/fusion`, `GET /api/predictions`, `GET /api/predictions/risk-customers` |
| Explicabilité *(ANALYST, ADMIN)* | `GET /api/explanations/global-importance`, `GET/POST /api/explanations/predictions/{id}`, `GET /api/explanations/predictions/{id}/text` |
| Évaluation *(ANALYST, ADMIN)* | `GET /api/evaluation/comparison`, `GET /api/evaluation/costs` |
| Tableaux de bord | `GET /api/dashboards/analyst`, `GET /api/dashboards/admin`, `GET /api/dashboards/client` |
| Espace client *(CLIENT)* | `GET/PUT /api/client/profile`, `GET/POST /api/client/texts`, `GET /api/client/dashboard` |

Les tâches longues (préparation, entraînements) sont **asynchrones** : la réponse
contient un `job_id` à interroger (`GET /api/models/jobs/{job_id}` ou
`GET /api/datasets/preprocess/{job_id}`).

---

## 10. Méthodologie et limites

- **Anti-fuite de données** — l'imputation (médiane/mode), l'encodage *one-hot*
  et la standardisation sont ajustés **uniquement sur le jeu d'entraînement**,
  puis appliqués à la validation et au test.
- **Découpage** — stratifié en entraînement / validation / test. La sélection du
  meilleur modèle ML et le choix de α pour la fusion se font sur la validation,
  jamais sur le test.
- **Population de test commune** — la comparaison ML / DL / fusion est recalculée
  **sur les mêmes clients** (ceux disposant à la fois de données structurées, de
  textes et d'une étiquette). Si cette population est trop réduite (< 30 clients),
  une limitation est signalée explicitement.
- **Métriques indéfinies** — renvoyées à `null` plutôt qu'estimées.
- **Explicabilité** — les contributions décrivent l'influence des variables sur le
  score du modèle ; elles **ne constituent pas une preuve de causalité**.
- **Texte et Deep Learning** — l'architecture retenue est un BiLSTM entraîné de
  bout en bout (vocabulaire construit sur le jeu d'entraînement), sans modèle
  préentraîné externe.
- **Données de démonstration** — synthétiques (voir section 6).

---

## 11. Sécurité

- Mots de passe hachés avec **Argon2** ; authentification par **JWT** (Bearer).
- Contrôle des rôles sur chaque route ; l'espace client n'expose jamais les
  scores ni les étiquettes.
- Journalisation d'audit des actions sensibles (entraînements, prédictions,
  modifications de profil, gestion des utilisateurs).
- Avant toute mise en production : définir un `SECRET_KEY` long et aléatoire,
  des mots de passe PostgreSQL robustes et désactiver les comptes de
  démonstration (`SEED_DEMO_ACCOUNTS=false`).
