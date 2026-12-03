# 0001 · Orient yourself and run the app

> **Time:** 15 minutes · **Prerequisites:** `uv` installed · **Win:** a running API and
> a mental map of the repository.

## Why this matters

You cannot understand a service you have never seen run. Before reading code, make the
system answer one request and notice where the pieces live. Everything later in this
course hangs off this map.

## The three artifacts

This repository is organised around three things that must agree:

| Artifact         | Where               | Role                                                           |
| ---------------- | ------------------- | -------------------------------------------------------------- |
| **The contract** | `docs/openapi.yaml` | What the API promises: paths, methods, `operationId`s, schemas |
| **The code**     | `src/app/`          | What the API does                                              |
| **The tests**    | `tests/`            | Proof that the behaviour matches the promise                   |

`tests/test_contract_coverage.py` fails if the contract declares an operation the app
does not implement. That is the repository's central habit: _the contract is
executable_.

## The map

```
src/app/
├── main.py              build the app, mount /api/v1, register handlers
├── api/v1/
│   ├── router.py        aggregate routers
│   ├── dependencies.py  auth guards, rate limiting
│   └── endpoints/       auth, users, roles, tasks, dashboard, events, password, health
├── core/                config, database, security, errors, audit, events, mailer, …
├── models/              SQLAlchemy ORM entities
└── schemas/             Pydantic request/response models
```

Outside `src/`:

- `main.py` at the repo root is the **Vercel** entrypoint, not the local one.
- `migrations/` is Alembic's versioned schema.
- `docs/adr/` records _why_ the big choices were made.
- `GLOSSARY.md` is the canonical vocabulary.

See the full table in [Architecture map](../reference/architecture-map.md).

## Run it

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Leave that terminal running. The app reads `DATABASE_URL` (default
`sqlite+aiosqlite:///./dev.db`) and seeds the two System Roles at startup.

## Practice

In a second terminal:

```bash
# 1. Liveness — no auth required
curl -s http://127.0.0.1:8000/api/v1/health
# {"status":"ok"}

# 2. Register — the first user is always a Member, never an Administrator
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H 'content-type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"correct horse battery staple"}'

# 3. List tasks with the accessToken from step 2
curl -s http://127.0.0.1:8000/api/v1/tasks \
  -H "Authorization: Bearer <accessToken>"
```

Then open <http://127.0.0.1:8000/docs>. Every operation is grouped by tag; find
`createTask` and read the request schema. This is the same contract as
`docs/openapi.yaml`, generated from the code.

> If `alembic upgrade head` reports no tables, check that you ran it from the
> repository root. The app starts but every request returns `500` when the schema is
> missing.

## What you can now point to

- Where `/api/v1` comes from: `src/app/main.py` (`api_v1_str`) and
  `src/app/api/v1/router.py`.
- Where routes live: `src/app/api/v1/endpoints/`.
- Where the database is configured: `src/app/core/database.py`.
- Where startup work happens: the `lifespan` in `src/app/main.py`.

## Primary source

[FastAPI — Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
shows how `APIRouter` and `include_router` compose exactly like this repository.

## Next

[0002 · Trace a request through the layers](0002-trace-a-request-through-the-layers.md)

---

_Your teacher is here for follow-up questions. Ask about anything that felt opaque —
the goal is understanding, not memorisation._
