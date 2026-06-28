# Research: Run Narrative Observability

## Decision 1: Keep narrative logic transport-agnostic

**Decision**: Place typed read models, run-boundary resolution, timeline construction,
narration, and digest generation in a new `app.narrative` package. The Streamlit page calls
this service directly through a read-only persistence context. No public endpoint is added in
this iteration.

**Rationale**: The feature is a local completed-run observability surface. Keeping the service
independent of Streamlit allows a future REST endpoint or Phaser synchronization layer to
reuse identical ordering and wording without introducing infrastructure now.

**Alternatives considered**:

- Put all logic in the Streamlit page: rejected because UI reruns would mix querying,
  canonicalization, playback, and wording and make future reuse difficult.
- Add a REST endpoint immediately: rejected because it is unnecessary for the initial local
  dashboard and expands public surface before the read model stabilizes.
- Build logic in the renderer: rejected because it violates backend authority and would make
  replay results client-dependent.

## Decision 2: Enforce a database-level read-only path

**Decision**: Use a bounded query-only session context over the existing engine connection.
Enable SQLite `PRAGMA query_only=ON`, disable autoflush, expose only select methods through
`NarrativeReadRepository`, assert that session `new`, `dirty`, and `deleted` collections are
empty, roll back on exit, and restore connection state before pool return.

**Rationale**: A repository convention alone does not prove read-only behavior. SQLite's
query-only mode rejects accidental writes, while session assertions and before/after row
fingerprints make the guarantee testable without a new database or account.

**Alternatives considered**:

- Trust code review and avoid `commit()`: rejected because accidental flushes remain possible.
- Open a second database file: rejected because it introduces synchronization and stale-copy
  risks.
- Add a new database user with read-only grants: SQLite has no user/role model and this would
  violate the no-new-infrastructure constraint.

## Decision 3: Resolve run boundaries conservatively

**Decision**: A replayable run is an ended `RunMetadata` row whose tick range can be resolved
from matching `simulation_run_started` and `simulation_run_completed` events containing its
`run_metadata_id`. If those markers are absent in older data, derive ticks from `TickResult`
rows between `started_at` and `ended_at` only when no run for the same scenario overlaps the
interval. Reject missing, open, empty, or ambiguous ranges as non-replayable.

**Rationale**: Domain rows carry `scenario_id` and tick but generally not `run_id`.
Start/completion marker payloads are the strongest current link. A guarded historical
fallback supports older completed records without silently mixing events from another run.

**Alternatives considered**:

- Use `ticks_requested` alone: rejected because it does not record the start tick and may not
  equal completed ticks after failure.
- Treat all scenario ticks as one run: rejected because scenarios may be run repeatedly.
- Add `run_id` to every table now: desirable future instrumentation, but explicitly outside
  this presentation-only feature.

## Decision 4: Canonicalize duplicate persisted representations

**Decision**: Use `Message` as the canonical communication record and `DecisionLog` as the
canonical decision record. Matching `SimulationEvent` rows identified by `message_id`,
`decision_id`, or `decision_log_id` enrich those events but do not create duplicate timeline
items. Other `SimulationEvent` types remain standalone facts.

**Rationale**: The tick loop writes both typed rows and simulation events for messages and
decisions. Emitting both would recreate duplicated narration and distort digest frequencies.

**Alternatives considered**:

- Use only `SimulationEvent`: rejected because confidence, source, fallback, memory links,
  and complete communication fields live in typed records.
- Emit every row: rejected because one behavior would appear multiple times.
- Deduplicate by text: rejected because text is not a stable identity and may legitimately
  repeat.

## Decision 5: Define one total event order

**Decision**: Sort canonical events by this exact tuple:

```text
(tick_number, event_type_priority, created_at, source_type, source_id)
```

Fixed priorities are:

| Priority | Canonical category | Included records |
|----------|--------------------|------------------|
| 10 | world context | `world_event` |
| 20 | planning | `plan_change`, `interruption` |
| 30 | decision | canonical `DecisionLog` |
| 40 | action | `move`, `acquire`, `consume`, `resource_shortage`, `need_threshold` |
| 50 | communication | canonical `Message` |
| 60 | consequence | `relationship_update`, `memory_write` |
| 70 | state change | deterministic event derived from snapshots |
| 80 | system/other | run markers and unclassified persisted simulation events |

