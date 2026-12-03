# Glossary — domain terms mapped to code

The canonical definitions are in [`GLOSSARY.md`](../../../GLOSSARY.md). This page adds
the code identifiers so you can move from a term to a file quickly. Use the canonical
term everywhere; avoid the listed synonyms.

| Term                 | Definition (short)                                                                                         | Code                                                              |
| -------------------- | ---------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| **User**             | A person with an account, unique by case-insensitive email among live Users, holding a non-empty Role set. | `src/app/models/user.py:User`                                     |
| **Profile**          | The authenticated User's own identity: name editable, email and Roles read-only.                           | `PATCH /users/me`, `src/app/schemas/user.py:UpdateProfileRequest` |
| **Role**             | A named capability level; Administrator/Member are System Roles, the rest are labels.                      | `src/app/models/role.py:Role`                                     |
| **Role set**         | The non-empty set of Roles a User holds; access is the union.                                              | `user_roles` table; `User.roles` association proxy                |
| **System Role**      | Built-in Administrator (`rol_admin`) or Member (`rol_member`); cannot be deactivated or deleted.           | `src/app/models/role.py:SYSTEM_ROLE_IDS`                          |
| **Role status**      | `active` (assignable) or `inactive` (kept for holders, not assignable).                                    | `src/app/models/role.py:RoleStatus`                               |
| **Task**             | A unit of work on the shared board.                                                                        | `src/app/models/task.py:Task`                                     |
| **Assignee**         | The User responsible for a Task; may be unassigned. Non-admins can mutate only their own.                  | `Task.assignee_id`                                                |
| **Audit actor**      | The User recorded as creator/last updater/deleter; distinct from Assignee.                                 | `created_by`, `updated_by`, `deleted_by`                          |
| **Deleted**          | Soft-deleted: retained in storage, invisible and immutable via the API, excluded from lists/counts.        | `deleted_at`, `src/app/core/audit.py:live`                        |
| **Task status**      | `todo`, `in-progress`, `done`, `blocked`; forward path only, `blocked` is a pause.                         | `src/app/models/task.py:Status`                                   |
| **Priority**         | `low`, `medium`, `high`, or unset.                                                                         | `src/app/models/task.py:Priority`                                 |
| **Dashboard**        | Workspace-wide Task totals, distributions, and busiest assignees.                                          | `GET /dashboard/summary`                                          |
| **Session**          | An authenticated login holding the refresh credential.                                                     | `src/app/models/session.py:Session`                               |
| **Access token**     | JWT that authenticates a request.                                                                          | `src/app/core/security.py:create_access_token`                    |
| **Refresh token**    | Opaque credential used to obtain a new access token; rotated each use.                                     | `src/app/core/security.py:generate_refresh_token`                 |
| **Google sign-in**   | Federated login: Google vouches for identity; the SPA exchanges an ID token.                               | `POST /auth/google`, `src/app/core/google.py`                     |
| **ID token**         | Short-lived Google-signed credential asserting who is signing in.                                          | `GoogleIdentity`                                                  |
| **Google subject**   | Google's stable account id; stored in `users.google_sub`, never returned.                                  | `User.google_sub`                                                 |
| **Google-only User** | A User with no password; Forgot password may set a first one.                                              | `hashed_password is None`                                         |
| **Password change**  | Setting a new password by supplying the current one.                                                       | `PUT /password`                                                   |
| **Password reset**   | Setting a new password via an emailed Reset token.                                                         | `POST /auth/reset-password`                                       |
| **Reset token**      | Single-use expiring secret authorising one Password reset.                                                 | `src/app/models/password_reset_token.py`                          |

## Code-only concepts worth knowing

| Concept                        | Where                                      | Why it exists                                              |
| ------------------------------ | ------------------------------------------ | ---------------------------------------------------------- |
| **Audit columns**              | `src/app/models/mixins.py:AuditMixin`      | Last-writer attribution as one atomic timestamp/actor pair |
| **Soft-delete columns**        | `src/app/models/mixins.py:SoftDeleteMixin` | A nullable instant _is_ the flag; no boolean               |
| **`live(model)` / `get_live`** | `src/app/core/audit.py`                    | Explicit opt-in filter; no global query filter             |
| **Association proxy `roles`**  | `src/app/models/user.py`                   | Writable `Role` view over `role_links`                     |
| **`role_links`**               | `src/app/models/user.py`                   | Keeps the stored role id even if the Role row vanishes     |
| **Password version (`pv`)**    | `users.password_version`, JWT claim        | Invalidates access tokens after a password reset           |
| **Problem detail**             | `src/app/core/errors.py`                   | RFC 9457 error envelope with a stable `code`               |
| **Live event bus**             | `src/app/core/events.py`                   | In-process fan-out for SSE invalidation                    |
| **Contract coverage**          | `tests/test_contract_coverage.py`          | Fails when a contract operation is unimplemented           |
