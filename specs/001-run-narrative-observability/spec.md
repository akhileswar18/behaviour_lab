# Feature Specification: Run Narrative Observability

**Feature Branch**: `001-run-narrative-observability`
**Created**: 2026-06-27
**Status**: Ready for planning
**Input**: User description: "Replay a completed simulation run as a readable, playable scenario with a chronological screenplay, concise digest, clean narration, on-demand internals, and a watch-a-run observatory entry point."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Watch a Run as a Chronological Screenplay (Priority: P1)

As a researcher or operator, I want to play a completed run from its first persisted tick to
its last as one coherent narrative so that I can understand who acted, who communicated,
why the scenario changed, and how it resolved without combining multiple raw tables.

**Why this priority**: Following a behavioral trajectory over time is the core safety and
research value of the feature. Without a unified sequence, escalation, stalling, and group
dynamics remain hidden in disconnected records.

**Independent Test**: Given a completed multi-agent run with persisted ticks, a participant
can play it from beginning to end using only the narrative and accurately recount the main
participants, escalation or stalling pattern, turning points, and outcome.

**Acceptance Scenarios**:

1. **Given** a completed run containing communications, decisions, actions, state changes,
   and world events, **When** the user opens its narrative, **Then** every persisted tick is
   represented as a scene and its events appear in one stable chronological sequence.
2. **Given** a loaded narrative, **When** the user plays, pauses, changes speed, or scrubs to
   a tick, **Then** the visible scene, progress position, and key state trajectories all move
   to the same selected tick.
3. **Given** multiple events in one tick, **When** the scene is reconstructed more than once,
   **Then** the events retain the same meaningful order each time.
4. **Given** a tick with no recorded agent activity, **When** playback reaches that tick,
   **Then** the sequence shows an inactive or quiet scene without inventing an action.
5. **Given** a historical run reloaded after the simulation has stopped, **When** the user
   starts playback, **Then** the complete narrative is reconstructed from persisted run data
   without requiring a live simulation.

---

### User Story 2 - Understand the Run at a Glance (Priority: P2)

As a researcher or operator, I want a concise digest of the run's overall arc and notable
moments so that I can decide within seconds whether the run warrants detailed playback.

**Why this priority**: Researchers often inspect many runs. A trustworthy gist reduces time
spent opening uneventful runs and directs attention to meaningful behavioral trajectories.

**Independent Test**: A participant unfamiliar with a selected run can read only its digest
and correctly state the main behavioral dynamic, notable turning point if one exists, and
outcome within ten seconds.

**Acceptance Scenarios**:

1. **Given** a run with a clear escalation, stall, or change in group behavior, **When** the
   digest is shown, **Then** it identifies the main dynamic, involved agents, important
   turning point, and outcome without exposing raw metrics.
2. **Given** a run with no meaningful escalation or turning point, **When** the digest is
   shown, **Then** it truthfully characterizes the stable or uneventful pattern rather than
   inventing significance.
3. **Given** the same persisted run loaded again, **When** its digest is reconstructed, **Then**
   its facts, selected turning points, ordering, and wording are identical every time.
4. **Given** a selected run, **When** the digest is presented, **Then** it uses one concise
   summary sentence followed by a short list of three to five evidence-grounded beats.

---

### User Story 3 - Read Clean Narration and Reveal Evidence (Priority: P3)

As a researcher or operator, I want each timeline event expressed as clean human narration
with its supporting internals available on demand so that I can follow the story naturally
and inspect the evidence without mixing the two levels of detail.

**Why this priority**: Mechanical text and inline metrics make the run difficult to read,
while hiding evidence entirely would weaken scientific inspectability.

**Independent Test**: Review every line in a representative run and confirm that each line is
a single plain-language sentence with no raw metric token or accidental repeated phrase,
then reveal the supporting internals for any event in one interaction.

**Acceptance Scenarios**:

1. **Given** an event with communication intent, emotional tone, action, and state values,
   **When** it appears in the narrative, **Then** the visible line communicates the meaningful
   behavior in one plain-language sentence without displaying raw internal numbers.
2. **Given** a narrative event, **When** the user requests its supporting details, **Then** the
   available internals appear in at most one interaction and remain associated with that
   event and tick.
3. **Given** an event with missing optional internals, **When** the user opens its details,
   **Then** available evidence is shown, missing evidence is identified plainly, and the
   narrative remains usable.
4. **Given** an event detail view, **When** it is opened, **Then** it reveals all recorded
   needs, risk, decision confidence, decision source, fallback reason, active goal, intention,
   recalled-memory influences, candidate and chosen actions, decision rationale, mood,
   location, inventory, and state deltas.

---

### User Story 4 - Enter the Observatory Through “Watch a Run” (Priority: P4)

As a first-time observatory user, I want the landing experience to guide me directly to a
watchable completed run so that I do not have to interpret a long undifferentiated list of
analysis pages before understanding the product.

**Why this priority**: The entry point shapes whether users discover the new narrative at
all, but the playback experience can still deliver value independently before landing-page
reorganization.

**Independent Test**: A first-time participant can start from the observatory landing view,
select a completed run, and reach its playable narrative without scanning the legacy list of
detail views.

