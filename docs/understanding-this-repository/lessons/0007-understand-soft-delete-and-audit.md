# 0007 · Understand soft delete and audit

> **Time:** 20 minutes · **Prerequisites:** lessons 0003, 0006 · **Win:** know why a
> row "disappears" without being deleted, and how to query correctly.

## Why this matters

Three behaviours will surprise you if you do not know the rule:

1. A DELETE returns `204`, but the row is still in the database.
2. A Deleted email can be registered again.
3. Most queries need an explicit `live(...)` filter — forget it and you silently leak
   Deleted rows.

All three come from one design decision. See
[ADR-0005](../../../docs/adr/0005-soft-delete-and-audit-columns.md).

## The rule

Deletion is **soft** for `User`, `Role`, and `Task`. A nullable instant is the flag:

```python
# src/app/models/mixins.py
class SoftDeleteMixin:
    deleted_at: datetime | None
    deleted_by: str | None
```

`deleted_at IS NULL` means live. There is no `is_deleted` boolean.

## One explicit helper, no global filter

```python
# src/app/core/audit.py
def live(model):
    return model.deleted_at.is_(None)

async def get_live(db, model, row_id):
    return await db.scalar(select(model).where(model.id == row_id, live(model)))
```

Every read of a soft-deletable table opts in:

```python
select(Task).where(live(Task), ...)
select(User).where(User.email == email, live(User))
await get_live(db, Role, role_id)
```

The ADR explicitly rejected a global query filter: an implicit filter hides which
reads opted in and is easy to bypass. The trade-off is that **you must remember it**.

> `Session` and `PasswordResetToken` are _not_ soft-deletable. `db.get(Session, id)` is
> fine because there is no `deleted_at` on it.

## What Deleted means through the API

| Resource                            | Deleted behaviour                                                                                                                           |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Task / Role                         | `404` on GET/PATCH/DELETE; repeated delete is `404`; absent from lists, counts, dashboard, exports; a bulk id reports `not_found`           |
| User                                | access-token resolution, login, refresh, and event stream return `401`; absent from lists; a Role held only by Deleted Users can be Deleted |
| Email / Google subject / Role title | Released for reuse — partial unique indexes apply only to live rows                                                                         |

Deleting a User also:

- revokes every active Session,
- unassigns every Task (`assignee_id = NULL`, including already-Deleted Tasks),
- records the acting Administrator as the last writer on those Tasks.

It does **not** delete the User's Tasks.

## Partial unique indexes

The models and migrations declare uniqueness over live rows only:

```python
Index("ix_users_email", "email", unique=True,
      sqlite_where=text("deleted_at IS NULL"),
      postgresql_where=text("deleted_at IS NULL"))

Index("ix_roles_title_lower", text("lower(title)"), unique=True,
      sqlite_where=text("deleted_at IS NULL"),
      postgresql_where=text("deleted_at IS NULL"))
```

So `alice@x.com` can register again after the old account is Deleted, as a brand-new
User with no link to the old row. A _live_ duplicate still returns `409`.

## Audit columns

`AuditMixin` adds four server-managed fields to `User`, `Role`, and `Task`:

| Field        | Meaning                                                          |
| ------------ | ---------------------------------------------------------------- |
| `created_at` | when the row was created                                         |
| `updated_at` | when it was last changed                                         |
| `created_by` | the Audit actor's User id, or `null` for system/seed/legacy rows |
| `updated_by` | the last writer's User id, or `null`                             |

They are written as one atomic pair by `stamp_creation` / `touch` / `mark_deleted`, so
`updated_at` cannot advance without `updated_by`. They are never accepted from request
bodies and are exposed as User ids in the response.

This is a **last-writer snapshot**, not a history: an earlier editor is overwritten.

## Pitfalls that matter when you change code

- **Forgetting `live`** is the classic bug. A lookup by `db.get(Model, id)` bypasses
  the filter and can resurrect a Deleted row.
- **Bulk operations** must exclude Deleted ids and report `not_found`, not apply to
  them.
- **Aggregates** (dashboard counts, `x-total-count`) must include `live`.
- **Guards** count live rows only. The last-Administrator guard ignores Deleted Users;
  a Role held only by Deleted Users is deletable.
- **Tests create tables from metadata**, but soft-delete uniqueness is recreated in the
  Alembic migrations too. Change both if you touch it.

## Practice

```bash
uv run pytest tests/test_role_soft_delete.py tests/test_task_mutation.py -q
uv run pytest tests/test_migrations.py -q
```

Find every opt-in filter in the codebase:

```bash
rg -n "\blive\(" src/app
rg -n "get_live\(" src/app
```

Then read `src/app/core/audit.py` — it is only ~70 lines and is the whole mechanism.

## Primary source

[ADR-0005 — Soft delete and audit columns](../../../docs/adr/0005-soft-delete-and-audit-columns.md)
is the authoritative explanation of the alternatives and consequences. For the SQL
feature, see [SQLAlchemy — Indexes](https://docs.sqlalchemy.org/en/20/core/constraints.html#indexes).

## Next

[0008 · Understand errors and cross-cutting conventions](0008-understand-errors-and-cross-cutting-conventions.md)

---

_Ask your teacher to show you the SQL emitted by a `live(...)` query if the explicit
filter still feels abstract._