Within a category, source types use a fixed enum order and IDs use lowercase canonical UUID
strings. Every dictionary-derived collection is explicitly key-sorted.

**Rationale**: Current write timestamps reflect commit order, not always causal screenplay
order—for example, a message may be committed before the corresponding decision event.
Category priority makes causal context stable, while timestamp and identity provide a total
tiebreak without relying on database return order.

**Alternatives considered**:

- Timestamp only: rejected because equal timestamps and write-order artifacts are possible.
- Database row order: rejected because SQL does not guarantee order without an explicit key.
- UUID only: deterministic but behaviorally meaningless.

## Decision 6: Compute state deltas from snapshots

**Decision**: For each agent, sort `AgentStateSnapshot` rows by `(tick_number, created_at,
id)` and compare each in-range snapshot with the latest prior snapshot, including one snapshot
before the run start when available. Store changes for needs, mood, active goals, location,
inventory, energy, stress, and beliefs in internals. Emit a state-change timeline event only
for categorical changes, 0.50/0.80 need threshold crossings, or absolute need changes of at
least 0.20. Full trajectories include every in-range snapshot.

**Rationale**: Deltas are not persisted directly, but snapshots provide deterministic inputs.
Separating complete evidence from notable scene events avoids flooding the screenplay with
routine progression.

**Alternatives considered**:

- Narrate every numeric change: rejected because needs change every tick and would dominate
  the scenario.
- Use current agent state as the baseline: rejected because it leaks later state into earlier
  events.
- Add state-delta instrumentation: rejected as out of scope.

## Decision 7: Generate narration with pure templates

**Decision**: Implement `narrate(event) -> str` as a pure template lookup keyed by canonical
event type and intent. Normalize stored message content by stripping at most one recognized
`<actor> <intent>:` mechanical prefix, collapsing whitespace and sentence separators, and
removing known internal metric assignments before placing the remaining content into a
freshly attributed sentence. Use qualitative labels derived from structured fields only;
raw values stay in internals.

**Rationale**: The existing message builder can persist content such as “Ben warns: ...”.
Echoing it inside another prefix causes duplicated phrasing. Fresh construction preserves the
meaning while ensuring one sentence and deterministic wording.

**Alternatives considered**:

- Ask a language model to rewrite events: rejected because wording would not be fully
  reproducible and would add a network/model dependency.
- Display stored content verbatim: rejected because it preserves mechanical duplication and
  raw formatting.
- Randomly vary templates: rejected because reproducibility is a hard requirement.

## Decision 8: Generate digest beats with fixed heuristics

**Decision**: Build deterministic beat candidates for sustained need worsening/threshold
crossing, single-intent repetition, proposals that cease without a persisted linked response,
rising assertive or urgent communication, and final run state. Quantize scores to integer
basis points. Rank with `(-score, tick, beat_type_priority, agent_id, evidence_event_id)`,
select up to five, fill to three with truthful start/dominant/end facts, and finally present
beats chronologically. Summary and beat wording come from fixed templates.

**Rationale**: These heuristics cover the requested behavioral arcs using fields already
available while making facts, selection, order, and wording reproducible. Conservative
wording avoids claiming causality when the database contains only correlation.

**Alternatives considered**:

- Model-generated summaries: rejected because they violate deterministic reconstruction.
- First-five or highest-frequency events: rejected because frequency alone misses turning
  points and overrepresents routine behavior.
- Return no digest for stable runs: rejected because a truthful low-change result is still
  useful.

## Decision 9: Use bounded Streamlit playback

**Decision**: Use namespaced session state plus `st.fragment(run_every=...)` to advance one
scene per cycle at 0.5x, 1x, 2x, or 5x. A slider maps directly to the complete sorted tick
list. Render the active scene and a context window capped at 25 scenes, while Plotly displays
the full selected trajectory with an active-tick marker.

**Rationale**: Streamlit fragments are available in the existing environment and avoid a
blocking loop. Windowed rendering keeps hundreds of ticks navigable while preserving direct
scrubbing and full trajectory context.

**Alternatives considered**:

- Render every scene: rejected because hundreds of expanders and chat elements become slow
  and unusable.
