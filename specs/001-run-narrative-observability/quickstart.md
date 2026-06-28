# Quickstart: Run Narrative Observability

## Prerequisites

- Python 3.11+
- Project virtual environment activated
- Development dependencies installed with `pip install -e ".[dev]"`
- Commands run from `C:\Users\akhil\behaviour_lab`

## 1. Run tests first

The feature is implemented test-first. Begin with the narrative unit, contract, and golden
tests:

### Foundation checkpoint (implemented)

The Foundation suite passed with 13 tests covering DTO contracts, total ordering,
deduplication, state deltas, marker and fallback boundaries, silent ticks, single-agent and
dropout runs, and query-only persistence enforcement. Candidate actions and true per-event
risk remain intentionally unavailable and are reported rather than inferred.

```powershell
pytest tests/unit/test_narrative_ordering.py `
  tests/unit/test_narrative_deltas.py `
  tests/unit/test_narration.py `
  tests/unit/test_run_digest.py `
  tests/contract/test_narrative_contract.py -q
```

Expected checks include:

- complete total ordering under reversed and shuffled inputs;
- typed message/decision deduplication;
- byte-identical narration and digest golden files;
- no raw metrics or duplicated actor/intent prefixes in narration;
- deterministic state deltas and stable/no-arc digest fallback;
- no model-provider, network, randomness, clock, or locale dependency.

## 2. Run read-only and UI integration tests

```powershell
pytest tests/integration/test_run_timeline_service.py `
  tests/integration/test_narrative_read_only.py `
  tests/integration/test_run_narrative_dashboard.py `
  tests/scenario/test_run_narrative_observability.py -q
```

Expected checks include:

- completed-run boundary resolution and ambiguous-run rejection;
- zero table-count or row-fingerprint changes after reconstruction and rendering;
- one scene per persisted run tick, including quiet ticks;
- comprehensive recorded evidence plus sorted unavailable-field labels;
- primary “Watch a run” landing path and functioning playback/session controls;
- direct navigation in a synthetic 500-tick fixture with at most 25 rendered scenes.

## 3. Verify deterministic output directly

```powershell
pytest tests/unit/test_narration.py tests/unit/test_run_digest.py -k "golden or repeat" -q
```

The same representative timeline is reconstructed at least twice and its serialized timeline,
narration text, digest facts, beat selection, ordering, and wording must compare byte-for-byte.

## 4. Create a representative completed run

Initialize and seed the local database:

```powershell
python -m app.persistence.init_db
python -m app.persistence.seed --scenario sample_goal_resource_lab
```

Start the API in one terminal:

```powershell
uvicorn app.api.main:app --reload --port 8000
```

Find the scenario and run ten ticks:

```powershell
curl.exe http://127.0.0.1:8000/scenarios

$scenarioId = "<scenario-id>"
curl.exe -X POST "http://127.0.0.1:8000/scenarios/$scenarioId/run" `
  -H "Content-Type: application/json" `
  -d '{"ticks":10}'
