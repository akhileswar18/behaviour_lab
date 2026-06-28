# Narrative Test Fixtures

Fixtures in this directory represent immutable persisted run records used to prove ordering,
read-only behavior, and deterministic reconstruction.

## Rules

- Fixture identifiers and timestamps are fixed; never generate them from randomness or the
  current clock.
- Text and JSON golden files use UTF-8, LF line endings, sorted JSON keys, and a trailing
  newline.
- Tests may shuffle copies of fixture inputs, but must not mutate the canonical fixture data.
- Update a golden file only when the related contract intentionally changes. Review the full
  diff and document the contract decision in the feature specification before accepting it.
- Never regenerate goldens automatically during a normal test run.
- Fixture builders may persist records only into the isolated test database supplied by the
  test; they must never target the developer's local simulation database.
