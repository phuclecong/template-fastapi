# Teaching Notes

## Learner and preferences

- Audience: junior developer new to this repository.
- Format: written, self-paced lessons. No quizzes, no questions, no interactive
  prompts. Each lesson ends with a runnable exercise and a primary source instead.
- Lesson location: `docs/understanding-this-repository/lessons/`.
- The learner values clarity over completeness: short lessons, concrete file
  walkthroughs, and one tangible win per lesson.
- Do not auto-commit or push. The repository owner reviews all changes first.

## Teaching approach

- **Code first, abstractions second.** Every concept is anchored to a real file and a
  command whose output the learner can see.
- **One idea per lesson.** Working memory is small; lessons stay within a single
  screenful or two.
- **Name things with the glossary.** Use `User`, `Role`, `Task`, `Assignee`,
  `Deleted`, `Session`, `Access token`, `Refresh token` exactly as `GLOSSARY.md`
  defines them. Avoid the "avoid" synonyms.
- **Point at the ADR when a choice looks surprising.** Soft delete, import bypassing
  the status machine, and never auto-linking Google accounts are all deliberate.
- **Treat tests as executable documentation.** They are the fastest way to observe
  behaviour without a running server.

## Session state

- The course was authored against commit `0aca2ea` on branch
  `doc/understanding-this-repository`; 461 tests passed at authoring time.
- Lesson order is a recommendation, not a gate. A reader can jump to a lesson by
  following the reference documents.
