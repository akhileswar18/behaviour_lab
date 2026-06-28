# Tasks: Run Narrative Observability

**Input**: Design documents from `/specs/001-run-narrative-observability/`
**Scope of this revision**: Preserve the landed Setup, Foundation, and US1 work; close only the remaining narration, digest, internals, trajectory, and front-door gaps.

**Tests**: Tests are mandatory and precede implementation in every remaining story phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: May run in parallel after stated prerequisites because it touches an independent file.
- **[Story]**: Maps the task to a specification user story.
- All paths are repository-relative beneath `C:\Users\akhil\behaviour_lab`.

## Non-negotiable Constraints

- Narrative reconstruction is strictly read-only: no writes to simulation tables.
- Do not add simulation-side fields or instrumentation; omit unrecorded internals gracefully.
- Narration and digest are pure and deterministic: no model calls, randomness, clocks, locale-sensitive behavior, or unstable iteration.
- Never echo stored message content in a narrated line.
- Phaser/world-view synchronization remains out of scope.

---

## Phase 1: Setup — Landed

- [X] T001 Create narrative and fixture package initializers in `app/narrative/__init__.py` and `tests/fixtures/narrative/__init__.py`
- [X] T002 [P] Document immutable fixture, golden-file encoding, and intentional-update rules in `tests/fixtures/narrative/README.md`

---

## Phase 2: Foundation — Unified Run Timeline — Landed

- [X] T003 Build persisted-run fixture variants in `tests/fixtures/narrative/run_factory.py`
- [X] T004 [P] Add narrative DTO contract tests in `tests/contract/test_narrative_contract.py`
- [X] T005 [P] Add deterministic total-order and deduplication tests in `tests/unit/test_narrative_ordering.py`
- [X] T006 [P] Add deterministic state-delta tests in `tests/unit/test_narrative_deltas.py`
- [X] T007 [P] Add timeline assembly and edge-case integration tests in `tests/integration/test_run_timeline_service.py`
- [X] T008 [P] Add query-only reconstruction tests in `tests/integration/test_narrative_read_only.py`
- [X] T009 Implement narrative read models in `app/narrative/models.py`
- [X] T010 [P] Implement canonical total ordering in `app/narrative/ordering.py`
- [X] T011 [P] Implement completed-run boundary resolution in `app/narrative/run_boundaries.py`
- [X] T012 [P] Implement query-only persistence access in `app/narrative/read_repository.py`
- [X] T013 Implement timeline merging, quiet ticks, deltas, and trajectories in `app/narrative/timeline.py`
- [X] T014 Implement `list_replayable_runs()` and `get_run_timeline(run_id)` in `app/narrative/service.py`
- [X] T015 Record the green Foundation checkpoint in `specs/001-run-narrative-observability/quickstart.md`

**Foundation Acceptance Gate — Passed**: The persisted fixture reconstructs into one ordered, read-only timeline with quiet ticks, stable within-tick ordering, state deltas, and trajectories.

---

## Phase 3: User Story 1 — Screenplay Playback — Landed

- [X] T016 [P] [US1] Add playback-state and 25-scene-window tests in `tests/unit/test_playback_state.py`
- [X] T017 [P] [US1] Add Streamlit playback, speed, scrubber, and long-run tests in `tests/integration/test_run_narrative_dashboard.py`
- [X] T018 [P] [US1] Add end-to-end screenplay scenario coverage in `tests/scenario/test_run_narrative_observability.py`
- [X] T019 [US1] Implement immutable playback transitions in `app/narrative/playback.py`
- [X] T020 [US1] Implement screenplay controls, bubbles, scenes, and trajectory rendering in `app/dashboard/components/narrative.py`
- [X] T021 [US1] Implement replay selection and bounded autoplay in `app/dashboard/pages/run_narrative.py`
- [X] T022 [US1] Record the green US1 demo in `specs/001-run-narrative-observability/quickstart.md`

