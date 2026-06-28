# Narrative Service Contract

## Scope

This internal Python contract reconstructs completed runs for read-only consumers. It is
transport-agnostic and may later be wrapped by REST or another observer without changing the
ordering, narration, or digest rules.

## Public operations

```python
def list_replayable_runs() -> list[RunDescriptor]: ...

def get_run_timeline(run_id: UUID) -> RunTimeline: ...

def narrate(event: TimelineEvent) -> str: ...

def digest(timeline: RunTimeline) -> RunDigest: ...
```

`get_run_timeline` invokes the pure narration and digest stages after persisted rows have been
canonicalized. `narrate` and `digest` can also be called independently in unit tests.

## list_replayable_runs

- Returns ended runs with unambiguous non-empty tick ranges.
- Sorts by `ended_at` descending, then canonical run ID ascending.
- Never returns an active, empty, overlapping/ambiguous, or deleted run.
- Performs no writes and no model/network calls.

## get_run_timeline

### Preconditions

- `run_id` parses as a UUID and identifies an existing `RunMetadata` row.
- The run is complete and its boundaries are unambiguous.

### Guarantees

- Returns a `RunTimeline` conforming to [run-narrative.schema.json](./run-narrative.schema.json).
- Includes exactly one `TickScene` for every resolved run tick.
- Canonicalizes typed messages/decisions and linked simulation events without duplicates.
- Uses only rows belonging to the resolved scenario and tick/time boundaries.
- Applies the total ordering tuple exactly once after canonicalization.
- Computes deltas from sorted snapshots and never from current mutable state alone.
- Produces narration and digest through pure deterministic functions.
- Leaves all persisted tables byte-for-byte unchanged.

### Failures

- `RunNotFoundError`: no matching run.
- `RunNotCompleteError`: `ended_at` is absent.
- `RunNotReplayableError`: no ticks or no safe boundary.
- `AmbiguousRunBoundaryError`: fallback interval overlaps another run or maps rows
  ambiguously.
- `NarrativeContractError`: persisted data cannot be normalized without violating the DTO
  contract; error includes source type/id but no mutation is attempted.

## Total ordering

```text
(tick_number, event_type_priority, created_at, source_type_priority, source_id)
```

Event priorities: world context 10, planning 20, decision 30, action 40,
communication 50, consequence 60, state change 70, system/other 80. Source-type priorities
are a fixed enum in `ordering.py`. UUID strings are lowercase canonical form.

No database return order, set order, unsorted dictionary order, current time, locale,
randomness, or hash randomization may affect output.

## narrate

### Input

One contract-valid `TimelineEvent` before its `narration` field is finalized.

### Output guarantees

- Exactly one non-empty plain-language sentence.
- Fixed template selected only by canonical event type and intent.
- Actor and target names are sourced from stable identity lookups.
- Stored communication content has at most one recognized mechanical prefix removed before
  insertion into a fresh attributed sentence.
- Whitespace and sentence separators are normalized by fixed rules; known internal metric
  assignments are removed or represented by qualitative labels derived from internals.
- No raw internal numeric assignment or key-value dump appears.
- Missing optional fields select a documented fallback template.
- Same input produces the same UTF-8 output bytes.
- No persistence, model, network, random, clock, or environment access.

## digest

### Input

A fully ordered `RunTimeline` with scenes, trajectories, and event internals. The digest field
may be absent during this stage to avoid recursion.

### Output guarantees

- One summary sentence followed by 3-5 beats.
- Beat candidates use only fixed heuristics and persisted/derived evidence.
- Candidate scores are integer basis points.
- Candidate rank key is `(-score, tick, beat_type_priority, agent_id,
  first_evidence_event_id)`.
- Selected beats are displayed chronologically.
- Stable/no-arc runs receive truthful start, dominant-pattern, and end beats.
- Same input produces byte-identical summary, beats, ordering, and JSON serialization.
- No model or network calls and no randomness.

## Internals disclosure

Each timeline event includes an `internals` payload conforming to
[timeline-event.schema.json](./timeline-event.schema.json). The payload includes only recorded
or deterministically derived fields. Comprehensive fields that are not stored—currently
candidate actions and true per-event risk—are listed under `unavailable_fields` and are never
fabricated from risk tolerance or allowed-action constants.

## Read-only guarantee

All repository calls execute inside a query-only context. The context MUST:

1. enable SQLite query-only mode for the borrowed connection;
2. disable autoflush;
3. expose select operations only;
4. assert no new, dirty, or deleted ORM objects before exit;
5. roll back rather than commit;
6. restore connection query mode in `finally` before pool return.

Contract tests attempt a write and expect rejection, then compare table counts and stable row
fingerprints before and after full reconstruction and Streamlit rendering.

## Compatibility

- No SQLModel table or existing payload changes.
- No new public HTTP or WebSocket route.
- Existing dashboard pages remain available.
- Future wrappers must return these DTO semantics unchanged and must not reimplement ordering,
  narration, or digest logic.
