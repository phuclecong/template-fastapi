# Commands reference

All commands run from the repository root. `uv` must be installed.

## Set up and run

```bash
uv sync                                  # create .venv and install deps from uv.lock
uv run alembic upgrade head              # create/upgrade the SQLite schema (dev.db)
uv run uvicorn app.main:app --reload     # serve on http://127.0.0.1:8000
```

- Health: `GET http://127.0.0.1:8000/api/v1/health`
- Interactive docs: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

The app imports as `app.*` because the package is installed from `src/` by
`uv sync`. The root `main.py` exists only for Vercel.

## Checks

```bash
uv run pytest                       # full suite (461 tests at authoring time)
uv run pytest tests/test_tasks.py -q
uv run pytest -k "import or export" -q
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

## Migrations

```bash
uv run alembic current               # show the applied revision
uv run alembic history --verbose     # list revisions
uv run alembic upgrade head          # apply all
uv run alembic downgrade -1          # revert one
uv run alembic revision --autogenerate -m "describe change"
```

Migrations live in `migrations/versions/`. `migrations/env.py` imports
`app.models` so autogenerate sees every table, and reads `DATABASE_URL` via
`Settings` when `sqlalchemy.url` is blank.

> **Caveat:** tests create tables with `Base.metadata.create_all`, so a model change
> without a migration can still pass the main suite. `tests/test_migrations.py`
> exercises Alembic separately. Add the migration anyway — production only runs
> Alembic.

## Inspect the codebase

```bash
# every route handler and its decorator
rg -n "@router\." src/app/api/v1/endpoints

# every contract operationId
rg -n "operationId" docs/openapi.yaml

# every place a ProblemDetailError is raised
rg -n "ProblemDetailError" src/app

# every soft-delete-aware query
rg -n "\blive\(" src/app

# every ORM model
rg -n "class .*\(.*Base\)" src/app/models
```

## Inspect the database

```bash
sqlite3 dev.db ".tables"
sqlite3 dev.db ".schema tasks"
sqlite3 dev.db "select id, email from users;"
```

Or from Python:

```bash
uv run python -c "from app.core.database import Base; import app.models; print(sorted(Base.metadata.tables))"
```

## A minimal manual flow

```bash
# 1. register (returns accessToken + refreshToken)
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H 'content-type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"correct horse battery staple"}'

# 2. use the accessToken
curl -s http://127.0.0.1:8000/api/v1/tasks \
  -H "Authorization: Bearer <accessToken>"

# 3. create a task
curl -s -X POST http://127.0.0.1:8000/api/v1/tasks \
  -H "Authorization: Bearer <accessToken>" \
  -H 'content-type: application/json' \
  -d '{"title":"Read the architecture map"}'
```

The first administrator is not created by `/register`; set `ADMIN_EMAIL` and
`ADMIN_PASSWORD` together and restart, or insert one in tests via
`tests/helpers.py:create_admin`.

## Common problems

| Symptom                                | Likely cause                                               | Fix                                                  |
| -------------------------------------- | ---------------------------------------------------------- | ---------------------------------------------------- |
| `no such table` at startup             | migrations not applied                                     | `uv run alembic upgrade head`                        |
| Every authenticated call is `401`      | missing/expired token, or password was reset (`pv` bumped) | log in again                                         |
| `403` on an admin action               | user holds only `rol_member`                               | seed/admin-assign `rol_admin`                        |
| `422` where the contract expects `400` | a framework validator fired before a hand-written check    | check the endpoint's parsing style                   |
| Tests pass but a fresh deploy 500s     | model changed without a migration                          | generate and apply a migration                       |
| SSE receives nothing on Vercel         | in-process bus + multiple instances                        | use polling or a broker                              |
| `prepared statement … does not exist`  | transaction-mode pooler                                    | see `connect_args_for` in `src/app/core/database.py` |
