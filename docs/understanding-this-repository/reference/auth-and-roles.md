# Auth and roles reference

## Three credentials, three jobs

| Credential    | Form                                          | Stored where                                        | Lifetime                                       | Purpose                    |
| ------------- | --------------------------------------------- | --------------------------------------------------- | ---------------------------------------------- | -------------------------- |
| Password      | User-chosen string (min 8)                    | Argon2id hash in `users.hashed_password` (nullable) | until changed                                  | Proves identity at login   |
| Access token  | Signed JWT (`sub`, `sid`, `pv`, `iat`, `exp`) | nowhere server-side                                 | 15 min (`ACCESS_TOKEN_EXPIRE_MINUTES`)         | Authenticates each request |
| Refresh token | Opaque random string                          | SHA-256 hash in `sessions.refresh_token_hash`       | 30 days, sliding (`REFRESH_TOKEN_EXPIRE_DAYS`) | Obtains a new access token |

A `Session` row is the login. It stores the current and previous refresh-token hashes,
an expiry, and `revoked_at`.

## Session lifecycle

```
register / login / google
        │
        ▼
  create Session ──► return accessToken + refreshToken
        │
        ├── refresh ──► rotate: previous = old, current = new
        │                (old token presented again ⇒ revoke whole session)
        │
        ├── logout ───► revoke this Session
        │
        └── password reset ──► revoke every Session; bump password_version
```

### Access-token validation (`get_current_user`)

1. Read the `Authorization: Bearer <token>` header.
2. Decode the JWT (HS256, `JWT_SECRET`); failure ⇒ `401 unauthorized`.
3. Require a non-empty `sub` claim.
4. Load a **live** User by `sub`; missing/Deleted ⇒ `401`.
5. Compare the token's `pv` claim with `users.password_version`; stale ⇒ `401`.

A token minted before the `pv` claim existed reads as `0`, matching users whose
password has never been reset.

### Refresh rotation and reuse detection

`POST /auth/refresh` hashes the presented token and looks for it as either the
session's current or previous hash.

| Presented token             | Result                                                         |
| --------------------------- | -------------------------------------------------------------- |
| Current hash, session live  | Rotate; return a new access + refresh pair                     |
| Previous hash               | Reuse detected: revoke the session, commit, `401 unauthorized` |
| Unknown / revoked / expired | `401 unauthorized`                                             |
| User Deleted                | `401 unauthorized`                                             |

### Password reset

| Step    | Endpoint                     | Behaviour                                                                                                                                                            |
| ------- | ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Request | `POST /auth/forgot-password` | Always `202`, even for unknown/Deleted emails. A live user gets a single-use, hashed, 30-minute token (replacing any pending row). The link is emailed after commit. |
| Consume | `POST /auth/reset-password`  | Atomically marks the token used, sets the password, bumps `password_version`, revokes all sessions. Invalid/expired/used ⇒ `400 invalid_token`.                      |

Delivery is a seam: console in development, SMTP when configured, discard in
production without SMTP. See ADR-0008.

### Google sign-in

1. The SPA sends a Google ID token to `POST /auth/google`.
2. The backend verifies the RS256 signature against Google's JWKS, plus `aud`, `iss`,
   `exp`, `iat`, and `email_verified: true`.
3. Match on `users.google_sub` (never on email alone).
4. No match + verified email already owned by a live User ⇒ `409 email_taken`.
5. No match + new email ⇒ provision a passwordless Member.
6. A Deleted User releases both email and Google subject.

See ADR-0009.

## Roles and authorization

### The role model

- A User holds a **non-empty set** of Roles through `user_roles`.
- Two System Roles have fixed ids: `rol_admin` (Administrator) and `rol_member`
  (Member). They cannot be deactivated or deleted.
- Custom Roles are assignment labels. They grant **nothing**.
- Access is the union of held Roles, but the only privileged check is: does the set
  contain `rol_admin`? There is no hierarchy.
