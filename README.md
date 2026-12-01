# Template Dashboard API

A contract-first FastAPI backend for the authenticated dashboard template. The OpenAPI
contract in [docs/openapi.yaml](docs/openapi.yaml) is the single source of truth for API
consumers; the app generates its schema from code under `/api/v1` and is diffed against
that contract in CI to catch drift.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Run

Apply migrations first (creates the `users` and `sessions` tables), then start the server:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

The API is served under `/api/v1` (health check at `GET /api/v1/health`, registration at
`POST /api/v1/auth/register`). Interactive docs are at `/docs`.

## Configuration

Settings are read from environment variables (or a `.env` file). The important ones:

| Variable                                                   | Default                        | Purpose                                             |
| ---------------------------------------------------------- | ------------------------------ | --------------------------------------------------- |
| `DATABASE_URL`                                             | `sqlite+aiosqlite:///./dev.db` | SQLAlchemy async URL                                |
| `JWT_SECRET`                                               | dev-only placeholder           | HMAC secret for access tokens — set in production   |
| `ACCESS_TOKEN_EXPIRE_MINUTES`                              | `15`                           | JWT access-token lifetime                           |
| `REFRESH_TOKEN_EXPIRE_DAYS`                                | `30`                           | Refresh-session lifetime                            |
| `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`                      | `30`                           | Reset-token lifetime                                |
| `FRONTEND_BASE_URL`                                        | `http://localhost:5173`        | Base URL used to build the emailed reset link       |
| `GOOGLE_CLIENT_ID`                                         | unset                          | Public OAuth client ID Google ID tokens are audienced to; unset disables `/auth/google` |
| `GOOGLE_JWKS_URL`                                          | Google's public JWKS           | Certificate endpoint used to verify ID-token signatures |
| `GOOGLE_CLOCK_SKEW_SECONDS`                                | `60`                           | Tolerated clock skew for `exp`/`iat`                |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` | unset / `587`                  | SMTP delivery for reset emails                      |
| `SMTP_STARTTLS`, `SMTP_USE_TLS`                            | `true` / `false`               | STARTTLS (587) or implicit TLS (465)                |
| `MAIL_FROM`                                                | `no-reply@example.com`         | From address for reset emails                       |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`                            | unset                          | Seed the first admin at startup (set both together) |
| `CORS_ORIGINS`                                             | localhost Vite dev origins     | Allowed browser origins (JSON array)                |

Run `alembic upgrade head` before starting the app so the seed has its tables.

Password reset emails need `SMTP_*`. Without it, development logs the reset link and
production answers `202` while discarding the message (logged once at startup), so the
endpoint never writes a token to production logs.

## Migrations

```bash
uv run alembic upgrade head        # apply migrations
uv run alembic revision --autogenerate -m "..."   # create a new migration
```

## Test, lint, type-check

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

# SMTP env

```bash
SMTP_HOST=smtp.resend.com
SMTP_PORT=587
SMTP_USERNAME=resend
SMTP_PASSWORD=re_xxxxxxx # your Resend API key
SMTP_STARTTLS=true
SMTP_USE_TLS=false
MAIL_FROM=no-reply@yourverifieddomain.com

vercel env add SMTP_HOST --environment production --force --sensitive --value 'smtp.resend.com'
vercel env add SMTP_PORT --environment production --force --sensitive --value '587'
vercel env add SMTP_USERNAME --environment production --force --sensitive --value 'resend'
vercel env add SMTP_PASSWORD --environment production --force --sensitive --value 're_xxxxxxx' # your Resend API key
vercel env add SMTP_STARTTLS --environment production --force --sensitive --value 'true'
vercel env add SMTP_USE_TLS --environment production --force --sensitive --value 'false'
vercel env add MAIL_FROM --environment production --force --sensitive --value 'no-reply@yourverifieddomain.com'
```
