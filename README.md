# Inventory tagging

Turn a video of store shelves into tagged inventory items. This repo is the scaffold: a FastAPI backend, a React frontend and nothing else. The tagging pipeline comes later.

```
backend/    FastAPI, SQLAlchemy 2 async, SQLite
frontend/   React, TypeScript, Vite
docs/       decisions.md
```

## Run

Needs Docker.

```bash
cp backend/.env.example backend/.env   # then fill in real values
docker compose up --build
```

- Frontend: http://localhost:5173 (shows the backend health)
- API docs: http://localhost:8000/docs

## Run without Docker

```bash
# backend, needs uv
cd backend && uv sync && uv run fastapi dev app/main.py

# frontend, needs Node 22+
cd frontend && npm ci && npm run dev
```

## Test and lint

```bash
cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest
cd frontend && npm run lint && npm run test && npm run build
```

## Typed API client

After you change a backend endpoint or schema, regenerate the frontend types and commit them:

```bash
cd frontend && npm run gen:api
```

CI fails when `openapi.json` or `src/api/schema.d.ts` is out of date.

## Database

SQLite file at `backend/data/app.db` (a named volume in Docker). Tables are created at startup. There is no migration tool yet, see `docs/decisions.md`.

## Pre-commit

```bash
uv tool install pre-commit && pre-commit install
```

## CI

`.github/workflows/ci.yml` runs on pull requests and pushes to `main`. Making its two jobs (`backend`, `frontend`) required status checks on `main` is a manual step in GitHub: Settings, Branches, branch protection rule.