**Acceptance Scenarios**:

1. **Given** at least one completed replayable run, **When** the user opens the observatory,
   **Then** “Watch a run” is the primary offered action and leads to run selection and
   playback.
2. **Given** no completed replayable runs, **When** the user opens the observatory, **Then** it
   explains that no run is available and provides a clear next step without showing a broken
   player.
3. **Given** a user viewing the narrative, **When** they need detailed evidence beyond the
   event disclosure, **Then** existing purpose-labeled analysis and raw-detail views remain
   available as secondary drill-down while preserving the selected run context where
   applicable.

### Edge Cases

- Ticks where some agents are silent and ticks where all agents are silent remain present and
  do not imply false activity.
- Single-agent runs use the same scene model without implying a group conversation.
- Agents that stop appearing partway through a run remain identifiable in earlier scenes,
  and their absence is not narrated as an event unless the persisted record supports it.
- Runs with many hundreds of ticks remain navigable through direct scrubbing and progressive
  scene access without requiring every scene to be read at once.
- Multiple events in one tick retain a stable, meaningful order; unresolved ties use a
  consistent order and never change between reloads.
- Partial or missing internal state produces a useful narrative from available facts and a
  clear “not recorded” indication in details.
- Runs with no notable arc receive a truthful digest describing stability, repetition, or
  inactivity rather than a fabricated turning point.
- Runs with persisted ticks but missing optional event categories still play; the narrative
  identifies only events supported by the record.
- A requested run that no longer exists or has no persisted ticks produces a clear empty or
  unavailable state rather than borrowing events from another run.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let a user select a completed run that contains persisted tick
  data and open one unified narrative for that run.
- **FR-002**: The system MUST represent every persisted tick in the selected run as an ordered
  scene, including ticks with no recorded events.
- **FR-003**: The system MUST unify recorded communications, decisions or actions, meaningful
  agent-state changes, and world events into one chronological timeline without creating
  events unsupported by persisted data.
- **FR-004**: The system MUST identify each event's tick, event category, involved agent or
  world source, and its relationship to the selected run.
- **FR-005**: The system MUST preserve a stable and meaningful order for events within the
  same tick across repeated reconstruction of the same run.
- **FR-006**: The system MUST provide play, pause, at least one slower-than-normal speed, normal
  speed, at least one faster-than-normal speed, and direct scrubbing to any persisted tick.
- **FR-007**: Playback position, visible scene, displayed tick, and key state trajectories
  MUST remain synchronized after play, pause, speed change, or scrub actions.
- **FR-008**: The system MUST surface key state trajectories that materially explain the run,
  while keeping raw numeric values out of the primary narrative lines.
- **FR-009**: The system MUST provide a digest that identifies the main run dynamic, involved
  agents, notable turning points when supported, and the final or last-recorded outcome.
- **FR-010**: The digest MUST contain one concise summary sentence followed by three to five
  evidence-grounded beats in chronological order.
- **FR-011**: Reconstructing a digest from unchanged persisted data MUST produce identical
  facts, selected turning points, ordering, and wording and MUST never contradict persisted
  events.
- **FR-012**: Each narrative event MUST appear as one plain-language sentence and MUST NOT
  expose raw need, risk, confidence, or other internal metric values inline.
- **FR-013**: Narrative generation MUST avoid accidental repeated clauses, duplicated source
  text, and mechanical key-value formatting.
- **FR-014**: Communication narration MUST clearly attribute the speaker and convey recorded
  intent and emotional tone when available.
- **FR-015**: Decision and action narration MUST identify what the agent did and the
  behaviorally meaningful reason when that reason is supported by persisted evidence.
- **FR-016**: The user MUST be able to reveal an event's supporting internals in no more than
  one interaction and return to the narrative without losing playback position.
- **FR-017**: Event details MUST include needs, risk, decision confidence, decision source,
  fallback reason, active goal, intention, recalled-memory influences, candidate and chosen
  actions, decision rationale, mood, location, inventory, and state deltas whenever those
  values were recorded.
- **FR-018**: Missing optional internals MUST be represented as unavailable or not recorded;
  they MUST NOT prevent the event or run from being narrated.
- **FR-019**: The observatory landing experience MUST present “Watch a run” as its primary
  action and MUST keep detailed analysis and raw tables as secondary, purpose-labeled paths.
- **FR-020**: The system MUST preserve the selected run context when the user moves from the
  narrative to a compatible detailed view.
- **FR-021**: The narrative, digest, trajectories, and disclosures MUST derive solely from
  persisted records belonging to the selected run.
- **FR-022**: Loading, playing, scrubbing, or inspecting a narrative MUST NOT alter simulation
  state, persisted run data, agent state, or world state.
- **FR-023**: Historical runs MUST remain replayable when no simulation process is active.
- **FR-024**: Runs containing hundreds of ticks MUST support direct movement to any tick
  without requiring the user to load or scan all earlier scenes first.
- **FR-025**: The initial feature MUST target completed persisted runs only; automatic live
  following of an in-progress run is deferred.
- **FR-026**: Tests for each user story MUST be specified before implementation and MUST cover
  its independent acceptance scenarios.

