# 0006 · Understand tasks and the status machine

> **Time:** 25 minutes · **Prerequisites:** lessons 0003–0005 · **Win:** predict which
> Task writes succeed, and know why import is allowed to bypass the rules.

## Why this matters

Tasks are the domain heart of the service. Their rules are small but strict, and two
of them look contradictory until you know the reason: a Task can never be _born_ done,
yet an imported Task can be `done`. That is deliberate.

## The Task

```python
# src/app/models/task.py
id, title (required)
description: str | None
status: todo | in-progress | done | blocked     # defaults to todo
previous_status: str | None                      # remembers the pause state
priority: low | medium | high | None
assignee_id: str | None                          # FK users.id, SET NULL on delete
due_date: datetime | None                        # tz-aware instant
```

## The status machine

```
          ┌─────────────┐
          │    todo     │
          └──┬───────┬──┘
             │       │ block
      start  │       ▼
             │   ┌──────────┐
             ▼   │ blocked  │
      ┌────────────┐  ▲   │
      │ in-progress│──┘   │ unblock → previous_state
      └──────┬─────┘      │
             │ done       │
             ▼            │
          ┌──────┐        │
          │ done │        │
          └──────┘        │
                          ▼
                    (returns to todo or in-progress)
```

The implementation is `_apply_status_transition` in
`src/app/api/v1/endpoints/tasks.py`:

| Current                | Requested              | Result                                                      |
| ---------------------- | ---------------------- | ----------------------------------------------------------- |
| any                    | same status            | no-op                                                       |
| `todo`                 | `in-progress`          | ✅                                                          |
| `in-progress`          | `done`                 | ✅                                                          |
| `todo` / `in-progress` | `blocked`              | ✅, records `previous_status`                               |
| `blocked`              | `todo` / `in-progress` | ✅, returns to `previous_status`                            |
| `blocked`              | `done`                 | ❌ `400 validation_error`                                   |
| `done`                 | anything               | ❌ `400 validation_error`                                   |
| `todo`                 | `done`                 | ❌ `400 validation_error` (must pass through `in-progress`) |

Two creation rules:

- `POST /tasks` rejects `status=done` (`_BORN_DONE_DETAIL`).
- A Task born `blocked` records `previous_status = "todo"`, so unblocking has a target.

## Ownership, again

- A Member may only update/delete a Task assigned to them (`403` otherwise).
- A Member may change the assignee only on a Task they already own.
- Administrators may act on any Task.
- `PATCH` semantics: omitted field = unchanged; explicit `null` clears a clearable
  field (`description`, `priority`, `assigneeId`, `dueDate`); `title` and `status`
  cannot be null.

## Bulk update

`PATCH /tasks/bulk` applies one patch to many ids, per id:

- Unknown/Deleted id ⇒ reported in `failed` with the not-found reason.
- Not owned by the caller ⇒ `failed` with the forbidden reason.
- Invalid transition ⇒ `failed` with that reason.
- Valid rows are updated; one commit at the end; one `updated` event with the ids.

The request must contain at least one of `status`, `priority`, `assigneeId`, or
`dueDate`.

## CSV import and export

Two operations share one seven-column set: `id`, `title`, `description`, `status`,
`priority`, `assignee`, `dueDate`.

- **Export** (`GET /tasks/export`): any authenticated User; same filters/sort as the
  list but no pagination; streams UTF-8 CSV without a BOM, CRLF records.
- **Import** (`POST /tasks/import`): Administrator only; accepts already-parsed rows
  (`dryRun` + `rows`), not a file; preview and apply share one classification pass.

### Why import may write `done`

Routing import through the status machine would make an exported board impossible to
re-import: an exported `done` Task would be rejected on create. So import writes
`status` directly and derives `previous_status`:

- Created `blocked` ⇒ previous is `todo`.
- Updated to `blocked` ⇒ previous is the current `todo`/`in-progress`, else `todo`.
- Written to any non-`blocked` status ⇒ previous is cleared.
- Status omitted ⇒ neither status nor previous changes.

This is recorded in [ADR-0006](../../../docs/adr/0006-csv-import-export.md); treat it as
intentional, not a loophole.

## Listing, filtering, sorting

`_build_task_list_query` (`tasks.py:469`) is the single place filters and ordering are
built, shared by the list and export:

- `q` — case-insensitive title substring (LIKE wildcards escaped).
- repeated `status`, `priority` — "any of".
- repeated `assigneeId` — "any of", plus the literal `unassigned`.
- `dueDate_gte` / `dueDate_lte` — aware instants.
- `_sort` — `title`, `status`, `priority`, `dueDate`; `_order` asc/desc.
- Enum sort order is the contract's declared order, not alphabetical.
- `x-total-count` reports all matches, even when `_start`/`_end` limit the page.
- `dueDate` nulls always sort last.

## Practice

```bash
uv run pytest tests/test_task_mutation.py tests/test_task_list.py -q
uv run pytest tests/test_task_import.py tests/test_task_export.py -q
```

Then try the machine by hand:

```bash
# create (default todo)
curl -s -X POST http://127.0.0.1:8000/api/v1/tasks \
  -H "Authorization: Bearer <accessToken>" \
  -H 'content-type: application/json' \
  -d '{"title":"Learn the status machine"}'

# todo → done directly: 400
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH \
  http://127.0.0.1:8000/api/v1/tasks/<taskId> \
  -H "Authorization: Bearer <accessToken>" \
  -H 'content-type: application/json' \
  -d '{"status":"done"}'

# todo → in-progress → done
curl -s -X PATCH http://127.0.0.1:8000/api/v1/tasks/<taskId> \
  -H "Authorization: Bearer <accessToken>" \
  -H 'content-type: application/json' -d '{"status":"in-progress"}'
curl -s -X PATCH http://127.0.0.1:8000/api/v1/tasks/<taskId> \
  -H "Authorization: Bearer <accessToken>" \
  -H 'content-type: application/json' -d '{"status":"done"}'
```

## Primary source

The repository's own [spec, §Tasks](../../feature/spec.md) is the most precise
statement of intended behaviour. For the CSV design, read
[ADR-0006](../../../docs/adr/0006-csv-import-export.md).

## Next

[0007 · Understand soft delete and audit](0007-understand-soft-delete-and-audit.md)

---

_Ask your teacher to walk through `_classify_import_row` if the create/update/invalid
classification feels dense._
