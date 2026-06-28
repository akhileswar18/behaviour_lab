# Implementation Plan: Run Narrative Observability

**Branch**: `001-run-narrative-observability` | **Date**: 2026-06-27 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-run-narrative-observability/spec.md`

## Summary

Add a read-only `app/narrative` package that reconstructs a completed run from existing
persisted records into transport-agnostic timeline DTOs. The package will resolve run
boundaries, deduplicate typed rows and their corresponding simulation events, compute
deterministic state deltas, apply one documented total order, and expose pure rule-based
`narrate()` and `digest()` functions. No model call, randomness, current time, locale-sensitive
formatting, or unstable collection iteration is permitted in the narrative path. A new
Streamlit “Watch a run” page will present the deterministic digest, screenplay scenes,
state trajectories, playback controls, bounded transcript window, and one-interaction
evidence disclosure; the landing page will make this the observatory front door while
retaining existing pages as secondary drill-down.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, Streamlit, SQLModel, Pydantic, pandas, pytest, lightweight charting support for gauges/graphs/maps
**Storage**: SQLite single-file persisted simulation state
**Testing**: pytest unit, contract, integration, scenario, golden-file, and Streamlit AppTest coverage
**Target Platform**: Local desktop Python runtime with a multipage Streamlit observatory
**Project Type**: Python simulation service plus local analytics dashboard and separate browser renderer
**Agent Scale Target**: Existing 2-5 agent acceptance scenarios; synthetic 500-tick navigation fixture
**Time Model**: Completed tick-based runs reconstructed from persisted run boundaries and per-tick records
**Observability Surface**: Primary Streamlit “Watch a run” page, existing secondary observatory pages, and test-visible structured DTOs
**Real-Time Transport**: N/A for this iteration; live auto-follow and renderer synchronization are deferred
**Spatial World Format**: Existing persisted zone and tile coordinates are read as optional evidence; tilemap behavior is unchanged
**Performance Goals**: Directly scrub to any tick in a 500-tick run without scanning prior scenes; render at most 25 tick scenes at once; reconstruct identical timeline, narration, and digest bytes across repeated runs
**Constraints**: Strictly read-only; existing tables only; no model calls; no randomness; no new dependency or infrastructure; fixed total ordering; no raw metrics in narration; absent fields omitted and identified as not recorded
**Scale/Scope**: One selected completed run at a time; messages, decisions, snapshots, world events, run metadata, planning references, and memory traces; no live playback or Phaser synchronization

## Constitution Check

*GATE: Passed before Phase 0 and re-checked after Phase 1 design.*

- [x] Behavior-first scope: the feature makes behavioral trajectories, escalation, stalling, communication, and outcomes understandable before adding presentation spectacle.
- [x] Python-first simplicity: it uses the existing Python, SQLModel, SQLite, Streamlit, pandas, and charting stack with no new dependency.
- [x] Modular architecture: `app/narrative` owns read models and deterministic transformations; persistence querying and Streamlit rendering remain separate consumers.
- [x] Observable-by-design: existing decisions, messages, memories, intentions, snapshots, and world events are unified without changing their simulation semantics.
- [x] Memory and persona impact: persisted memory influences and persona-linked agent identity are disclosed as evidence when recorded; no cognition state is mutated.
- [x] Communication consequences: messages appear in causal context alongside decisions, relationship consequences, state changes, and later actions.
- [x] State-over-time continuity: run boundaries, every tick scene, prior-snapshot deltas, and full state trajectories are explicitly modeled.
- [x] Structured schema discipline: timeline, internals, trajectories, and digest results use typed read models with documented contracts.
- [x] Spatial grounding: location evidence comes only from persisted zone/tile records; map rules and renderer logic are unchanged.
- [x] Renderer authority boundary: the dashboard is a read-only observer; no world, agent, or simulation mutation is possible through playback.
- [x] WebSocket discipline: no real-time transport is added; a future REST/renderer wrapper may reuse the transport-agnostic service without moving logic client-side.
- [x] Scenario-first validation: a persisted multi-agent run covers speech, silence, decisions, state change, world events, and a resolved outcome.
- [x] Dashboard-and-world-first acceptance: behavior is directly inspectable in the Streamlit narrative; deferred world synchronization is not required for this dashboard-only feature.
- [x] Local-first baseline: historical replay works from the local SQLite file with no live simulation or external service.
- [x] Experiment readiness: byte-identical reconstruction and explicit provenance preserve repeatable run analysis.

### Post-Design Re-check

Phase 1 adds DTO and service contracts only; it introduces no persisted schema, simulation
instrumentation, cloud service, model dependency, or renderer authority. The dedicated
read-only query boundary, deterministic ordering key, pure narration/digest functions, and
golden tests strengthen the constitution's reproducibility and observability requirements.
All gates remain passed.

## Project Structure

### Documentation (this feature)

```text
specs/001-run-narrative-observability/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── narrative-service.md
│   ├── run-narrative.schema.json
│   └── timeline-event.schema.json
└── tasks.md                         # Created later by /speckit.tasks
```

### Source Code (repository root)

```text
app/
├── narrative/
│   ├── __init__.py
│   ├── models.py                   # Timeline, internals, trajectory, and digest DTOs
│   ├── read_repository.py          # Query-only persisted-record access
│   ├── run_boundaries.py           # Run-to-tick range resolution
│   ├── ordering.py                 # Event priorities and total ordering key
│   ├── timeline.py                 # Canonicalization, deduplication, deltas, scenes
│   ├── narration.py                # Pure event-to-sentence templates
│   ├── digest.py                   # Pure candidate detection, ranking, wording
│   └── service.py                  # list_replayable_runs/get_run_timeline facade
├── dashboard/
│   ├── main.py                     # “Watch a run” front door and secondary navigation
│   ├── components/
│   │   └── narrative.py            # Playback, transcript, trajectory, internals rendering
│   └── pages/
│       └── run_narrative.py        # Primary completed-run narrative page
└── persistence/
    └── models.py                   # Existing tables; no modification in this feature

