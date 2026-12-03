# 0003 · Read the data model

> **Time:** 20 minutes · **Prerequisites:** lesson 0002 · **Win:** read any model and
> know which tables and relationships a change touches.

## Why this matters

Every endpoint is ultimately a query or a mutation over six tables. If you can hold the
entity relationships in your head, the endpoint code becomes obvious — and you can spot
where a new field or foreign key belongs.

## The entities

```
                 ┌──────────┐        ┌──────────┐
                 │  roles   │        │  users   │
                 │ id (PK)  │        │ id (PK)  │
                 │ title    │        │ email    │
                 │ status   │        │ password │
                 └────┬─────┘        └────┬─────┘
                      │                   │
                      │   ┌───────────────┴──────────────┐
                      │   │                              │
                 ┌────▼───▼─────┐              ┌─────────▼────────┐
                 │  user_roles  │              │     sessions     │
                 │ user_id (PK) │              │ id (PK)          │
                 │ role_id (PK) │              │ user_id (FK)     │
                 └──────────────┘              │ refresh hashes   │
                                               └──────────────────┘
                 ┌──────────┐
                 │  tasks   │        ┌──────────────────────┐
                 │ id (PK)  │        │ password_reset_tokens│
                 │ title    │        │ user_id (unique FK)  │
                 │ status   │        │ token_hash           │
                 │ assignee ├───────►│                      │
                 └──────────┘        └──────────────────────┘
                      │
                      └── assignee_id → users.id (SET NULL on delete)
```

## Each model in one line

| Model                | Table                   | Key facts                                                                                                                |
| -------------------- | ----------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `User`               | `users`                 | UUID string id; email unique among live rows; `hashed_password` nullable (Google-only); `google_sub`; `password_version` |
| `UserRole`           | `user_roles`            | Composite PK `(user_id, role_id)`; no audit columns; `role` loaded with `selectin`                                       |
| `Role`               | `roles`                 | `rol_<uuid4>` id; case-insensitive unique title among live rows; `active`/`inactive`; System Roles have fixed ids        |
| `Task`               | `tasks`                 | title, optional description/priority/due date, `status`, `previous_status`, `assignee_id`                                |
| `Session`            | `sessions`              | refresh-token hashes, expiry, `revoked_at`; no soft-delete or audit mixins                                               |
| `PasswordResetToken` | `password_reset_tokens` | one row per User, hashed token, expiry, `used_at`; no audit mixins                                                       |

Files: `src/app/models/user.py`, `role.py`, `task.py`, `session.py`,
`password_reset_token.py`.

## Two mixins carry the cross-cutting columns

`src/app/models/mixins.py` defines:

```python
class AuditMixin:          # applied to User, Role, Task
    created_at, updated_at, created_by, updated_by

class SoftDeleteMixin:     # applied to User, Role, Task
    deleted_at, deleted_by
```

`Session` and `PasswordResetToken` deliberately skip both: their lifecycle is
credentials, not workspace content, and they carry their own
`created_at`/`expires_at`/`revoked_at` (or `used_at`).

## Three details that confuse newcomers

### 1. Why relationships use `lazy="selectin"`

Async SQLAlchemy cannot lazy-load an attribute after the query returns — there is no
greenlet to run the follow-up SQL. So `User.role_links` is declared `lazy="selectin"`,
which loads the join rows in the same query round-trip. See
[SQLAlchemy — Relationship Loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html).

### 2. `role_links` versus `roles`

`role_links` is the stored join rows. `roles` is an **association proxy** over them:

```python
roles = association_proxy("role_links", "role",
                          creator=lambda role: UserRole(role=role))
```

Reading `user.roles` gives `Role` objects; assigning a list replaces the link rows.
The endpoint `PUT /users/{id}/roles` assigns `target.roles = [...]` and the proxy does
the insert/delete work. Keeping the link rows (not just a secondary join) means a User
can still be serialized if a Role row has vanished — `src/app/schemas/user.py` degrades
to the stored id instead of raising `500`.

### 3. Partial unique indexes

Email, Google subject, and Role title are unique **only among live rows**. The model
declares this explicitly:

```python
Index("ix_users_email", "email", unique=True,
      sqlite_where=text("deleted_at IS NULL"),
      postgresql_where=text("deleted_at IS NULL"))
```

That is what allows a Deleted account's email — or a Deleted Role's title — to be
reused. Live duplicates still conflict.

## Enums live beside the models

- `src/app/models/task.py`: `Status` (`todo`, `in-progress`, `done`, `blocked`) and
  `Priority` (`low`, `medium`, `high`).
- `src/app/models/role.py`: `RoleStatus` (`active`, `inactive`) and the fixed ids
  `ADMIN_ROLE_ID = "rol_admin"`, `MEMBER_ROLE_ID = "rol_member"`.

Schemas import these enums, so the wire values and the stored values cannot drift.

## Practice

Inspect the actual schema rather than trusting the diagram:

```bash
sqlite3 dev.db ".tables"
sqlite3 dev.db ".schema users"
sqlite3 dev.db ".schema user_roles"
```

Or introspect the metadata from Python:

```bash
uv run python -c "
from app.core.database import Base
import app.models
for name, table in sorted(Base.metadata.tables.items()):
    print(name, '->', ', '.join(c.name for c in table.columns))
"
```

Then read `src/app/models/user.py` top to bottom. Notice that `UserRole` is defined in
the same module as `User`, and that `is_administrator` has both a Python body and a SQL
expression (`inplace.expression`).

## Primary source

[SQLAlchemy 2.0 — ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html)
and [Asyncio extension](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
cover `Mapped`, `mapped_column`, `selectin`, and `AsyncSession`.

## Next

[0004 · Understand authentication](0004-understand-authentication.md)

---

_Ask your teacher to explain `association_proxy` or partial indexes in more depth if
either felt abrupt._
