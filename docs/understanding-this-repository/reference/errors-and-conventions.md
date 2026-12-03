# Errors and conventions reference

## The error envelope (RFC 9457 + a stable code)

Every error response is a JSON object like:

```json
{
  "type": "https://api.example.com/problems/not_found",
  "title": "Not found",
  "status": 404,
  "detail": "No task exists with this id.",
  "code": "not_found",
  "message": "No task exists with this id."
}
```

| Field     | Meaning                                        |
| --------- | ---------------------------------------------- |
| `type`    | URI built from `PROBLEMS_BASE_URL` + the code  |
| `title`   | Stable human-readable title per code           |
| `status`  | HTTP status                                    |
| `detail`  | Specific, human-readable explanation           |
| `code`    | Stable machine-readable token — branch on this |
| `message` | Additive alias of `detail` for the web client  |

Implementation: `src/app/core/errors.py`, schema in `src/app/schemas/error.py`.

### Stable codes

`validation_error`, `invalid_request`, `invalid_token`, `invalid_google_token`,
`invalid_credentials`, `email_taken`, `unauthorized`, `forbidden`, `not_found`,
`conflict`, `empty_roles`, `duplicate_roles`, `unknown_role`, `inactive_role`,
`last_administrator`, `too_many_requests`, `internal_error`.

### How errors are raised

- **Handlers** raise `ProblemDetailError(status, ErrorCode.X, "detail")`.
- **Framework validation** (`RequestValidationError`) becomes `422 validation_error`
  with a joined list of field errors.
- **Unhandled exceptions** become `500 internal_error` with a generic message.
- **Starlette HTTP exceptions** map status → code via `_STATUS_TO_CODE`.

### 400 vs 422 — the house rule

| Situation                                                                | Status / code                                                                       |
| ------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| Pydantic rejects the body or query (missing field, wrong type, too long) | `422 validation_error`                                                              |
| Endpoint hand-parses a body and it is structurally wrong                 | `400 invalid_request` (roles, profile PATCH) or `400 validation_error` (roles bulk) |
| Well-formed input fails a business rule                                  | `400 validation_error` or a specific code (`empty_roles`, `invalid_token`, …)       |
| State conflict                                                           | `409 conflict` / `email_taken` / `last_administrator`                               |

Some endpoints hand-parse specifically to keep these codes stable even when the
framework would have produced a `422`. See `endpoints/users.py:_role_ids`.

## Pagination, sorting, filtering

- Pagination is `_start` (default `0`) and optional `_end`; the response carries
  `x-total-count` with the **total matching** count, not the page size.
- Sorting is `_sort` + `_order` (`asc` default), always with `Task.id` / `User.id` /
  `Role.id` as a deterministic tie-break.
- Enum sort order is the contract's declared order, not alphabetical:
  - Task status: `todo`, `in-progress`, `done`, `blocked`
  - Priority: `low`, `medium`, `high`
  - Role status: `active`, `inactive`
- `q` / `titleLike` / `descriptionLike` are case-insensitive substring matches.
  User input is escaped with `escape_like` so `%` and `_` are literal.
- Repeated query params (`status`, `priority`, `assigneeId`) mean "any of".
  `assigneeId=unassigned` matches a null assignee.

## Time

- `utcnow()` returns an aware UTC `datetime`.
- `ensure_utc()` normalizes values read back from SQLite (which loses tzinfo).
- `to_utc()` normalizes an explicit-offset input before comparison/storage.
- Due dates on the wire are ISO 8601 instants with a `Z` or an offset; date-only
  values are rejected on writes and filters.

## Rate limiting

- In-process sliding window, keyed by `request.url.path:client_ip`.
- Applied to `register`, `login`, `google`, `refresh`, `forgot-password`,
  `reset-password`.
- Exceeding the budget returns `429 too_many_requests`.
- State is per process and resets on restart; a distributed deployment needs a shared
  store. See `src/app/core/ratelimit.py`.

## Live events (SSE)

- Endpoint: `GET /api/v1/events?channel=resources/tasks&access_token=…`.
- The token is in the query string because `EventSource` cannot set headers.
- Each event is `event: live` with JSON `{channel, type, payload: {ids}, date}`.
- Payload carries **ids only**; clients refetch authoritative data.
- Publish happens **after commit** in mutating Task endpoints.
- The bus (`src/app/core/events.py`) is in-process and drops the oldest event for a
  stalled subscriber (queue cap 256).
- Keep-alive comments (`: ping`) every 15 seconds.

## Naming and style conventions

- Python: 100-char lines, double quotes, Ruff rules `E,F,I,UP,B,SIM,RUF`.
- Wire format: camelCase (`accessToken`, `assigneeId`, `dueDate`, `createdAt`).
- Database/ORM: snake_case (`assignee_id`, `created_at`).
- Domain language: follow `GLOSSARY.md` exactly (Assignee, Audit actor, Deleted,
  Role set, System Role, …).
- IDs are strings: UUID v4 for Users/Tasks/Sessions, `rol_<uuid4>` for custom Roles,
  fixed ids for System Roles.

## Related

- [Auth and roles](auth-and-roles.md)
- [Architecture map](architecture-map.md)
- [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)
