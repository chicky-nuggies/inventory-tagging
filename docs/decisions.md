# Decisions

One line per decision. Newest last.

- Monorepo with `backend/` and `frontend/` and one `docker-compose.yml`.
- Backend: Python 3.13, uv, FastAPI, SQLAlchemy 2 async.
- Database: SQLite through `aiosqlite`, not Postgres. It needs no extra service and is fast enough for one store. Revisit if we need pgvector or concurrent writers.
- No Alembic yet. Tables come from `Base.metadata.create_all` at startup. Add Alembic when a deployed database needs a schema change.
- Frontend: React, TypeScript strict, Vite, TanStack Query, React Router, Vitest.
- Lint: oxlint (the Vite template default) plus prettier, instead of ESLint.
- TypeScript is pinned to 5.9 because `openapi-typescript` does not support 7 yet.
- API types are generated from the backend OpenAPI schema (`npm run gen:api`) and committed. CI fails if they are stale.
- Datetimes in API schemas use `UTCDatetime`, not a wildcard serializer on the base model, which would erase field types in the OpenAPI schema.
- The frontend calls the backend under `/api`. The Vite dev proxy strips the prefix.