**US1 Acceptance Gate — Passed**: A user can play, pause, change speed, scrub, follow the selected state trajectory, and navigate a long historical run without opening raw tables.

---

## Phase 4: Priority 1 — User Story 3A: Structured Narration Rewrite

**Goal**: Replace stored-content echoing with deterministic sentences built only from structured event fields. This is a behavior rewrite, not template polishing.

**Independent Test**: No narrative line contains a raw numeric token, stored content verbatim, duplicated actor/intent phrasing, generic delta-less state text, or raw system tokens.

### Tests First

- [X] T023 [US3] Create reviewed golden narration covering messages, decisions, state deltas, world/system events, and missing optional fields in `tests/fixtures/narrative/representative_narration.txt`
- [X] T024 [P] [US3] Add pure narration tests proving sentences use structured sender, receiver, intent, tone, action, target, and deltas while rejecting numeric tokens, verbatim stored content, duplicated prefixes, generic state-change text, and raw system tokens in `tests/unit/test_narration.py`
- [X] T025 [US3] Add the hard golden gate that reconstructs the same fixture twice, varies source-row order, and asserts byte-identical narration against `tests/fixtures/narrative/representative_narration.txt` in `tests/unit/test_narration.py`
- [X] T026 [P] [US3] Add timeline-level regression coverage asserting every narrated event excludes its stored content verbatim and raw metric-like numbers while state and run-start events remain specific and readable in `tests/integration/test_run_timeline_service.py`
- [X] T027 [P] [US3] Add trajectory-chart tests proving the plotted values and Y-axis label both follow the selected metric rather than a fixed energy series in `tests/unit/test_narrative_chart.py`

### Implementation

- [X] T028 [P] [US3] Implement pure event-type/intent sentence construction with fixed deterministic templates and qualitative wording in `app/narrative/narration.py`
- [X] T029 [US3] Replace the fallback stored-content narration path so every assembled event is freshly narrated from structured fields in `app/narrative/timeline.py`
- [X] T030 [P] [US3] Extract or correct trajectory figure construction so it plots the selected field and derives its Y-axis label from that metric in `app/dashboard/components/narrative.py`
- [X] T031 [US3] Run the narration golden, integration, and trajectory regression suites and record the demo/audit result in `specs/001-run-narrative-observability/quickstart.md`

**US3A Acceptance Gate**: Two reconstructions are byte-identical; no line contains a raw number or stored message verbatim; `Ben warns: Ben warns ...` cannot occur; state lines name the changed field and direction; system events read as plain language; and the trajectory chart reflects the chosen metric.

---

## Phase 5: Priority 2 — User Story 2: Deterministic Run Digest

**Goal**: Show one deterministic summary sentence and 3–5 evidence-grounded turning-point beats above the screenplay.

**Independent Test**: A user unfamiliar with the fixture can state its main dynamic and outcome from the digest alone, while a no-arc run receives a truthful description.

### Tests First

- [X] T032 [US2] Create the reviewed golden digest with exact summary, beat facts, selection, order, and wording in `tests/fixtures/narrative/representative_digest.json`
- [X] T033 [P] [US2] Add fixed-heuristic tests for sustained need decline, single-intent behavior, unanswered proposals that cease, assertive-frequency escalation, end state, stable scoring/tiebreaks, and the five-beat cap in `tests/unit/test_run_digest.py`
- [X] T034 [US2] Add the hard golden gate that reconstructs the same fixture twice, varies input ordering, and asserts byte-identical digest facts, beat selection, ordering, serialization, and wording in `tests/unit/test_run_digest.py`
- [X] T035 [P] [US2] Add digest contract and no-notable-arc tests requiring one truthful summary plus 3–5 non-fabricated beats in `tests/contract/test_narrative_digest_contract.py`

### Implementation