- Use a blocking sleep/rerun loop: rejected because it blocks interaction and complicates
  testing.
- Add a frontend framework: rejected because the current feature belongs in the existing
  observatory and needs no new infrastructure.

## Persisted Field Availability Inventory

| Requested evidence | Current source | Availability and rule |
|--------------------|----------------|-----------------------|
| Run identity/status | `RunMetadata` | Available; `ended_at` identifies completed runs. |
| Run start/end tick | Run marker `SimulationEvent.payload` | Available for current runner output; guarded timestamp/TickResult fallback for older runs. No direct columns exist. |
| Tick coverage | `TickResult`, run markers | Available; explicit empty scenes fill ticks in the resolved run range. |
| Agent identity/persona | `Agent`, `PersonaProfile` | Available; identity/name are historical enough, persona is scenario-linked but not snapshotted per tick. |
| Communication | `Message` | Tick, sender, receiver, intent, emotional tone, content, and time are available. |
| Chosen action | `DecisionLog.selected_action` | Available per agent/tick. |
| Decision confidence/source/fallback | `DecisionLog` | Available, including parser status and fallback reason. |
| Decision rationale | `DecisionLog.rationale` | Available. |
| Candidate actions | None | Not persisted. `prompt_summary` stores counts/truncation metadata, not candidates. Omit and report “not recorded.” |
| Needs | `AgentStateSnapshot` | Hunger, safety need, and social need available per snapshot; energy/stress also available. |
| Per-event risk | None | No computed risk field is persisted. Persona `risk_tolerance` is available as a factor but must not be mislabeled as event risk. |
| Goal | Snapshot `active_goals`, event `goal_id`, `Goal` | Goal name/ID often available; mutable goal status is final/current, not a guaranteed at-event snapshot. Prefer event payload and snapshot values. |
| Intention | Event `intention_id`, `Intention` | ID/action/rationale usually available for decision/action events; mutable status may reflect a later transition and must be labeled final status if shown. |
| Memory influences | `MemoryRetrievalTrace` + `Memory` | Available by `decision_log_id`, including relevance, salience, type, and content. |
| Mood/emotional tone | Snapshot mood; Message/event tone | Available when a snapshot or communication/decision event records it. |
| Location | Snapshot zone/tile; move payload | Available at snapshot granularity and in move source/target payloads. Zone names require deterministic lookup. |
| Inventory | `AgentStateSnapshot.inventory` | Available per snapshot. |
| State deltas | Snapshot comparison; relationship payload before/after | Not stored as a general field; deterministically computed for snapshots and directly read where before/after values exist. |
| Relationship/world/persona factors | `DecisionLog` JSON factors | Available as structured evidence, but keys vary and must be sorted. |
| Event-to-run link | Scenario/tick plus run markers | Indirect. Domain rows lack `run_id`; resolved run range must be established before querying. |

### Deferred instrumentation gaps

Candidate action sets, a true per-event risk score, immutable historical goal/intention
snapshots, explicit `start_tick`/`end_tick` on `RunMetadata`, and direct `run_id` foreign keys
on observability rows are not currently persisted. This feature will not add them. The UI
omits those fields or labels them “not recorded”; future simulation instrumentation may close
the gaps under a separate feature.

## Decision 10: Prove determinism and read-only behavior with ordinary pytest

**Decision**: Store UTF-8 JSON/text golden files and compare serialized bytes without adding a
snapshot plugin. Test repeated reconstruction, reversed source query order, shuffled input
DTOs, missing fields, duplicate links, equal timestamps, 500 ticks, and model-call sentinels.
Use Streamlit's existing AppTest support for front-door and playback-state checks.

**Rationale**: Plain golden files are reviewable, dependency-free, and precise enough to
enforce identical wording. Input-order perturbation tests prove that determinism does not
accidentally depend on SQL or dictionary iteration.

**Alternatives considered**:

- Add a snapshot-test dependency: rejected because existing pytest assertions are sufficient.
- Assert semantic equality only: rejected because wording must be byte-identical.
- Test only the UI: rejected because pure functions and ordering require focused diagnostics.

## Clarification Status

All technical context and feature clarifications are resolved. No open clarification items
remain.