tests/
├── fixtures/
│   └── narrative/
│       ├── representative_timeline.json
│       ├── representative_narration.txt
│       └── representative_digest.json
├── unit/
│   ├── test_narrative_ordering.py
│   ├── test_narrative_deltas.py
│   ├── test_narration.py
│   └── test_run_digest.py
├── contract/
│   └── test_narrative_contract.py
├── integration/
│   ├── test_run_timeline_service.py
│   ├── test_narrative_read_only.py
│   └── test_run_narrative_dashboard.py
└── scenario/
    └── test_run_narrative_observability.py
```

**Structure Decision**: Use a new backend-neutral `app/narrative` domain package because
timeline reconstruction, ordering, narration, and digest logic must be reusable outside
Streamlit. Streamlit imports the service through a query-only session boundary. No REST route
is required now; a future API or Phaser synchronization layer can serialize the same DTOs
without duplicating narrative logic. Existing dashboard pages remain untouched except for
landing-page navigation and compatible run-context links.

## Determinism Contract

1. Resolve one immutable run descriptor before loading events. Reject ambiguous run
   boundaries rather than mixing records from overlapping executions.
2. Canonicalize one event per persisted fact: `Message` owns communication, `DecisionLog`
   owns decisions, and linked `SimulationEvent` rows enrich rather than duplicate them.
3. Sort every event by `(tick_number, event_type_priority, created_at, source_type,
   source_id)`. Normalize IDs to lowercase canonical strings and treat missing timestamps as
   the earliest value only in fixtures; production source rows currently provide timestamps.
4. Iterate agents, fields, memories, candidates, and dictionary keys only after explicit
   sorting. Convert floating-point heuristic inputs to fixed integer basis points before
   scoring or comparing.
5. `narrate(event)` and `digest(timeline)` accept complete inputs and use no database access,
   current time, process state, locale, random source, network client, or model provider.
6. Serialize golden outputs with sorted keys, UTF-8, fixed newline behavior, and fixed numeric
   formatting. Reconstructing unchanged records must be byte-identical.

## Implementation Strategy

### Test-first foundation

1. Add contract and golden fixtures before implementation. Encode expected ordering,
   deduplication, narration, digest, comprehensive optional internals, silent ticks, and
   missing-field behavior.
2. Add a test that fails if `app.narrative` imports model-provider/network modules, plus a
   runtime sentinel that raises if any model invocation occurs during timeline, narration,
   or digest reconstruction.
3. Add a read-only integration test that records relevant table counts and row fingerprints,
   exercises the complete service and dashboard load, and proves zero persisted changes.

### Read model and timeline

1. Implement a query-only context using an existing engine connection with SQLite
   `query_only` enabled for the bounded operation, `autoflush=False`, rollback-only cleanup,
   and assertions that `new`, `dirty`, and `deleted` remain empty. Always restore connection
   state before returning it to the pool.
2. Resolve completed-run boundaries from matching run-start/run-complete events carrying
   `run_metadata_id`. For older records missing markers, allow a timestamp/tick-result
   fallback only when the run interval is complete and does not overlap another run for the
   scenario; otherwise return a typed non-replayable result.
3. Bulk-load all required rows for the run range, build sorted lookup maps, canonicalize
   linked records, compute per-agent snapshot deltas against the previous available tick,
   and create explicit empty `TickScene` objects for quiet ticks.
4. Generate state-change events only for fixed meaningful conditions: mood, location,
   inventory, or active-goal changes; a need crossing 0.50 or 0.80 in either direction; or an
   absolute within-tick need delta of at least 0.20. Full trajectories retain every recorded
   snapshot regardless of event emission.

### Pure narration and digest

1. Define a fixed template matrix keyed by canonical event type and intent. Normalize stored
   message content by removing at most one recognized mechanical actor/intent prefix before
   placing it into a fresh attributed sentence; never echo a whole stored templated line.
   Collapse whitespace and sentence separators deterministically, and remove known internal
   metric assignments before selecting qualitative wording from the structured internals.
2. Keep raw numbers exclusively in `EventInternals`. Narration may use fixed qualitative
   labels derived from threshold bands but never render metric assignments or decimal values.
3. Detect digest candidates through fixed heuristics: sustained need worsening or threshold
   crossing, repetitive single-intent behavior, proposal activity that later ceases without
   a persisted linked response, rising assertive/urgent communication frequency, and final
   run state. Claims remain conservative where causal links are absent.
4. Score candidates with integer basis points and rank by `(-score, tick_number,
   beat_type_priority, agent_id, evidence_event_id)`. Select at most five, fill to at least
   three with truthful start/dominant-pattern/end beats, then display selected beats in
   chronological order. A stable-run fallback explicitly describes repetition or low change.

### Streamlit experience

1. Replace the landing link wall with a primary “Watch a run” call to action, recent completed
   run selection, and a collapsed/purpose-labeled secondary-analysis section.
2. Store `run_id`, scene index, playing state, playback speed, selected agent, and selected
   trajectory in namespaced `st.session_state` keys. Use a fragment with a controlled
   `run_every` interval to advance exactly one scene per cycle; pause at the final tick.
3. Render one active scene with attributed `st.chat_message` bubbles and a bounded context
   window of at most 25 scenes. A slider indexes the complete ordered tick list, so a 500-tick
   run remains directly navigable without rendering every scene.
4. Render a Plotly trajectory for one selected agent/need with a marker at the active tick.
   Each event has one `st.expander` containing only recorded comprehensive evidence plus a
   sorted list of unavailable fields.

### Acceptance and regression

1. Run unit and golden tests, contract tests, read-only integration tests, Streamlit AppTest,
   and the representative scenario in that order.
2. Run the existing observatory, timeline, decision, memory, and scenario suites to ensure
   secondary views and simulation behavior remain unchanged.
3. Run the full pytest and Ruff suites and manually verify the ten-second digest and
   end-to-end screenplay comprehension acceptance checks.

## Complexity Tracking

No constitution violations or complexity exceptions are required.
