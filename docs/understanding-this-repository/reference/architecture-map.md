# Architecture map

A one-page map of where everything lives. Use it when you know _what_ you need to
change but not _where_ it belongs.

## The shape of the service

```
Browser / API client
        │  HTTP  /api/v1/...
        ▼
┌─────────────────────────────────────────────────────────────┐
│ src/app/main.py          create_app(), lifespan, CORS       │
│   └─ src/app/api/v1/router.py                               │
│        └─ endpoints/*.py   one module per resource          │
│             ├─ dependencies.py  auth + rate limit guards    │
│             ├─ schemas/*.py     Pydantic in/out             │
│             ├─ models/*.py      SQLAlchemy ORM              │
│             └─ core/*.py        cross-cutting services      │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
SQLite (dev/tests)  ·  PostgreSQL (production)
```

## Directory map

| Path                              | Responsibility                                                                                     | Read it when…                                    |
| --------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `main.py` (repo root)             | Vercel entrypoint: adds `src/` to `sys.path`, exports `app`                                        | deploying, or wondering why the root file exists |
| `src/app/main.py`                 | builds the app, registers exception handlers, CORS, the `/api/v1` router, and the startup lifespan | changing global middleware or startup work       |
| `src/app/api/v1/router.py`        | aggregates endpoint routers                                                                        | adding a new resource router                     |
| `src/app/api/v1/endpoints/`       | HTTP handlers, one module per resource                                                             | changing an endpoint's behaviour                 |
| `src/app/api/v1/dependencies.py`  | `get_current_user`, `get_current_admin`, bearer decoding, rate limiting                            | auth or authorization changes                    |
| `src/app/schemas/`                | Pydantic request/response models and validation                                                    | changing the wire format                         |
| `src/app/models/`                 | SQLAlchemy ORM entities, enums, mixins                                                             | changing persistence or relationships            |
| `src/app/core/config.py`          | environment-backed `Settings`                                                                      | adding a configuration knob                      |
| `src/app/core/database.py`        | async engine, session factory, `Base`, `get_db`                                                    | changing DB connection behaviour                 |
| `src/app/core/security.py`        | Argon2id hashing, JWT access tokens, opaque refresh/reset tokens                                   | changing credential handling                     |
| `src/app/core/audit.py`           | audit/soft-delete helpers: `live`, `get_live`, `touch`, `mark_deleted`                             | reading or writing soft-deletable rows           |
| `src/app/core/errors.py`          | RFC 9457 envelope, `ErrorCode`, exception handlers                                                 | adding an error code or handler                  |
| `src/app/core/events.py`          | in-process live event bus and SSE encoding                                                         | changing live invalidation                       |
| `src/app/core/google.py`          | Google ID-token verification (JWKS, RS256, claims)                                                 | changing Google sign-in                          |
| `src/app/core/mailer.py`          | password-reset delivery seam (console/SMTP/null)                                                   | changing reset email delivery                    |
| `src/app/core/ratelimit.py`       | in-process sliding-window limiter                                                                  | changing auth throttling                         |
| `src/app/core/seed.py`            | idempotent System Role and first-admin seeding                                                     | changing bootstrap data                          |
| `src/app/core/text.py`, `time.py` | LIKE escaping; UTC helpers                                                                         | search or timestamp work                         |
| `migrations/`                     | Alembic environment and versioned schema changes                                                   | changing the schema                              |
| `tests/`                          | HTTP-boundary tests against real per-test SQLite                                                   | verifying any change                             |
| `docs/openapi.yaml`               | the contract (paths, methods, `operationId`s)                                                      | before adding or renaming an operation           |
| `docs/adr/`                       | architecture decision records                                                                      | when a design looks surprising                   |
| `GLOSSARY.md`                     | canonical domain vocabulary                                                                        | before naming a concept                          |
| `docs/feature/spec.md`            | user stories and implementation decisions                                                          | for intended behaviour in detail                 |

## Dependency direction

```
endpoints ──► schemas
    │            │
    ├──► core ◄──┘
    │      │
    └──► models ──► core.database.Base
```

Rules of thumb:

1. **Endpoints orchestrate.** They parse input, enforce authorization, call helpers
   from `core`, mutate models, and return a schema. Business logic worth reusing is
   extracted (see `_build_task_list_query` and `_classify_import_rows`).
2. **`core` never imports endpoints.** It is the shared toolbox.
3. **Models know persistence, schemas know the wire.** Don't put HTTP concerns in a
   model or SQL in a schema.
4. **Cross-cutting behaviour lives in `core`.** Errors, audit, events, auth, time,
   text, and config are centralized on purpose.
5. **The contract is checked, not assumed.** `tests/test_contract_coverage.py` fails
   if a contract operation is missing from the generated OpenAPI schema.

## The request path at a glance

For `POST /api/v1/tasks`:

1. Uvicorn/ASGI invokes the FastAPI app built by `create_app()`.
2. CORS middleware runs.
3. The router matches `/api/v1` + `/tasks` + `POST`.
4. FastAPI resolves dependencies: `get_db` (a session) and `get_current_user`
   (which decodes the bearer token and loads a live User).
5. `create_task` validates the body, applies domain rules, writes the ORM object,
   commits, and publishes a Task event.
6. The return value is serialized through `response_model=TaskOut`.
7. `get_db` commits (a no-op if the endpoint already committed) and closes the session.

See [request-trace.md](request-trace.md) for annotated traces.

## Related

- [Request trace](request-trace.md)
- [Auth and roles](auth-and-roles.md)
- [Errors and conventions](errors-and-conventions.md)
- [Commands](commands.md)
- [Glossary](glossary.md)