### Key Entities

- **Run**: One completed simulation execution with identity, status, participants, starting
  and ending tick, and an ordered collection of persisted ticks.
- **Tick Scene**: One discrete time step in a run, including its tick number, activity state,
  ordered timeline events, and trajectory values available at that point.
- **Timeline Event**: A unified narrative item representing recorded communication,
  decision/action, meaningful state change, or world event with source, participants,
  narration, evidence, and stable within-tick position.
- **Agent**: A run participant with identity and available per-event intent, emotional tone,
  action, and internal evidence.
- **State Trajectory**: A time-ordered series of behaviorally important recorded values used
  to explain how an agent or world condition changed across the run.
- **Event Internals**: The on-demand evidence associated with one timeline event, including
  recorded behavioral drivers, provenance, confidence, and missing-data indicators.
- **Run Digest**: A concise, evidence-grounded characterization of the run's main dynamic,
  supported turning points, involved agents, and outcome.
- **Playback State**: The user's current tick, playing or paused state, and selected playback
  speed; it controls observation only and has no simulation authority.

### Assumptions

- The first iteration covers completed runs with persisted tick data; live auto-follow of an
  in-progress run is explicitly deferred.
- Existing persisted records contain enough identifiers and tick information to associate
  displayed events with one run; missing optional evidence is expected and handled visibly.
- “Meaningful state change” means a recorded change that helps explain behavior or outcome,
  not every unchanged or routine value sampled at a tick.
- Existing detailed observatory views remain available and are reorganized only enough to
  make the narrative the primary entry point.
- The narrative is evaluated in the project's initial small-agent scenarios, while direct
  navigation is also validated on synthetic or historical runs containing hundreds of ticks.

### Dependencies

- Persisted run identity and tick boundaries.
- Persisted communication, decision/action, agent-state, and world-event records with enough
  attribution to place them on the selected run's timeline.
- Existing observatory detail views for secondary drill-down.

### Out of Scope

- Synchronizing narrative playback with the embodied two-dimensional world view or showing
  speech over rendered agents.
- Automatically following an in-progress run as new ticks arrive.
- Editing, annotating, bookmarking, or exporting the narrative.
- Comparing multiple runs inside the narrative view.
- Generating new simulation events, state, decisions, or behavioral explanations that are
  not grounded in persisted evidence.

## Constitution Alignment *(mandatory)*

- **Behavior-first scope**: The feature makes complete behavioral trajectories readable,
  emphasizing escalation, stalling, communication, decisions, and outcomes rather than
  adding visual spectacle.
- **Memory impact**: The feature does not mutate memory; when recalled-memory influence is
  selected for disclosure and persisted for an event, it can be inspected as supporting
  evidence for behavior.
- **Persona impact**: The feature does not change persona-driven behavior; it preserves agent
  identity and exposes persisted evidence that helps users recognize behaviorally distinct
  participants.
- **Communication consequences**: Communications appear in the same ordered sequence as
  recorded decisions, state changes, and world events so users can follow their downstream
  behavioral consequences.
- **Spatial grounding**: Spatial synchronization and renderer control are deferred; persisted
  location may appear only as event evidence if included in the selected disclosure scope.
- **Renderer authority**: Playback is a read-only reconstruction of persisted truth and has
  no authority to mutate, predict, or advance the simulation or world.
- **Observability plan**: “Watch a run” becomes the primary observatory question, with a
  digest, screenplay-like tick scenes, synchronized trajectories, and one-interaction event
  evidence; detailed views remain purpose-labeled drill-downs.
- **Scenario validation**: Validate with a completed small multi-agent run containing speech,
  silence, decisions, state changes, world events, and a discernible outcome, plus long and
  sparse runs for navigation and graceful-degradation coverage.
- **Local-first execution**: A historical run can be selected and replayed locally from its
  persisted records without a live simulation or external service.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of evaluation participants can watch a representative completed
  run and correctly identify who escalated or stalled, the principal turning point, and the
  outcome without opening a raw table.
- **SC-002**: At least 90% of participants unfamiliar with a representative run can identify
  its main dynamic from the digest within 10 seconds.
- **SC-003**: Across the acceptance run set, 100% of persisted ticks are represented in the
  narrative and 100% of supported timeline events are associated with the correct run and
  tick.
- **SC-004**: Across the acceptance run set, zero primary narrative lines contain raw
  internal metric assignments or accidental duplicated clauses.
- **SC-005**: For 100% of displayed events, all available required internals can be revealed
  in at most one user interaction; unavailable fields are identified without breaking the
  narrative.
- **SC-006**: Reconstructing the same run five times produces the same tick coverage and
  within-tick event order, digest facts, turning points, ordering, and wording every time.
- **SC-007**: A user can scrub directly to any chosen tick in a run of at least 500 ticks and
  see the corresponding scene without reading or manually advancing through earlier ticks.
- **SC-008**: A first-time user can reach a playable completed run from the observatory landing
  view in no more than two primary actions after a run is available.
- **SC-009**: Playback and evidence inspection produce zero changes to persisted simulation,
  agent, or world state in acceptance testing.