- [X] T036 [P] [US2] Complete deterministic `RunDigest` and `DigestBeat` result models and stable serialization rules in `app/narrative/models.py`
- [X] T037 [US2] Implement pure fixed candidate detection, ranking, stable tiebreaking, fallback beats, and `digest(timeline)` in `app/narrative/digest.py`
- [X] T038 [US2] Attach the digest to reconstructed completed-run output without persistence or external calls in `app/narrative/service.py`
- [X] T039 [US2] Render the summary and 3–5 beats above the screenplay in `app/dashboard/components/narrative.py`
- [X] T040 [US2] Run the digest golden, no-arc, and UI acceptance suites and record the ten-second digest demo in `specs/001-run-narrative-observability/quickstart.md`

**US2 Acceptance Gate**: The digest always contains one sentence and 3–5 truthful beats; no-arc runs remain useful without invented escalation; repeated and reordered reconstructions are byte-identical.

---

## Phase 6: Priority 3 — User Story 3B: Comprehensive Internals on Demand

**Goal**: Reveal every recorded evidence field in one interaction while omitting absent fields cleanly.

**Independent Test**: Opening an event expander shows only recorded goal, intention, rationale, memory influences, candidate/chosen actions, mood/tone, location, inventory, state deltas, and existing decision evidence without changing playback position.

### Tests First

- [X] T041 [P] [US3] Extend internals contracts for comprehensive recorded fields, deterministic collection ordering, and omission of absent fields in `tests/contract/test_narrative_contract.py`
- [X] T042 [P] [US3] Add timeline integration cases for comprehensive joins and partial/missing internals without inference or new instrumentation in `tests/integration/test_run_timeline_service.py`
- [X] T043 [P] [US3] Add Streamlit AppTest coverage proving one expander shows only present internals, handles partial events without error, and preserves the active tick in `tests/integration/test_run_narrative_dashboard.py`

### Implementation

- [X] T044 [US3] Populate comprehensive event internals from already-persisted goal, intention, decision, memory, message, and snapshot records with stable ordering and graceful omission in `app/narrative/timeline.py`
- [X] T045 [US3] Implement the per-event `st.expander` evidence view with conditional sections for only recorded fields in `app/dashboard/components/narrative.py`
- [X] T046 [US3] Run internals contract, partial-data, read-only, and UI tests and record the one-interaction demo in `specs/001-run-narrative-observability/quickstart.md`

**US3B Acceptance Gate**: Every recorded evidence field is reachable in one interaction; partial events render without error; absent fields are omitted rather than inferred; playback state is preserved; and simulation tables remain unchanged.

---

## Phase 7: Priority 4 — User Story 4: Narrative as the Front Door

**Goal**: Make “Watch a run” the primary observatory entry while keeping existing detail pages as grouped secondary drill-down.

**Independent Test**: A first-time user reaches a watchable completed run without scanning a flat list of peer links.

### Tests First

- [X] T047 [P] [US4] Add landing-page tests for the primary “Watch a run” action, completed-run choice, no-run guidance, and absence of the long flat peer-link list in `tests/integration/test_run_narrative_dashboard.py`
- [X] T048 [P] [US4] Add navigation tests proving agents, communication, goals, memories, relationships, resources, social interaction, timeline, world, zones, and comparison remain reachable as grouped secondary views in `tests/integration/test_run_narrative_navigation.py`

### Implementation

- [X] T049 [P] [US4] Replace the observatory link wall with a primary “Watch a run” entry and purpose-grouped secondary analysis navigation in `app/dashboard/main.py`
- [X] T050 [P] [US4] Preserve selected-run context when navigating between the screenplay and compatible drill-down pages in `app/dashboard/pages/run_narrative.py`
- [X] T051 [US4] Run landing/navigation acceptance tests and record the first-time-user path in `specs/001-run-narrative-observability/quickstart.md`

**US4 Acceptance Gate**: A completed run is watchable from the landing surface without scanning the legacy page list; no-run guidance is clear; all existing detail surfaces remain available as secondary drill-down.

---

