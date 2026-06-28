# Data Model: Run Narrative Observability

All entities in this document are read-only DTOs or ephemeral UI state. This feature creates
no database tables, columns, or migrations.

## RunDescriptor

Identifies one completed, replayable execution and its resolved persisted range.

### Fields

- `run_id: UUID`
- `scenario_id: UUID`
- `scenario_name: str`
- `run_kind: str`
- `variant_name: str`
- `policy_mode: str`
- `started_at: datetime`
- `ended_at: datetime`
- `start_tick: int`
- `end_tick: int`
- `ticks_requested: int`
- `ticks_completed: int`
- `boundary_source: marker_events | timestamp_fallback`

### Validation rules

- `ended_at` is required.
- `start_tick >= 0`, `end_tick >= start_tick`, and `ticks_completed > 0`.
- Marker events must match both `run_id` and `scenario_id`.
- Timestamp fallback is valid only when the run interval does not overlap another run for the
  same scenario and at least one completed tick is present.
- An invalid or ambiguous descriptor is not returned as replayable.

## RunTimeline

The complete deterministic read model returned by `get_run_timeline`.

### Fields

- `run: RunDescriptor`
- `agents: list[AgentIdentity]`, sorted by normalized name then ID
- `scenes: list[TickScene]`, one for every integer tick in the run range
- `trajectories: list[StateTrajectory]`
- `digest: RunDigest`
- `missing_field_summary: list[str]`, sorted
- `contract_version: str = "1.0"`

### Validation rules

- Scene tick numbers are unique, continuous, and ascending from `start_tick` through
  `end_tick`.
- Events occur exactly once and satisfy the total ordering contract.
- Every event belongs to the run's scenario and tick range.
- Lists and maps serialize in deterministic order.

## AgentIdentity

### Fields

- `agent_id: UUID`
- `name: str`
- `persona_label: str | None`
- `communication_style: str | None`

### Validation rules

- Name falls back to the canonical agent ID only when the persisted agent row is missing.
- Persona values are evidence only and are never used to regenerate simulation behavior.

## TickScene

### Fields

- `tick_number: int`
- `events: list[TimelineEvent]`
- `is_quiet: bool`
- `agent_ids_present: list[UUID]`, sorted

### Validation rules

- `is_quiet` is true only when `events` is empty.
- A quiet scene contains no invented timeline event.
- Events are already sorted by their complete ordering key.

## TimelineEvent

Canonical representation of one persisted behavioral fact or one deterministic state-change
derivation.

### Fields

- `event_id: str`: stable `<source_type>:<source_id>` identifier
- `run_id: UUID`
- `scenario_id: UUID`
- `tick_number: int`
- `event_type: world_context | planning | decision | action | communication | consequence | state_change | system`
- `event_subtype: str`
- `event_type_priority: int`
- `created_at: datetime`
- `source_type: message | decision_log | simulation_event | state_snapshot`
- `source_id: UUID`
- `actor_agent_id: UUID | None`
- `actor_name: str | None`
- `target_agent_id: UUID | None`
- `target_name: str | None`
- `intent: str | None`
- `emotional_tone: str | None`
- `action: str | None`
- `normalized_content: str | None`
- `narration: str`
- `internals: EventInternals`
- `ordering_key: EventOrderingKey`

### Validation rules

- `narration` is exactly one non-empty sentence and contains no raw metric assignment.
- `event_id` is stable for unchanged source data.
- Linked message/decision simulation events enrich the canonical typed event and are not
  emitted separately.
- Fields unsupported by persisted evidence are `None` or empty and listed in internals
  availability metadata.

## EventOrderingKey

### Fields

- `tick_number: int`
- `event_type_priority: int`
- `created_at: datetime`
- `source_type_priority: int`
- `source_id: str`

### Ordering

Ascending lexicographic ordering across all five fields is the sole event sort. Source IDs are
lowercase canonical strings. No insertion/database iteration order participates.

## EventInternals

Comprehensive evidence disclosed inside one interaction. Every field is optional unless the
source record guarantees it.

### Fields

