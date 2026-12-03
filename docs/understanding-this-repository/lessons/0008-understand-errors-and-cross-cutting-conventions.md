# 0008 · Understand errors and cross-cutting conventions

> **Time:** 20 minutes · **Prerequisites:** lessons 0002–0007 · **Win:** make a new
> endpoint behave like the rest of the API without copying ad-hoc patterns.

## Why this matters

Most maintainability lives in the conventions, not the features. If your endpoint
returns a different error shape or paginates differently, clients break and reviewers
push back. This lesson collects the rules the whole service follows.

## The error envelope

Every error is an RFC 9457 problem detail plus a stable `code`:

```json
{
  "type": "https://api.example.com/problems/forbidden",
  "title": "Forbidden",
  "status": 403,
  "detail": "You do not have permission to perform this action.",
  "code": "forbidden",
  "message": "You do not have permission to perform this action."
}
```

Implementation: `src/app/core/errors.py`; schema: `src/app/schemas/error.py`.

- `ErrorCode` is the fixed vocabulary — branch on `code`, never parse `detail`.
- `ProblemDetailError(status, code, detail, title=..., headers=...)` is the raise
  mechanism.
- Handlers convert it, framework validation, Starlette HTTP exceptions, and unexpected
  exceptions into the same envelope.
- An unhandled exception becomes `500 internal_error` with a generic message — internal
  details are not leaked.

## 400 vs 422 — the house rule

| Situation                                   | Result                                                |
| ------------------------------------------- | ----------------------------------------------------- |
| Pydantic rejects the body/query             | `422 validation_error`                                |
| Endpoint hand-parses and the shape is wrong | `400 invalid_request` (e.g. Role set)                 |
| Well-formed input fails a domain rule       | `400 validation_error` or a specific code             |
| State conflict                              | `409 conflict` / `email_taken` / `last_administrator` |
| Missing/Deleted resource                    | `404 not_found`                                       |
| Not authenticated / stale token             | `401 unauthorized`                                    |
| Authenticated but not allowed               | `403 forbidden`                                       |
| Auth rate limit exceeded                    | `429 too_many_requests`                               |

`PUT /users/{id}/roles`, `PATCH /users/me`, and the Role bulk endpoints hand-parse
specifically to keep these codes stable even where the framework would emit `422`.
Read `endpoints/users.py:_role_ids` as the reference example.

## Pagination and sorting

- `_start` (default `0`) and optional `_end`.
- `x-total-count` is the total matching count, not the page size.
- `_sort` + `_order` (`asc`/`desc`), with an id tie-break for determinism.
- Enum order follows the contract, not the alphabet:
  - status: `todo`, `in-progress`, `done`, `blocked`
  - priority: `low`, `medium`, `high`
  - role status: `active`, `inactive`
- Repeated filters mean "any of"; `assigneeId=unassigned` matches null.
- `q`-style search uses `escape_like` so `%` and `_` are literal.

## Time, text, and IDs

- All timestamps are stored and compared in UTC.
- `ensure_utc` fixes naive datetimes read from SQLite; `to_utc` normalizes explicit
  offsets from request input.
- Due dates require an offset or `Z`; date-only values are rejected.
- `escape_like` (`src/app/core/text.py`) is the only search-escaping helper.
- IDs are strings: UUID v4 for Users/Tasks/Sessions, `rol_<uuid4>` for custom Roles,
  fixed ids for System Roles.

## Rate limiting

`src/app/core/ratelimit.py` is an in-process sliding window keyed by
`path:client_ip`, applied to the auth brute-force surface (`register`, `login`,
`google`, `refresh`, `forgot-password`, `reset-password`). Exceeding it returns
`429 too_many_requests`.

> It is per process and resets on restart. Behind a proxy, every client shares the
> proxy's IP. Both are known limitations; do not treat it as distributed protection.

## Live events (SSE)

- `GET /api/v1/events?channel=resources/tasks&access_token=…`
- The token is in the query string because browser `EventSource` cannot send headers.
- Events are `event: live` with `{channel, type, payload:{ids}, date}`; the payload is
  ids only and clients refetch.
- Mutating Task endpoints publish **after commit**.
- The bus is in-process; a stalled subscriber loses its oldest event (queue cap 256).
- `: connected` and `: ping` comments keep the stream alive; a 15-second timeout emits
  a ping.

See `src/app/core/events.py`, `src/app/api/v1/endpoints/events.py`, and
[request-trace.md](../reference/request-trace.md).

## Practice

Trigger the error paths yourself:

```bash
# duplicate registration → 409 conflict
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H 'content-type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"correct horse battery staple"}'

# missing token → 401 unauthorized
curl -s http://127.0.0.1:8000/api/v1/tasks

# unknown sort field → 400 validation_error (not 422)
curl -s "http://127.0.0.1:8000/api/v1/tasks?_sort=nope" \
  -H "Authorization: Bearer <accessToken>"
```

Run the tests that pin these rules:

```bash
uv run pytest tests/test_errors.py tests/test_rate_limit.py tests/test_events.py -q
```

## Primary source

[RFC 9457 — Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457) for
the envelope. For SSE, read
[MDN — Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events).

## Next

[0009 · Understand the tests and change the repo safely](0009-understand-the-tests-and-change-safely.md)

---

_Ask your teacher which error code to use for an edge case you are unsure about — the
`ErrorCode` enum is intentionally closed._
