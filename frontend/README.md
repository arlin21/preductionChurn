# Frontend — Prédiction du désabonnement client

Interface web (React 18 + TypeScript + Vite + Tailwind CSS + Recharts + React Router)
de l'application de prédiction du désabonnement (churn) client. Le backend FastAPI
doit tourner en parallèle.

Toute l'interface est en français et n'affiche **aucune donnée simulée** : les listes
vides et les métriques indisponibles sont signalées explicitement.

## Prérequis

- Node.js 20+ et npm
- Le backend FastAPI disponible (par défaut sur `http://localhost:8000/api`)

## Configuration

Copier `.env.example` vers `.env` et adapter si nécessaire :

```bash
VITE_API_BASE_URL=http://localhost:8000/api
```

`VITE_API_BASE_URL` est la base unique des appels HTTP (préfixe `/api` inclus).
Valeur par défaut si la variable est absente : `http://localhost:8000/api`.

## Développement

```bash
npm install
npm run dev
```

L'application est alors servie sur `http://localhost:5173`.

## Compilation de production

```bash
npm run build      # vérifie les types puis génère le dossier dist/
npm run preview    # prévisualise le build sur le port 5173
```

## Docker

Le `docker-compose.yml` à la racine du projet construit ce service sur le port `5173`
et injecte l'argument de build `VITE_API_BASE_URL`.

```bash
docker compose up --build frontend
```

## Comptes de démonstration

Créés automatiquement par le backend (mot de passe : `Demo1234!`) :

| Rôle            | Identifiant             |
| --------------- | ----------------------- |
| Administrateur  | `admin@churn.local`     |
| Analyste        | `analyste@churn.local`  |
| Client          | `client@churn.local`    |
