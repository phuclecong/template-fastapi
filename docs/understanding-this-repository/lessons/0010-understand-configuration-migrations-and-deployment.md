# 0010 · Understand configuration, migrations, and deployment

> **Time:** 20 minutes · **Prerequisites:** lessons 0001–0009 · **Win:** know how the
> app is configured and started, and why local and Vercel behave differently.

## Why this matters

A feature that works locally can fail on deploy for reasons that have nothing to do
with the feature: missing environment variables, unapplied migrations, or serverless
limitations. Knowing the bootstrap path turns those failures into obvious diagnoses.

## Settings

`src/app/core/config.py` defines `Settings(BaseSettings)`:

- Values come from environment variables or a `.env` file.
- `extra="ignore"` means unknown variables do not crash startup.
- `get_settings()` is `@lru_cache`d, so settings are read once per process.
- Defaults are development-friendly: SQLite, a dev JWT secret, localhost CORS.

Key groups:

| Group      | Examples                                                                                  |
| ---------- | ----------------------------------------------------------------------------------------- |
| Core       | `DATABASE_URL`, `ENVIRONMENT`, `PROBLEMS_BASE_URL`, `CORS_ORIGINS`                        |
| Auth       | `JWT_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` |
| Google     | `GOOGLE_CLIENT_ID`, `GOOGLE_JWKS_URL`, `GOOGLE_CLOCK_SKEW_SECONDS`                        |
| Reset mail | `SMTP_*`, `MAIL_FROM`, `FRONTEND_BASE_URL`, `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`         |
| Bootstrap  | `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`                                             |
| Throttling | `AUTH_RATE_LIMIT_MAX_ATTEMPTS`, `AUTH_RATE_LIMIT_WINDOW_SECONDS`                          |

The full table with defaults is in [`README.md`](../../../README.md).

## Database engine and sessions

`src/app/core/database.py` creates one async engine and one session factory:

```python
engine = create_async_engine(settings.database_url,
                             connect_args=connect_args_for(settings.database_url))
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
```

- `expire_on_commit=False` keeps ORM objects usable after commit, which is why an
  endpoint can commit and still serialize the object.
- `connect_args_for` disables prepared-statement caches for `postgresql+asyncpg` URLs,
  because transaction-mode poolers (PgBouncer/Supavisor) do not support them.
- `get_db` is the request-scoped dependency; `get_session_factory` exists for work that
  outlives a request, such as the SSE stream.

## Startup: the lifespan

`src/app/main.py` runs this on every process start:

```python
await seed_system_roles(async_session_factory)   # idempotent
await seed_admin(async_session_factory, settings)
warn_if_password_reset_undeliverable(settings)
yield
await engine.dispose()
```

- `seed_system_roles` ensures `rol_admin` and `rol_member` exist.
- `seed_admin` creates the first Administrator only when both `ADMIN_EMAIL` and
  `ADMIN_PASSWORD` are set; setting one without the other raises at startup.
- Registration always produces a Member, so the seed is the only bootstrap path to an
  Administrator.
- Seeding is idempotent but runs on every instance start (including every Vercel cold
  start).

## Migrations

Alembic lives in `migrations/`:

- `migrations/env.py` imports `app.models` so autogenerate sees all tables, and reads
  `DATABASE_URL` from `Settings` when `sqlalchemy.url` is blank.
- `migrations/versions/` contains the ordered revisions, including the audit/soft-delete
  conversion, the Role conversion, Google columns, password-reset table, and the
  `user_roles` join table.
- Models and migrations can drift; `tests/test_migrations.py` upgrades, downgrades, and
  checks backfills on SQLite.

```bash
uv run alembic current
uv run alembic history --verbose
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "add something"
```

> Apply migrations **before** the first request. If tables are missing, the startup
> seed fails and every request returns `500`.

## Local versus Vercel

| Concern       | Local                                  | Vercel                                                     |
| ------------- | -------------------------------------- | ---------------------------------------------------------- |
| Entrypoint    | `uv run uvicorn app.main:app --reload` | root `main.py` adds `src/` to `sys.path` and exports `app` |
| Database      | SQLite (`dev.db`)                      | PostgreSQL (`postgresql+asyncpg`, pooled endpoint)         |
| Migrations    | run manually                           | run before deploy; never as a preview build step           |
| SSE           | works (single process)                 | unreliable: in-process bus + `maxDuration`                 |
| Rate limiting | in-process                             | per instance, resets on cold start                         |
| Seeding       | every start                            | every cold start                                           |

Read [`docs/deploy/vercel.md`](../../deploy/vercel.md) for the full checklist and the
known limitations. Do not treat the serverless setup as a production-grade SSE or
rate-limiting solution.

## Practice

```bash
uv run alembic current
uv run alembic history --verbose
uv run pytest tests/test_migrations.py -q
```

Open one migration, for example
`migrations/versions/c4e7f2a9b1d3_add_audit_and_soft_delete_columns.py`, and compare it
with the matching model mixin in `src/app/models/mixins.py`. Notice how partial unique
indexes are recreated explicitly for both SQLite and PostgreSQL.

Then read the `lifespan` in `src/app/main.py` and `seed_system_roles` in
`src/app/core/seed.py`; the fixed `SYSTEM_ROLE_TIMESTAMP` keeps seeding deterministic.

## Primary source

[Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) for the
migration workflow, and
[pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) for
environment loading. The repository's [Vercel guide](../../deploy/vercel.md) is the
authoritative deployment source.

## Where to go next

Return to the [course index](../README.md) and pick the reference document that matches
the next task you are given. The lessons are a map; the reference pages are the quick
lookup you will use daily.

---

_Ask your teacher to help diagnose a real startup or deployment failure — that is where
this lesson pays off._
