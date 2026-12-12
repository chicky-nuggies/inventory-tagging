# AGENTS.md

Monorepo: `backend/` (FastAPI, SQLAlchemy 2 async, SQLite) and `frontend/` (React, TypeScript, Vite). Run, test and lint commands are in `README.md`.

## Principles

- **KISS.** Build the simplest thing that works. No abstract factories, plugin loaders, generic repositories or base classes for a single implementation. A function beats a class.
- **YAGNI.** Do not add code for a future need. Add it when the second real use appears.
- **Small diffs.** Change what the task needs and nothing else. No drive-by refactors, renames or reformatting.
- **Fix the cause.** Do not patch symptoms, silence errors or add retries to hide a bug.
- **Decide once, write it down.** One line in `docs/decisions.md` for any stack or design choice.

## Tests

- Test behavior that can break: business rules, edge cases, error paths, and anything that failed before.
- Do not test the framework, getters and setters, constants, or code that only calls another function.
- Do not assert on mocks of your own code. Use real SQLite (a temp file) and the real app.
- A test that cannot fail is noise. Delete it.
- A bug fix starts with a failing test that reproduces it.
- Keep tests fast and independent. No test depends on another test's data or order.

## Backend

- Layers: routes handle HTTP, services hold application logic, repositories hold queries. One `APIRouter` per feature with prefix and tags set on the router. `main.py` only wires.
- Domain layout: `router.py`, `schemas.py`, `models.py`, `service.py`, `dependencies.py` per feature. Import other features by explicit module name.
- Settings come from `get_settings()` (cached) injected with `Depends`. No global `Settings()` instance.
- One DB session per request through `get_db`. Create the engine and sessionmaker once in the lifespan.
- Every endpoint sets `response_model` and an explicit status code. The frontend types come from this schema.
- Never run blocking work (ffmpeg, embeddings, file I/O) inside an `async def` route. Use a `def` route or a worker.
- Do the joins and aggregation in SQL, not in Python.
- Datetimes are timezone-aware UTC. Columns end in `_at`. Tables are singular snake_case.
- No migrations tool yet. Tables come from `Base.metadata.create_all`. Add Alembic when a deployed database needs a schema change.
- Format and lint with ruff.

## Frontend

- TypeScript strict. No `any`. No hand-written API types: run `npm run gen:api` and commit the result.
- Folders by feature (`src/features/<name>`), shared pieces in `src/components`.
- Server state lives in TanStack Query. Do not copy it into component state.
- Plain CSS or CSS modules. Add no component library until a screen needs one.

## Code style

- Names say what a thing is. Comments say why, never what.
- Handle errors where you can act on them. Do not catch and ignore.
- No dead code, commented-out code or unused dependencies.
- No secrets in git. `.env` is ignored, `.env.example` lists every variable with a placeholder.

## Workflow

- Run lint and tests before you say a task is done, and report the actual result.
- Open one PR per issue where practical. The body says `Closes #N`.
- Do not commit generated files except the API types.
