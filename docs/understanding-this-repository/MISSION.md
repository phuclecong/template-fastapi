# Mission: Understand this FastAPI repository

## Why

A junior developer is joining this codebase and needs to become productive without
guessing. The goal is not to memorise every file — it is to build an accurate mental
model of how the service is put together, so that a new feature or bug fix can be
placed in the right layer with confidence.

## Success looks like

- Trace any HTTP request from the URL, through FastAPI dependencies and the endpoint,
  into SQLAlchemy, and back out as a response.
- Explain the three credential types (password, access token, refresh token) and what
  happens on login, refresh, logout, and password reset.
- Predict whether an action returns `401`, `403`, `404`, `409`, or `400` from the
  authorization and soft-delete rules.
- Read the ORM models and know which tables and relationships a change will touch.
- Add or change an endpoint safely: update the contract, code, migration if needed,
  and tests — then run the checks.
- Find the decision behind a design choice in `GLOSSARY.md`, `docs/adr/`, or
  `docs/feature/spec.md` instead of reverse-engineering it from code.

## Constraints

- The learner is a junior developer; explanations start concrete and only then abstract.
- Lessons are written, self-paced, and short enough to finish in one sitting.
- No quizzes and no questions. Learning is driven by reading, running commands, and
  observing real behaviour.
- Lessons live in `docs/understanding-this-repository/`.
- The code is the final authority. When this course and the code disagree, the code wins.

## Out of scope

- The reference frontend and its TypeScript/MSW layer.
- Deep distributed-systems topics (multi-region, brokers, Kubernetes).
- Rewriting the architecture or debating its choices. The course explains what is
  there and why, using the ADRs.
- Performance tuning and security auditing beyond understanding the implemented rules.
