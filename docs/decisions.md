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
- Captures and items are saved in SQLite (`capture` and `item` tables), images as BLOB columns.
- Items have no category: the tagging model returns only name, description and best frame, and there is no category column, filter or counts endpoint. The local database was migrated by dropping `item.category` and recreating the FTS index over name and description only (one-off SQL; nothing is deployed yet).
- Card images are inline base64 JPEG data URLs in the JSON response, so there is no file storage, cleanup, or file URL to serve through the `/api` proxy.
- The inventory list returns item summaries without image bytes; each item's JPEG is served by `GET /captures/items/{id}/image`, revalidated by content ETag (never immutable: SQLite recycles ids on pre-AUTOINCREMENT databases, so a bare id URL must not be trusted forever) and requested by the frontend with `?v=<created_at>`. New tables use `sqlite_autoincrement` so ids are not recycled. The upload response still embeds base64 images.
- `item.updated_at` was added after the first release by an idempotent startup `ALTER TABLE` (backfilled from `created_at`), because `create_all` never adds columns. Swap this for Alembic when the next schema change lands.
- A video is tagged from frames, not sent as video: ffmpeg takes one 720px JPEG per second and each image is sent after a `t=Ns` label so the model reads the time instead of counting frames. Videos over `max_video_seconds` (300) are rejected with 422 rather than silently truncated.
- Tagging uses Instructor with `Mode.JSON_SCHEMA`; its validator rejects a `best_frame_seconds` outside the frame range and Instructor asks the model again.
- OpenRouter is pinned to one provider from settings (`openrouter_provider`, default `alibaba`) with `allow_fallbacks: false` and `require_parameters: true`, so the structured-output settings are never silently dropped.
- Langfuse tracing (optional, off without both keys in settings) uses a manually instrumented `identify-clothing-items` generation carrying the model and the usage from Instructor's completion, under a `tag-clothing-items` root span with an `extract-frames` span; the `langfuse.openai` drop-in is not used because Instructor builds its own client via `from_provider`, so only the returned attempt (not internal retries) is traced.
- Frontend design ("Stockroom bench"): restrained Operate styling in plain CSS — design tokens in `src/index.css`, CSS modules per feature, no component library; one system sans family, sage-grey bench surface, single teal accent reserved for primary actions and current selection.
- Item search is SQLite FTS5 with BM25 (porter stemming, external content table synced by triggers), not embeddings or a search service. It replaces the `LIKE '%…%'` filter, giving up matches inside a word for stemming, synonyms and ranking. The index is created by raw DDL at startup because `create_all` cannot create virtual tables or triggers.
- Synonyms are a list of groups in code (`captures/search.py`) and are expanded at search time, not stored with items, so an edit applies to every saved item with no reindex and the tagging model's spelling does not matter.
- ffmpeg decodes with `-threads 1` to cap peak memory on a 512 MB server; uploads are slower on multi-core machines, which the 1 vCPU target does not have anyway.