## Phase 8: Focused Cross-Cutting Validation

- [X] T052 [P] Add an architecture guard rejecting model-provider, randomness, clock-based generation, and simulation-write dependencies from `app/narrative` in `tests/unit/test_narrative_architecture.py`
- [X] T053 [P] Extend table-fingerprint tests across narration, digest, and internals reconstruction in `tests/integration/test_narrative_read_only.py`
- [X] T054 [P] Update the observatory usage guide for digest, clean narration, internals, and grouped navigation in `README.md`
- [X] T056 Fix need-change digest summary clause casing and lock it with a regression test in `app/narrative/digest.py` and `tests/unit/test_run_digest.py`
- [X] T057 Confirm tie-safe digest candidate ranking for absent agent IDs with a forced-tie regression test in `tests/unit/test_run_digest.py`
- [X] T055 Run the focused narrative suites plus existing dashboard regressions and record final deterministic/read-only results in `specs/001-run-narrative-observability/quickstart.md`

**Final Gate**: All remaining feature tests pass; narration and digest goldens are byte-identical across reconstructions; no simulation writes or instrumentation were introduced; and Phaser synchronization remains untouched.

---

## Dependencies & Execution Order

```text
Landed Setup + Foundation + US1
             ↓
US3A Structured Narration + Trajectory Regression
             ↓
US2 Deterministic Digest
             ↓
US3B Comprehensive Internals
             ↓
US4 Front Door
             ↓
Focused Cross-Cutting Validation
```

- T023 precedes T024–T027; all narration/chart tests exist before T028–T030; T029 depends on T028; T031 is the blocking US3A gate.
- T032 precedes T033–T035; all digest tests exist before T036–T039; T037 depends on T036, T038 on T037, T039 on T038; T040 is the blocking US2 gate.
- T041–T043 may be authored in parallel after T040; T044 follows those tests, T045 follows T044, and T046 is the US3B gate.
- T047–T048 may be authored in parallel after T046; T049–T050 may then proceed in parallel; T051 is the US4 gate.
- T052–T054 may run in parallel after T051; T055 is always last.

## Parallel Execution Examples

- **US3A tests**: T024, T026, and T027 touch independent files after T023; T025 stays sequential with T024 because both edit `tests/unit/test_narration.py`.
- **US2 tests**: T033 and T035 are independent after T032; T034 stays sequential with T033 because both edit `tests/unit/test_run_digest.py`.
- **US3B tests**: T041, T042, and T043 target separate contract, service, and UI test files.
- **US4**: T047 and T048 are independent test files; after tests exist, T049 and T050 target separate implementation files.
- **Validation**: T052, T053, and T054 target independent files.

## Focused Delivery Strategy

1. Land US3A first; its golden narration gate is the critical merge blocker.
2. Land US2 next; its byte-identical digest gate is the second merge blocker.
3. Add US3B internals without changing narration wording or simulation persistence.
4. Land US4 only after the complete narrative surface exists, so navigation work never blocks Stories 1–3.
5. Run focused architecture, read-only, and dashboard regression validation.

## Notes

- `[P]` indicates file-level parallelism only; phase and test-first gates still apply.
- Stored message content may remain metric-laden in simulation persistence; narrative code simply never echoes it.
- Candidate actions and other evidence appear only when actually persisted for that event.
- No task modifies simulation tick generation, persistence schemas, or the Phaser renderer.
- T055 completed after T052–T054 and T056–T057 passed. The final repository gate reports
  128 passed and one strict tracked embodied xfail; repository-wide Ruff passes.
- `PREEXISTING-SIM-001` exposed nondeterministic agent iteration in comparison reruns and was
  fixed by ordering agents by stable names before cloning and tick processing.
- The remaining unrelated embodied failure is tracked with a strict xfail as
  `PREEXISTING-EMBODIED-001` (cross-zone resource pathfinding costs). Strict mode turns an
  unexpected pass into a failure so the issue cannot disappear silently.
