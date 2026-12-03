# Understanding this repository

A short, self-paced course for a junior developer joining this FastAPI codebase. It
takes you from "I can run it" to "I can place a change in the right layer and prove it
with tests."

There are **no quizzes and no questions**. Each lesson is a written walkthrough, a
runnable exercise whose output you can observe, and one primary source to read next.
Use the reference pages as your daily lookup after the first pass.

## The repository in one paragraph

This is a single-tenant, contract-first FastAPI service for an authenticated dashboard:
Users hold a non-empty set of Roles and work a shared Task board. The OpenAPI contract
in [`docs/openapi.yaml`](../openapi.yaml) is the source of truth, the implementation
lives under [`src/app/`](../../src/app/), and the tests drive the real ASGI app against
a per-test SQLite database. Authentication uses a short-lived JWT access token plus a
stateful, rotating refresh-token Session. Deletion is soft, with last-writer audit
columns. A small in-process bus feeds an SSE invalidation stream. PostgreSQL is used in
production; SQLite locally and in tests.

## How to use this course

1. **Run the app first** (lesson 0001). Reading code without seeing it run is slower.
2. **Follow the order** if the stack is new. Each lesson assumes the previous one.
3. **Run the practice commands.** The output is the feedback loop; there is no quiz.
4. **Keep the reference pages open** while reading code.
5. **Treat the code as the authority.** If this course and the code disagree, the code
   wins — then ask your teacher to update the lesson.

## Lessons

| #   | Lesson                                                                                                                     | Win                                                                    | Time   |
| --- | -------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ------ |
| 1   | [Orient yourself and run the app](lessons/0001-orient-yourself-and-run-the-app.md)                                         | A running API and a map of the repository                              | 15 min |
| 2   | [Trace a request through the layers](lessons/0002-trace-a-request-through-the-layers.md)                                   | Follow any endpoint from URL to SQL and back                           | 20 min |
| 3   | [Read the data model](lessons/0003-read-the-data-model.md)                                                                 | Know which tables and relationships a change touches                   | 20 min |
| 4   | [Understand authentication](lessons/0004-understand-authentication.md)                                                     | Explain login, refresh, logout, and reset                              | 25 min |
| 5   | [Understand authorization](lessons/0005-understand-authorization.md)                                                       | Predict `401`/`403`/`404`/`409` from the rules                         | 20 min |
| 6   | [Understand tasks and the status machine](lessons/0006-understand-tasks-and-the-status-machine.md)                         | Predict which Task writes succeed, and why import bypasses the machine | 25 min |
| 7   | [Understand soft delete and audit](lessons/0007-understand-soft-delete-and-audit.md)                                       | Query Deleted rows correctly and trust the audit pair                  | 20 min |
| 8   | [Understand errors and cross-cutting conventions](lessons/0008-understand-errors-and-cross-cutting-conventions.md)         | Make a new endpoint behave like the rest of the API                    | 20 min |
| 9   | [Understand the tests and change safely](lessons/0009-understand-the-tests-and-change-safely.md)                           | A repeatable checklist for safe changes                                | 20 min |
| 10  | [Understand configuration, migrations, and deployment](lessons/0010-understand-configuration-migrations-and-deployment.md) | Diagnose startup and deploy failures                                   | 20 min |

Total: roughly three hours, best split across two or three sittings.

## Reference pages

These are the compressed, quick-lookup versions. They are designed to be revisited.

| Page                                                          | Use it for                                             |
| ------------------------------------------------------------- | ------------------------------------------------------ |
| [Architecture map](reference/architecture-map.md)             | Where a piece of code belongs                          |
| [Request trace](reference/request-trace.md)                   | Four annotated end-to-end traces                       |
| [Auth and roles](reference/auth-and-roles.md)                 | Credentials, session lifecycle, authorization matrix   |
| [Errors and conventions](reference/errors-and-conventions.md) | Error codes, 400 vs 422, pagination, time, SSE         |
| [Commands](reference/commands.md)                             | Setup, run, test, lint, migrate, inspect, troubleshoot |
| [Glossary](reference/glossary.md)                             | Domain term → code identifier                          |

## Suggested paths

- **New to the stack:** lessons 1 → 10 in order.
- **Working on auth:** 2 → 3 → 4 → 5, then the [auth reference](reference/auth-and-roles.md).
- **Working on Tasks:** 2 → 3 → 5 → 6, then ADR-0006 and the spec.
- **Working on persistence:** 3 → 7 → 9 → 10, then the migrations.
- **Reviewing a PR:** the [architecture map](reference/architecture-map.md), the
  [error conventions](reference/errors-and-conventions.md), and lesson 9's checklist.

## Ground rules

- Use the vocabulary in [`GLOSSARY.md`](../../GLOSSARY.md) exactly. It distinguishes
  **Assignee** from **Audit actor**, and **Deleted** from suspension.
- When a design looks surprising, read the ADR before assuming it is a bug:
  soft delete, CSV import bypassing the status machine, and never auto-linking Google
  accounts are all deliberate.
- The contract is tested, not aspirational:
  [`tests/test_contract_coverage.py`](../../tests/test_contract_coverage.py) fails on
  drift.
- Do not commit or push automatically; the repository owner reviews changes first
  ([`AGENTS.md`](../../AGENTS.md)).

## Workspace files

- [`MISSION.md`](MISSION.md) — the reason this course exists and what success means.
- [`RESOURCES.md`](RESOURCES.md) — annotated, high-trust sources for each topic.
- [`NOTES.md`](NOTES.md) — teaching preferences and session state.
- [`learning-records/`](learning-records/) — decision-grade notes about the learner's
  starting point.

---

_Your teacher is available for follow-up questions at any point. Ask for a deeper
walkthrough, a different example, or help reading a specific file._
