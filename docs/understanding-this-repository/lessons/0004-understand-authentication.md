# 0004 · Understand authentication

> **Time:** 25 minutes · **Prerequisites:** lessons 0002–0003 · **Win:** explain what
> happens on login, refresh, logout, and password reset.

## Why this matters

Authentication is the most security-sensitive part of the service and the part most
likely to surprise you. This repository does **not** use the common stateless-JWT
refresh pattern; it keeps a server-side Session so logout and token-reuse detection
are real. Understanding that choice makes the rest of the auth code predictable.

## Three credentials

| Credential    | Form                                        | Stored server-side?                      | Lifetime         |
| ------------- | ------------------------------------------- | ---------------------------------------- | ---------------- |
| Password      | User string, min 8 chars                    | Argon2id hash in `users.hashed_password` | until changed    |
| Access token  | HS256 JWT: `sub`, `sid`, `pv`, `iat`, `exp` | No                                       | 15 min           |
| Refresh token | 256-bit opaque random string                | SHA-256 hash in `sessions`               | 30 days, sliding |

The **Session row is the login**. The access token names it (`sid`); the refresh token
proves it.

## Login (`POST /auth/login`)

```
email + password
      │
      ▼
normalize_email → find live User
      │  missing / Google-only / wrong password ⇒ 401 invalid_credentials (same detail)
      ▼
generate refresh token → store SHA-256 hash in a new Session
      │
      ├─► access JWT (sub, sid, pv, iat, exp)
      └─► raw refresh token (returned once; only the hash is stored)
```

Code: `src/app/api/v1/endpoints/auth.py:172` and `_issue_session_tokens` (line 111).
Hashing and JWT creation: `src/app/core/security.py`.

> Registration (`POST /auth/register`) follows the same session issuance, but always
> assigns `rol_member`. There is no HTTP path that creates an Administrator; the first
> one comes from the `ADMIN_EMAIL`/`ADMIN_PASSWORD` seed.

## Refresh rotation (`POST /auth/refresh`)

Each Session stores the **current** and **previous** refresh hashes.

| Presented token matches                  | Result                                                                        |
| ---------------------------------------- | ----------------------------------------------------------------------------- |
| current hash                             | Rotate: previous ← old current, current ← new; extend expiry; return new pair |
| previous hash                            | **Reuse detected** — revoke the whole Session, commit, `401 unauthorized`     |
| neither                                  | `401 unauthorized`                                                            |
| revoked/expired session, or Deleted User | `401 unauthorized`                                                            |

The commit before raising matters: `get_db` rolls back on an exception, and the
revocation must survive that rollback. See `auth.py:300–305`.

## Logout and password change

- `POST /auth/logout` revokes the Session named by the access token's `sid`. It is
  idempotent (`204` even if already revoked).
- `PUT /password` verifies the current password, hashes the new one, and revokes every
  **other** session while keeping the current one signed in. Deliberately, it does not
  bump `password_version`.

## Password reset — the `pv` claim

```
POST /auth/forgot-password
   always 202, even for unknown/Deleted emails
   live User → replace pending token row (hashed, 30 min) → email the link
        │
        ▼
POST /auth/reset-password
   atomically mark token used → set password → password_version += 1
   → revoke every Session
```

Access tokens carry the `password_version` at issue time in the `pv` claim.
`get_current_user` and the event stream compare it with the User's current value; a
stale token is `401`. A missing `pv` reads as `0`, so tokens minted before the field
existed keep working until the first reset.

Code: `auth.py:333` (forgot), `auth.py:383` (reset), `src/app/core/mailer.py`.

> Anti-enumeration is intentional: the request endpoint does the same outward thing for
> unknown, live, and Deleted addresses. Do not "improve" it into a `404`.

## Google sign-in (`POST /auth/google`)

1. Verify the Google ID token server-side: RS256 signature against Google's JWKS,
   `aud`, both accepted `iss` spellings, `exp`, plausible `iat`, and
   `email_verified: true`.
2. Match a returning identity on `users.google_sub` — **never on email alone**.
3. No subject match but the verified email belongs to a live User ⇒ `409 email_taken`.
   Auto-linking would let a pre-registered address capture the real owner's identity.
4. Otherwise provision a passwordless Member.
5. A Deleted User releases both email and Google subject.

Code: `src/app/core/google.py` and `auth.py:205`. See ADR-0009.

## Practice

Run the tests that describe these flows:

```bash
uv run pytest tests/test_auth_register.py tests/test_auth_session.py -q
uv run pytest tests/test_password_reset.py -q
```

Read `tests/test_auth_session.py` and find the test for refresh-token reuse. Then read
`auth.py:276–324` alongside it. The test is the executable specification.

## Primary source

[OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
for the security reasoning; [RFC 7519](https://datatracker.ietf.org/doc/html/rfc7519)
for the JWT claims. The repository's own
[ADR-0002](../../../docs/adr/0002-stateful-refresh-token-sessions.md) and
[ADR-0008](../../../docs/adr/0008-password-reset.md) explain the choices.

## Next

[0005 · Understand authorization](0005-understand-authorization.md)

---

_Ask your teacher to walk through refresh-token reuse detection line by line if the
rollback-before-raise detail is still fuzzy._
