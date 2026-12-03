# 0002 · Trace a request through the layers

> **Time:** 20 minutes · **Prerequisites:** lesson 0001 · **Win:** trace any endpoint
> from URL to SQL and back.

## Why this matters

Most confusion in a new codebase is _location_ confusion: the behaviour is clear, but
you do not know which layer owns it. Once you can follow one request end to end, every
endpoint becomes a variation of a pattern you already know.

## The pattern

```text
HTTP request
   │
   ▼
FastAPI app (src/app/main.py)
   │  CORS, exception handlers, /api/v1 prefix
   ▼
Router (src/app/api/v1/router.py) ──► endpoint module
   │
   ▼
Dependencies (src/app/api/v1/dependencies.py)
   │  get_db: a request-scoped AsyncSession
   │  get_current_user: decode JWT → load live User
   ▼
Endpoint function
   │  validate body (Pydantic) → enforce rules → mutate ORM objects
   ▼
SQLAlchemy models (src/app/models/) ──► database
   │
   ▼
response_model (src/app/schemas/) ──► JSON
```

## Trace: `POST /api/v1/tasks`

Open `src/app/api/v1/endpoints/tasks.py` and start at `create_task` (line 667).

```python
@router.post("", status_code=201, response_model=TaskOut, operation_id="createTask")
async def create_task(
    payload: TaskCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
```

Read the signature as three promises:

1. **`payload`** must validate as `TaskCreateRequest`; otherwise FastAPI returns `422`.
2. **`db`** is an `AsyncSession` created by the `get_db` dependency.
3. **`current_user`** is a live `User` resolved from the bearer token.

The body then does four things:

```python
if payload.status == Status.DONE:                 # 1. domain rule
    raise ProblemDetailError(400, ErrorCode.VALIDATION_ERROR, _BORN_DONE_DETAIL)
await _require_assignee(db, payload.assignee_id)  # 2. referential rule
task = Task(...)                                  # 3. persistence
stamp_creation(task, current_user.id)
db.add(task)
await db.flush()
await db.commit()
publish_task_event("created", [task.id])          # 4. notification
return task
```

### The dependencies, precisely

- `get_db` (`src/app/core/database.py:43`) yields a session and commits after the
  handler returns. On an exception it rolls back and re-raises.
- `get_current_user` (`src/app/api/v1/dependencies.py:72`) depends on
  `get_access_token_payload`, which decodes the JWT. It then calls
  `get_live(db, User, sub)` and rejects a Deleted user or a stale password version.
- `Depends` results are cached per request, so requesting `get_current_user` twice does
  not decode the token twice.

> **Why commit inside the handler when `get_db` also commits?** Task mutations publish
> an SSE event. A client that refetches on that event must already see the row, so the
> handler commits first. The later `get_db` commit is a no-op.

### The response

The handler returns the ORM `Task`; FastAPI serializes it through
`response_model=TaskOut` (`src/app/schemas/task.py`). That schema maps snake_case
attributes to camelCase aliases (`assignee_id` → `assigneeId`, `due_date` → `dueDate`)
and normalizes datetimes to UTC.

## Same pattern, different rules

| Endpoint                | Dependencies                                   | Extra layer                                         |
| ----------------------- | ---------------------------------------------- | --------------------------------------------------- |
| `GET /tasks`            | `get_current_user`, `get_db`                   | `_build_task_list_query` builds filters/sort/count  |
| `POST /tasks/import`    | `get_current_admin`, `get_db`, body-size guard | `_classify_import_rows` shared by preview and apply |
| `PUT /users/{id}/roles` | `get_current_admin`, `get_db`                  | Hand-parsed body, last-Administrator guard          |
| `GET /events`           | `get_stream_user` (token in query)             | Subscribes to the in-process event bus              |

## Practice

1. With the server running, create a task with only a title:

   ```bash
   curl -s -X POST http://127.0.0.1:8000/api/v1/tasks \
     -H "Authorization: Bearer <accessToken>" \
     -H 'content-type: application/json' \
     -d '{"title":"Trace a request"}'
   ```

2. Try to create a task with `"status":"done"` and observe the `400`.
3. Run the endpoint's tests:

   ```bash
   uv run pytest tests/test_tasks.py -q
   ```

4. Use `/docs` to find `createTask`, then compare its request schema with
   `TaskCreateRequest` in `src/app/schemas/task.py`.

## Primary source

[FastAPI — Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) explains
the resolution and caching model used here.

## Next

[0003 · Read the data model](0003-read-the-data-model.md)

---

_Ask your teacher to trace a different endpoint with you if one still feels unclear._