- Inactive Roles stay in a held set but grant nothing and cannot be newly added.
- Admin status is checked by **identity**, not title, so renaming "Administrator"
  changes nothing.

### Guards

| Guard                       | Where                                      | Failure                                              |
| --------------------------- | ------------------------------------------ | ---------------------------------------------------- |
| `get_current_user`          | `src/app/api/v1/dependencies.py`           | `401 unauthorized`                                   |
| `get_current_admin`         | same                                       | `403 forbidden`                                      |
| `_ensure_assignee_or_admin` | `src/app/api/v1/endpoints/tasks.py`        | `403 forbidden`                                      |
| last-Administrator guards   | `endpoints/users.py`, `endpoints/roles.py` | `409 last_administrator` or `403 forbidden` (delete) |

### Authorization matrix

| Action                                    | Member                                       | Administrator                 |
| ----------------------------------------- | -------------------------------------------- | ----------------------------- |
| Read own profile (`GET /users/me`)        | ✅                                           | ✅                            |
| Update own name (`PATCH /users/me`)       | ✅                                           | ✅                            |
| List Users / Roles / Tasks / Dashboard    | ✅                                           | ✅                            |
| Create a Task                             | ✅                                           | ✅                            |
| Update/delete **own assigned** Task       | ✅                                           | ✅                            |
| Update/delete **another's** Task          | ❌ `403`                                     | ✅                            |
| Reassign a Task they own                  | ✅                                           | ✅                            |
| Reassign someone else's Task              | ❌ `403` (ownership checked first)           | ✅                            |
| Bulk update Tasks                         | own tasks apply; others reported in `failed` | all                           |
| Import Tasks                              | ❌ `403`                                     | ✅                            |
| Export Tasks                              | ✅                                           | ✅                            |
| Replace a User's Role set                 | ❌ `403`                                     | ✅                            |
| Delete a User                             | ❌ `403`                                     | ✅ (not self, not last admin) |
| Create/update/delete Roles, bulk role ops | ❌ `403`                                     | ✅                            |
| Stream events                             | ✅ (authenticated)                           | ✅                            |

### Last-Administrator rules

- Removing `rol_admin` from the last live Administrator ⇒ `409 last_administrator`.
- Deleting the last live Administrator ⇒ `403 forbidden`.
- An Administrator cannot delete their own account ⇒ `403 forbidden`.
- Deleted Administrators do not count toward "last".
- On PostgreSQL, the Administrator Role row is locked (`SELECT … FOR UPDATE`) to
  serialize concurrent checks; SQLite ignores the lock.

## Common status codes

| Code  | Meaning in this repo                                                                                                                                    |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `400` | Semantic/validation problem (`validation_error`, `invalid_request`, `invalid_token`, `empty_roles`, `duplicate_roles`, `unknown_role`, `inactive_role`) |
| `401` | Missing/invalid/stale access token, bad login, bad refresh, Deleted identity (`unauthorized`, `invalid_credentials`)                                    |
| `403` | Authenticated but not allowed (`forbidden`)                                                                                                             |
| `404` | Resource absent — including soft-Deleted rows                                                                                                           |
| `409` | Conflict (`conflict`, `email_taken`, `last_administrator`, duplicate title)                                                                             |
| `422` | Framework body/query validation (`validation_error`)                                                                                                    |
| `429` | Auth rate limit exceeded (`too_many_requests`)                                                                                                          |

## Related ADRs

- [ADR-0002 — Stateful refresh-token sessions](../../../docs/adr/0002-stateful-refresh-token-sessions.md)
- [ADR-0004 — Configurable roles with System Roles](../../../docs/adr/0004-configurable-roles-with-system-roles.md)
- [ADR-0008 — Password reset](../../../docs/adr/0008-password-reset.md)
- [ADR-0009 — Google sign-in](../../../docs/adr/0009-google-sign-in-verifies-id-tokens-and-never-links.md)
- [ADR-0010 — Users hold many Roles](../../../docs/adr/0010-users-hold-many-roles.md)
