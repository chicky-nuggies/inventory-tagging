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
- Captures are stateless: `POST /captures` returns item cards in the one response and stores nothing in the database or on disk. A page refresh loses the result. Storing captures becomes its own issue when we need it.
- Card images are inline base64 JPEG data URLs in the JSON response, so there is no file storage, cleanup, or file URL to serve through the `/api` proxy.
- A video is tagged from frames, not sent as video: ffmpeg takes one 720px JPEG per second and each image is sent after a `t=Ns` label so the model reads the time instead of counting frames. Videos over `max_video_seconds` (120) are rejected with 422 rather than silently truncated.
- Tagging uses Instructor with `Mode.JSON_SCHEMA`; its validator rejects a `best_frame_seconds` outside the frame range and Instructor asks the model again.
- OpenRouter is pinned to one provider from settings (`openrouter_provider`, default `alibaba`) with `allow_fallbacks: false` and `require_parameters: true`, so the structured-output settings are never silently dropped.
- Frontend design ("Stockroom bench"): restrained Operate styling in plain CSS — design tokens in `src/index.css`, CSS modules per feature, no component library; one system sans family, sage-grey bench surface, single teal accent reserved for primary actions and current selection.
