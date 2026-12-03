# 0009 · Understand the tests and change the repo safely

> **Time:** 20 minutes · **Prerequisites:** lessons 0001–0008 · **Win:** a repeatable
> checklist for making a change without breaking the contract.

## Why this matters

The test suite is the repository's executable documentation. It tells you what the team
considers behaviour, and it catches the mistakes that are easiest to make: forgetting
authorization, leaking Deleted rows, drifting from the contract. Learn the harness once
and every future change is safer.

## The single test seam: HTTP

`tests/conftest.py` drives the real ASGI app through `httpx.AsyncClient` backed by a
**real SQLite database per test** — not mocks.

```python
engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
await connection.run_sync(Base.metadata.create_all)
await seed_system_roles(factory)

app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_session_factory] = lambda: session_factory
transport = ASGITransport(app=app, raise_app_exceptions=False)
```

Consequences:

- Persistence, SQL, and auth paths run for real.
- Each test starts with the two System Roles seeded but no Users.
- The rate limiter is reset before every test (`autouse` fixture), so tests do not
  interfere through shared in-process state.
- `session_factory` is available for setup that has no HTTP path — notably creating
  the first Administrator.

`tests/helpers.py` gives you the common setup:

```python
auth(token)            # {"Authorization": f"Bearer {token}"}
create_admin(factory)  # insert an Administrator directly
admin_token(client)    # seed an admin, log in, return the access token
member_token(client)   # register a Member, return the access token
```

## The contract test

`tests/test_contract_coverage.py` loads `docs/openapi.yaml`, reads every
`(path, method, operationId)`, and asserts the app's generated OpenAPI contains it under
`/api/v1`. If you add a contract operation without implementing it, this test fails —
and vice versa, an `operationId` typo is caught.

> This is why every route decorator carries `operation_id="..."` explicitly.

## Behaviour is asserted at the boundary

The spec asks tests to assert only on external behaviour: status codes, headers
(`x-total-count`, `Content-Type`, `Content-Disposition`), response JSON, and CSV bytes.
Never on SQL, internal call order, or table names. That keeps refactors honest.

## Commands

```bash
uv run pytest                              # full suite
uv run pytest tests/test_task_import.py -q # one module
uv run pytest -k "refresh or logout" -q    # by keyword
uv run ruff check .                        # lint
uv run ruff format --check .               # formatting
uv run mypy                                # type-check (src + tests)
```

At authoring time the suite is **461 tests, all passing** (~37 s).

## A safe change checklist

Use this whenever you add or modify an endpoint:

1. **Read the intent.** Check `docs/feature/spec.md`, the relevant ADR, and
   `GLOSSARY.md` for the term you are about to use.
2. **Update the contract first.** Add or change the operation in
   `docs/openapi.yaml` with a stable `operationId`.
3. **Find the layer.** Route and rules in `endpoints/`; wire shape in `schemas/`;
   persistence in `models/`; shared mechanics in `core/`.
4. **Reuse helpers.** List/filter logic, audit stamps, error codes, and soft-delete
   filters all have one home. Do not duplicate them.
5. **If a model changes, add a migration.** `uv run alembic revision --autogenerate -m "…"`,
   then review the generated file and run `uv run alembic upgrade head`.
6. **Add a test at the HTTP boundary.** Cover the happy path, the authorization
   boundary (`401`/`403`), the not-found/Deleted path, and any new error code.
7. **Run narrow, then wide.** The changed test module, then the full suite, then Ruff
   and mypy.
8. **Do not commit or push automatically.** Leave the change for review (repository
   convention in `AGENTS.md`).

> **The migration trap:** tests create tables from `Base.metadata`, so a model change
> can pass the main suite without a migration. Production only runs Alembic. Always add
> the migration; `tests/test_migrations.py` exercises the Alembic path separately.

## Practice

Run a module and read it side by side with the handler:

```bash
uv run pytest tests/test_role_bulk.py -q
```

Then run the full gate exactly as CI would:

```bash
uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy
```

Finally, open `tests/test_contract_coverage.py` and confirm that removing an
`operation_id` from a route would be caught.

## Primary source

[FastAPI — Testing](https://fastapi.tiangolo.com/tutorial/testing/) for the
`AsyncClient`/dependency-override pattern, and the [pytest documentation](https://docs.pytest.org/)
for fixtures and selection.

## Next

[0010 · Understand configuration, migrations, and deployment](0010-understand-configuration-migrations-and-deployment.md)

---

_Ask your teacher to review a change with you against this checklist before you open a
pull request._