- `needs: map[str, float] | None`
- `risk: float | None`
- `risk_tolerance: float | None`
- `confidence: float | None`
- `decision_source: str | None`
- `parser_status: str | None`
- `fallback_reason: str | None`
- `goal: GoalEvidence | None`
- `intention: IntentionEvidence | None`
- `rationale: str | None`
- `memory_influences: list[MemoryInfluence]`
- `candidate_actions: list[str]`
- `chosen_action: str | None`
- `mood: str | None`
- `emotional_tone: str | None`
- `location: LocationEvidence | None`
- `inventory: map[str, int] | None`
- `state_deltas: map[str, StateDelta]`
- `persona_factors: map[str, scalar]`
- `relationship_factors: map[str, scalar]`
- `world_factors: map[str, scalar]`
- `recorded_fields: list[str]`, sorted
- `unavailable_fields: list[str]`, sorted
- `source_references: list[SourceReference]`, sorted

### Validation rules

- Never infer `risk` from `risk_tolerance`; current data generally reports risk as unavailable.
- Candidate actions are empty/unavailable until persisted instrumentation exists.
- Only persisted values or deterministic snapshot deltas are present.
- JSON-factor maps and inventory keys are sorted before serialization/rendering.
- Missing values do not prevent the containing event from being returned.

## GoalEvidence

- `goal_id: UUID | None`
- `goal_type: str | None`
- `priority: float | None`
- `target: map[str, scalar] | None`
- `status: str | None`
- `status_is_at_event: bool`

If status comes from a mutable `Goal` row rather than a tick snapshot, `status_is_at_event`
is false and the UI labels it as latest/final status.

## IntentionEvidence

- `intention_id: UUID | None`
- `action_type: str | None`
- `rationale: str | None`
- `target_zone_id: UUID | None`
- `target_resource_id: UUID | None`
- `status: str | None`
- `status_is_at_event: bool`

The same historical-status rule as `GoalEvidence` applies.

## MemoryInfluence

- `trace_id: UUID`
- `memory_id: UUID`
- `memory_type: str`
- `content: str`
- `relevance_score: float`
- `salience: float`
- `source_event_id: UUID | None`

Rows are sorted by descending quantized relevance, then memory ID.

## LocationEvidence

- `zone_id: UUID | None`
- `zone_name: str | None`
- `tile_x: int | None`
- `tile_y: int | None`
- `source_zone_id: UUID | None`
- `target_zone_id: UUID | None`
- `source_tile: tuple[int, int] | None`
- `target_tile: tuple[int, int] | None`

## StateDelta

- `field: str`
- `before: scalar | object | None`
- `after: scalar | object | None`
- `numeric_delta: float | None`
- `change_kind: increased | decreased | changed | added | removed`

Numeric values use persisted values; comparisons and digest scores use fixed basis-point
integers derived with one documented rounding rule.

## StateTrajectory

- `agent_id: UUID`
- `metric: hunger | safety_need | social_need | energy | stress`
- `points: list[TrajectoryPoint]`

Each `TrajectoryPoint` contains `tick_number` and `value`. Points are sorted by tick,
timestamp, then snapshot ID. The UI may select one need by default but the DTO keeps all
recorded trajectories.

## RunDigest

### Fields

- `summary: str`
- `beats: list[DigestBeat]`, length 3-5
- `algorithm_version: str = "1.0"`

### Validation rules

- Summary is exactly one sentence.
- Beats contain no raw internal metrics.
- Identical timelines produce byte-identical digest serialization.
- Stable/no-arc runs still produce truthful start, dominant-pattern, and end beats.

## DigestBeat

- `beat_id: str`
- `tick_number: int`
- `beat_type: need_trajectory | repeated_intent | unlinked_proposals | tone_escalation | start_state | dominant_pattern | end_state`
- `agent_id: UUID | None`
- `text: str`
- `score_basis_points: int`
- `evidence_event_ids: list[str]`, sorted

Candidates rank by `(-score_basis_points, tick_number, beat_type_priority, agent_id,
first_evidence_event_id)`. Selected beats display by `(tick_number, beat_type_priority,
beat_id)`.

## PlaybackState

Ephemeral Streamlit session state; never persisted.

### Fields

- `run_id: UUID | None`
- `scene_index: int`
- `is_playing: bool`
- `speed: 0.5 | 1 | 2 | 5`
- `selected_agent_id: UUID | None`
- `selected_metric: str`

### State transitions

```text
no_run → run_loaded(paused, scene 0)
run_loaded → playing → playing(next scene)
playing → paused
paused/playing → scrubbed(paused at selected scene)
playing(last scene) → completed(paused at last scene)
any run → different_run(paused, scene 0)
```

Every transition changes only session-local UI state.
