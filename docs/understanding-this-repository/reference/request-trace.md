# Request trace

Four traces you can follow line by line. Paths are relative to the repository root.

---

## 1. `POST /api/v1/tasks` — an authenticated write

| Step | Where                                   | What happens                                                                                                                                              |
| ---- | --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | `src/app/main.py`                       | `create_app()` mounts `api_router` at `/api/v1` and registers error handlers + CORS.                                                                      |
| 2    | `src/app/api/v1/router.py`              | `tasks.router` contributes the `/tasks` prefix.                                                                                                           |
| 3    | `src/app/api/v1/endpoints/tasks.py:667` | `create_task` is the handler.                                                                                                                             |
| 4    | `src/app/api/v1/dependencies.py:72`     | `get_current_user` depends on `get_access_token_payload`, decodes the JWT, loads the User via `get_live`, and rejects Deleted users or stale `pv` claims. |
| 5    | `src/app/core/database.py:43`           | `get_db` opens a request-scoped `AsyncSession`.                                                                                                           |
| 6    | `tasks.py:674`                          | Reject `status=done` at birth (`400 validation_error`).                                                                                                   |
| 7    | `tasks.py:677`                          | If an assignee is supplied, require a live User (`_require_assignee`).                                                                                    |
| 8    | `tasks.py:680`                          | Build the `Task`, set `previous_status` for a born-blocked task, and call `stamp_creation(task, current_user.id)`.                                        |
| 9    | `tasks.py:692`                          | `flush()` assigns the id, then `commit()` persists before the event.                                                                                      |
| 10   | `tasks.py:696`                          | `publish_task_event("created", [task.id])` notifies connected SSE streams.                                                                                |
| 11   | `tasks.py:667`                          | FastAPI serializes the ORM object through `response_model=TaskOut` (`src/app/schemas/task.py`).                                                           |
| 12   | `core/database.py:48`                   | `get_db` commits again (no-op) and closes the session.                                                                                                    |

> The explicit `commit()` before publishing is deliberate: a client that refetches on
> the event must already see the new row. The later `get_db` commit is harmless.

---

## 2. `GET /api/v1/tasks` — a filtered, sorted, paginated read

| Step | Where                                   | What happens                                                                                                                                 |
| ---- | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | `src/app/api/v1/endpoints/tasks.py:534` | `list_tasks` receives query params (`q`, repeated `status`, `priority`, `assigneeId`, due-date bounds, `_start`, `_end`, `_sort`, `_order`). |
| 2    | `tasks.py:469`                          | `_build_task_list_query` starts from `live(Task)`, adds filters, validates sort, and counts all matches.                                     |
| 3    | `tasks.py:562`                          | Builds `select(Task)…order_by(sort, Task.id).offset(_start)`; applies `limit(_end - _start)` only when `_end` is present.                    |
| 4    | `tasks.py:569`                          | Sets `x-total-count` to the **unpaginated** matching count.                                                                                  |
| 5    | `src/app/schemas/task.py`               | Each row is serialized with camelCase aliases (`assigneeId`, `dueDate`, `createdAt`, …).                                                     |

> The same `_build_task_list_query` is used by `export_tasks`, so list and export
> filters cannot drift.

---

## 3. `POST /api/v1/auth/login` — issuing credentials

| Step | Where                                  | What happens                                                                                                                                                                   |
| ---- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1    | `src/app/api/v1/endpoints/auth.py:172` | `login` is rate-limited via `enforce_rate_limit`.                                                                                                                              |
| 2    | `auth.py:180`                          | Normalize the email, find a live User.                                                                                                                                         |
| 3    | `auth.py:184`                          | A missing user, a Google-only user (no hash), or a bad password all return the same `401 invalid_credentials`.                                                                 |
| 4    | `auth.py:111`                          | `_issue_session_tokens` generates an opaque refresh token, stores its SHA-256 hash in a `Session` row, and mints a JWT access token carrying `sub`, `sid`, `pv`, `iat`, `exp`. |
| 5    | `src/app/core/security.py:40`          | The access token is HS256-signed with `JWT_SECRET` and expires in 15 minutes.                                                                                                  |
| 6    | `src/app/schemas/auth.py`              | The response is `{ accessToken, refreshToken, user }`.                                                                                                                         |

---

## 4. `GET /api/v1/events?channel=resources/tasks` — an SSE stream

| Step | Where                                   | What happens                                                                                                                          |
| ---- | --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | `src/app/api/v1/endpoints/events.py:63` | `stream_events` requires a `channel` query param.                                                                                     |
| 2    | `events.py:34`                          | `get_stream_user` reads `access_token` from the **query string**, because browser `EventSource` cannot set an `Authorization` header. |
| 3    | `events.py:78`                          | Only `resources/tasks` is supported; anything else is `422`.                                                                          |
| 4    | `events.py:88`                          | `_event_stream` subscribes to the in-process bus, emits `: connected`, then waits for events.                                         |
| 5    | `events.py:95`                          | A 15-second timeout emits `: ping` so proxies keep the connection open.                                                               |
| 6    | `src/app/core/events.py:88`             | Each event is encoded as `event: live` + JSON `{channel, type, payload:{ids}, date}`.                                                 |

> The bus is **in-process**. One API process fans out to its own streams; a
> multi-instance deployment needs a broker. See `docs/deploy/vercel.md`.

---

## Reading tip

Open the handler first, then follow only the functions it calls. FastAPI decorators
(`@router.post`, `Depends`, `response_model`) tell you the contract; the function body
tells you the rules; `core` tells you the shared mechanics.