```

The API is needed to create the run, but narrative reconstruction itself uses only persisted
completed-run data.

## 5. Watch the run

Start the observatory in another terminal:

```powershell
streamlit run app/dashboard/main.py --server.port 8501
```

From the landing view:

1. Choose the primary **Watch a run** action.
2. Select the completed run.
3. Confirm the digest has one summary sentence and 3-5 chronological beats.
4. Play, pause, select 0.5x/1x/2x/5x, and scrub to arbitrary ticks.
5. Select an agent and need trajectory; verify the active-tick marker follows playback.
6. Open one event expander and inspect recorded needs, confidence/source/fallback, goal,
   intention, rationale, memories, chosen action, mood/tone, location, inventory, and deltas.
7. Confirm unavailable values such as candidate actions or per-event risk are labeled “not
   recorded” rather than inferred.

### Foundation + US1 MVP checkpoint (implemented)

The current MVP is available directly at the Streamlit page
`app/dashboard/pages/run_narrative.py`. Select a completed run, then verify play/pause,
0.5x/1x/2x/5x speed selection, direct tick scrubbing, the active-tick trajectory marker,
attributed screenplay bubbles, silent-scene handling, and the bounded 25-scene transcript.

The combined Foundation + US1 suite passes 20 tests, and scoped Ruff validation passes.
Structured narration and deterministic digest generation are now implemented; comprehensive
internals disclosure remains deferred to the US3B phase.

### US3A structured narration checkpoint (implemented)

Narration is now rebuilt exclusively from structured event fields. Persisted message/event
content is retained as evidence but is never echoed in the screenplay sentence. The golden,
timeline, playback, read-only, and trajectory regression selection passes 19 tests. It also
proves that state changes name the changed field, run markers use plain language, narration
contains no numeric metric token, and the selected trajectory controls both plotted values
and its Y-axis label.

### US2 deterministic digest checkpoint (implemented)

Every reconstructed timeline now includes a pure, rule-based digest with one summary sentence
and three to five beats. Fixed detectors cover meaningful need trajectories, single-intent
communication, proposals without recorded follow-through, later assertive escalation, and the
recorded end state. The golden test proves byte-identical facts, selection, ordering, JSON,
and wording across independent reconstructions and deliberately reordered inputs. A stable-run
fixture produces a truthful no-notable-turning-point summary rather than inventing escalation.

### US3B comprehensive internals checkpoint (implemented)

Each recorded event now offers an **Inspect event internals** expander. It conditionally shows
only available evidence: needs, decision confidence/source/fallback, linked goal and intention,
rationale, memory influences, chosen action, mood/tone, location, inventory, state deltas, and
recorded factor maps. Candidate actions and true per-event risk remain absent because they are
not persisted. Missing goal, intention, memory, or snapshot evidence is omitted without error
or inference. The complete narrative regression selection passes 34 tests, including the
query-only fingerprint check, and scoped Ruff validation passes.

### US4 narrative front-door checkpoint (implemented)

Launch `streamlit run app/dashboard/main.py --server.port 8501`. The default observatory page
asks “What happened in this run?”, selects a completed run, and offers one primary **Watch
selected run** action. The sidebar now groups secondary pages under Understand agents,
Communication and social, World and time, and Experiments instead of presenting an
undifferentiated link wall. The selected run and scenario are preserved in shared session
context; timeline, communication, relationship, and social drill-down filters prefill that
scenario. Direct launches of `run_narrative.py` remain supported with a navigation fallback.

US4 plus the broader narrative/dashboard regression selection passes 40 tests, and scoped
Ruff validation passes.

### Digest review corrections and Phase 8 gate

The need-change summary now lowercases its complete spliced end clause, including runs whose
end beat says “The run reached its recorded end…”. Candidate ranking explicitly normalizes a
missing agent ID to an empty string, so a score/tick/type tie between a run-level and
agent-level candidate cannot compare `None` with a UUID. The reviewed representative digest
golden now reads:

> The run centered on rising safety needs across the group before the run ended after Ari
> headed toward shelter.

The final feature-scoped gate passes 43 tests, including repeated and reordered byte-identical
digest reconstruction, the lowercase splice regression, the forced None/UUID tie, architecture
boundaries, all-table read-only fingerprints, navigation, and playback. Scoped Ruff validation
also passes.

The repository-wide T055 gate passes with 128 tests passed and one strict tracked xfail:
`PREEXISTING-EMBODIED-001` for cross-zone resource pathfinding costs. The comparison-rerun
repeatability failure was fixed by ordering cloned and tick-processed agents by stable names;
three consecutive isolated repeatability runs and related comparison suites pass. Repository-
wide `ruff check .` passes after excluding nested worktrees and clearing the two local lint
findings. No narrative, persistence schema, route, or renderer behavior was changed by the
digest corrections.

## 6. Manual acceptance checks

- Use only the screenplay to state who escalated or stalled, the main turning point, and the
  outcome.
- Read only the digest and identify the main dynamic within ten seconds.
- Confirm no narrative sentence displays raw values such as `safety_need=0.18`.
- Confirm a stored line such as `Ben warns: ...` appears with one actor/intent attribution,
  not a duplicated prefix.
- Reload the same run five times and compare wording and beat order; they must not change.
- Stop the API and reload the already persisted run; historical narrative reconstruction
  remains available through the local read path.

## 7. Run regressions and full quality checks

```powershell
pytest tests/integration/test_dashboard_queries.py `
  tests/integration/test_phase4_observability.py `
  tests/integration/test_memory_recall_pipeline.py `
  tests/scenario/test_social_interaction_observability.py `
  tests/scenario/test_tick_progression.py -q

pytest
ruff check .
```

Expected result: all narrative and existing observatory/simulation tests pass, and no database
schema or public API contract changes are reported.
