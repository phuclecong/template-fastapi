# 0005 · Understand authorization

> **Time:** 20 minutes · **Prerequisites:** lesson 0004 · **Win:** predict whether an
> action returns `401`, `403`, `404`, or `409` before reading the handler.

## Why this matters

Authentication answers _who are you_; authorization answers _what may you do_. This
repository keeps authorization deliberately small — one privileged role, task
ownership, and a few guards. Learn the small rule set and you can reason about every
endpoint.

## Two guards, one decision

```python
# src/app/api/v1/dependencies.py
get_current_user   # 401 if no/invalid/stale token, or the User is Deleted
get_current_admin  # 403 unless the User's Role set contains rol_admin
```

Endpoints declare what they need:

```python
_current_user: Annotated[User, Depends(get_current_user)]  # any authenticated User
admin:         Annotated[User, Depends(get_current_admin)]  # Administrator only
```

## Administrator is an identity, not a title

```python
# src/app/models/user.py
def is_administrator(self) -> bool:
    return any(link.role_id == ADMIN_ROLE_ID for link in self.role_links)
```

- `ADMIN_ROLE_ID` is the fixed string `"rol_admin"`.
- Renaming the "Administrator" Role changes nothing.
- A custom Role called "Admin" grants nothing.
- There is no role hierarchy: access is the union of held Roles, and the only
  privileged check is "does the set contain `rol_admin`?"
- Inactive Roles stay in a held set but grant nothing and cannot be newly added.

See [ADR-0004](../../../docs/adr/0004-configurable-roles-with-system-roles.md) and
[ADR-0010](../../../docs/adr/0010-users-hold-many-roles.md).

## Task ownership

`src/app/api/v1/endpoints/tasks.py`:

```python
def _is_assignee_or_admin(task, user):
    return user.is_administrator or task.assignee_id == user.id
```

- A Member may update/delete only tasks assigned to them.
- A Member may reassign a task they already own, but **cannot** acquire someone
  else's task by setting `assigneeId` to themselves: ownership is checked before the
  assignee change.
- An Administrator may mutate any task.
- Bulk update applies the same rule per id; failures are reported in `failed`, not
  rolled back as a batch.

## The authorization matrix

| Action                                 | Member                              | Administrator                 |
| -------------------------------------- | ----------------------------------- | ----------------------------- |
| Read own profile, update own name      | ✅                                  | ✅                            |
| List Users / Roles / Tasks / Dashboard | ✅                                  | ✅                            |
| Create a Task                          | ✅                                  | ✅                            |
| Update/delete own assigned Task        | ✅                                  | ✅                            |
| Update/delete another's Task           | ❌ `403`                            | ✅                            |
| Reassign own Task                      | ✅                                  | ✅                            |
| Reassign another's Task                | ❌ `403`                            | ✅                            |
| Bulk update                            | own tasks apply; others in `failed` | all                           |
| Import Tasks                           | ❌ `403`                            | ✅                            |
| Export Tasks                           | ✅                                  | ✅                            |
| Replace a User's Role set              | ❌ `403`                            | ✅                            |
| Delete a User                          | ❌ `403`                            | ✅ (not self, not last admin) |
| Create/update/delete Roles, bulk ops   | ❌ `403`                            | ✅                            |
| Stream events                          | ✅                                  | ✅                            |

## The last-Administrator guards

The workspace must never be left without an Administrator.

| Attempt                                                | Result                      |
| ------------------------------------------------------ | --------------------------- |
| Remove `rol_admin` from the last live Administrator    | `409 last_administrator`    |
| Delete the last live Administrator                     | `403 forbidden`             |
| Delete your own account (even if another admin exists) | `403 forbidden`             |
| Delete/act on a **Deleted** Administrator              | It does not count as "last" |

On PostgreSQL, `_lock_administrator_role` takes a `SELECT … FOR UPDATE` on the
Administrator Role row to serialize concurrent count-and-write checks. SQLite ignores
`FOR UPDATE`; tests run there, so the guard is best-effort on SQLite and real on
Postgres. See `src/app/api/v1/endpoints/users.py`.

## Practice

Run the authorization-heavy tests:

```bash
uv run pytest tests/test_user_roles.py tests/test_role_writes.py \
               tests/test_role_soft_delete.py tests/test_task_mutation.py -q
```

Optionally observe a `403` directly:

```bash
# 1. register a Member and keep the accessToken
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H 'content-type: application/json' \
  -d '{"name":"Member","email":"member@example.com","password":"correct horse battery staple"}'

# 2. attempt an Administrator-only action
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8000/api/v1/roles \
  -H "Authorization: Bearer <memberAccessToken>" \
  -H 'content-type: application/json' \
  -d '{"title":"Reviewer"}'
# 403
```

The response body is an RFC 9457 problem detail with `"code":"forbidden"`.

## Primary source

[OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
for server-side, deny-by-default reasoning. The repository's
[ADR-0010](../../../docs/adr/0010-users-hold-many-roles.md) explains why the Role set is
a union with no hierarchy.

## Next

[0006 · Understand tasks and the status machine](0006-understand-tasks-and-the-status-machine.md)

---

_Ask your teacher why registration can never create an Administrator — it is a
deliberate bootstrap decision, not an oversight._
