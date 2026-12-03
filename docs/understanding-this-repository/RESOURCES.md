# Repository Understanding Resources

## Knowledge

### The repository itself (primary sources)

- [`README.md`](../../README.md) — what the template is, how to run it, and the full
  environment-variable table. Start here for setup.
- [`GLOSSARY.md`](../../GLOSSARY.md) — the canonical domain vocabulary (User, Role,
  Task, Deleted, Session, …). Read before naming anything in code or tests.
- [`docs/feature/spec.md`](../feature/spec.md) — the user stories and implementation
  decisions. The most detailed statement of intended behaviour.
- [`docs/openapi.yaml`](../openapi.yaml) — the API contract. The single source of
  truth for paths, methods, and `operationId`s.
- [`docs/adr/`](../adr/) — the _why_ behind the big choices: sessions, roles, soft
  delete, CSV import/export, password reset, Google sign-in.
- [`AGENTS.md`](../../AGENTS.md) and [`docs/agents/domain.md`](../agents/domain.md) —
  how agents should consume the issue tracker, triage labels, and domain docs.

### FastAPI

- [Bigger Applications — Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
  Use for: how `APIRouter`, prefixes, and `include_router` compose into `/api/v1`.
- [Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) Use for:
  understanding `Depends(get_db)`, `Depends(get_current_user)`, and dependency caching.
- [Security — OAuth2 with Password and Bearer](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
  Use for: the general shape of bearer-token authentication (this repo implements a
  variant with stateful refresh sessions).
- [Testing](https://fastapi.tiangolo.com/tutorial/testing/) Use for: `AsyncClient`,
  `ASGITransport`, and dependency overrides.
- [Async SQL (Relational) Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/#create-the-tables)
  Use for: request-scoped sessions and async engine basics.

### SQLAlchemy 2.0 (async ORM)

- [Asynchronous I/O (asyncio) extension](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
  Use for: `AsyncSession`, `async_sessionmaker`, `expire_on_commit`, and why lazy
  loading fails in async code.
- [ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) Use for:
  `Mapped`, `mapped_column`, relationships, and `DeclarativeBase`.
- [Relationship loading techniques](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)
  Use for: `lazy="selectin"` and the N+1 query problem.
- [Indexes](https://docs.sqlalchemy.org/en/20/core/constraints.html#indexes) Use for:
  partial unique indexes (`sqlite_where` / `postgresql_where`).

### Pydantic v2 and settings

- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) Use for:
  request/response schemas, `model_fields_set`, and validators.
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) Use
  for: how environment variables and `.env` populate `Settings`.

### Auth, errors, and protocols

- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
  Use for: password storage, generic login errors, and anti-enumeration thinking.
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
  Use for: server-side authorization and deny-by-default reasoning.
- [RFC 7519 — JSON Web Token](https://datatracker.ietf.org/doc/html/rfc7519) Use for:
  the meaning of `sub`, `iat`, `exp`, and claim validation.
- [RFC 9457 — Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
  Use for: the error envelope (`type`, `title`, `status`, `detail`).
- [MDN — Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
  Use for: the `text/event-stream` format, event names, and keep-alives.
- [Google — Verify Google ID tokens](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token)
  Use for: `aud`, `iss`, signature verification, and why email ownership matters.

### Migrations and deployment

- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) Use for:
  `upgrade`, `revision --autogenerate`, and the migration environment.
- [`docs/deploy/vercel.md`](../deploy/vercel.md) — this repo's deployment checklist and
  the serverless limitations (SSE, per-instance rate limiting).

## Wisdom (Communities)

- [FastAPI GitHub Discussions](https://github.com/fastapi/fastapi/discussions) — high
  signal for design questions; search before posting.
- [SQLAlchemy GitHub Discussions](https://github.com/sqlalchemy/sqlalchemy/discussions)
  — authoritative help on ORM/async behaviour.
- [Python Discord](https://discord.gg/python) — general Python help; use the
  `#async` and web-frameworks channels.

## Gaps

- No repository-specific onboarding video exists. The lessons and code walkthroughs in
  this workspace fill that gap.
- The reference frontend is out of scope, so no frontend resources are listed.
