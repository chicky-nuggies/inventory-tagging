# Inventory tagging

Turn a video of clothes being taken out and shown one at a time into tagged inventory items. Upload the video on the Captures page and you get one card per item — the frame that shows it best, a name, a description and a category. Items are saved in SQLite with their category and listed on the Inventory page, where they can be searched, filtered, edited and deleted. Tagging needs an OpenRouter API key in `backend/.env` (see `backend/.env.example`).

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
# backend, needs uv and ffmpeg (FFmpeg is installed in the Docker image)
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

## Search

`GET /captures/items?search=` uses an SQLite FTS5 index (`item_search`) over name, category and description, with porter stemming. Every word must match, and the last word also matches as a prefix, so "jack" finds "jacket". Text in the middle of a word does not match: "irt" does not find "shirt". With `sort=relevance` (the Inventory page's default, "Best match"), items whose name matches come first, then the rest by BM25. Without a search, relevance lists newest first. Synonyms and spelling variants (grey/gray, tee/t-shirt) are expanded when a user searches, from `SYNONYM_GROUPS` in `backend/app/captures/search.py`. Add a group there; no reindex is needed. The index and its triggers are created at startup, and items saved before the index existed are indexed then.

## Tracing

Tagging is traced to Langfuse when both `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set in `backend/.env` (see `backend/.env.example`); without them tracing is disabled and the app runs as before. Each upload is one `tag-clothing-items` trace with `extract-frames` and `identify-clothing-items` (generation: model, token usage, prompt, frames as media, and the identified items) observations, tagged `inventory-tagging` and `captures`, in `LANGFUSE_ENVIRONMENT` (default `development`). Set `LANGFUSE_BASE_URL` for a non-EU cloud region or a self-hosted Langfuse.

## Database

SQLite file at `backend/data/app.db` (a named volume in Docker). Tables are created at startup. There is no migration tool yet, see `docs/decisions.md`.

## Pre-commit

```bash
uv tool install pre-commit && pre-commit install
```

## CI

`.github/workflows/ci.yml` runs on pull requests and pushes to `main`. Making its two jobs (`backend`, `frontend`) required status checks on `main` is a manual step in GitHub: Settings, Branches, branch protection rule.
