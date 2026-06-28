import re

import pytest
from sqlmodel import Session, select

from app.narrative.models import AmbiguousRunBoundaryError
from app.narrative.digest import digest
from app.narrative.service import get_run_timeline
from app.persistence.models import Goal, Intention, MemoryRetrievalTrace, RunMetadata
from tests.fixtures.narrative.run_factory import BASE_TIME, build_persisted_run, fixed_uuid


def test_timeline_resolves_markers_deduplicates_and_preserves_silent_tick() -> None:
    fixture = build_persisted_run()

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    assert [scene.tick_number for scene in timeline.scenes] == [1, 2, 3, 4]
    assert timeline.scenes[1].is_quiet is True
    tick_one = timeline.scenes[0].events
    assert sum(event.source_type == "decision_log" for event in tick_one) == 1
    assert sum(event.source_type == "message" for event in tick_one) == 1
    assert not any(
        event.source_type == "simulation_event" and event.event_subtype in {"decision", "message"}
        for event in tick_one
    )
    assert tick_one == sorted(tick_one, key=lambda event: event.ordering_key.as_tuple())


def test_timeline_never_echoes_stored_content_or_raw_metrics() -> None:
    fixture = build_persisted_run()

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    lines = [event.narration for scene in timeline.scenes for event in scene.events]
    for scene in timeline.scenes:
        for event in scene.events:
            if event.normalized_content:
                assert event.normalized_content not in event.narration
            assert not re.search(r"(?<![A-Za-z])\d+(?:\.\d+)?", event.narration)
    assert "The simulation run began." in lines
    assert "The simulation run ended." in lines
    assert any("safety need rose" in line for line in lines)


def test_timeline_includes_the_pure_deterministic_digest() -> None:
    fixture = build_persisted_run()

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    assert timeline.digest is not None
    without_digest = timeline.model_copy(deep=True, update={"digest": None})
    assert timeline.digest == digest(without_digest)


def test_decision_event_joins_all_recorded_comprehensive_internals() -> None:
    fixture = build_persisted_run()

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)
    decision = next(
        event
        for scene in timeline.scenes
        for event in scene.events
        if event.source_type == "decision_log" and event.tick_number == 1
    )
    internals = decision.internals

    assert internals.goal["goal_type"] == "stay_safe"
    assert internals.intention["current_action_type"] == "observe"
    assert internals.rationale == "The group should take shelter"
    assert internals.memory_influences[0]["memory_type"] == "observation"
    assert internals.memory_influences[0]["content"] == "The storm was approaching"
    assert internals.chosen_action == "warn"
    assert internals.needs == {"hunger": 0.15, "safety_need": 0.2, "social_need": 0.23}
    assert internals.mood == "neutral"
    assert internals.location["zone_name"] == "Commons"
    assert internals.inventory == {"food": 1}
    assert list(internals.state_deltas) == sorted(internals.state_deltas)
    assert internals.candidate_actions == []
    assert internals.risk is None


def test_partial_internals_are_omitted_without_inference_or_failure() -> None:
    fixture = build_persisted_run()
    with Session(fixture.engine) as session:
        for model in (MemoryRetrievalTrace, Intention, Goal):
            for row in session.exec(select(model)):
                session.delete(row)
        session.commit()

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)
    decision = next(
        event
        for scene in timeline.scenes
        for event in scene.events
        if event.source_type == "decision_log" and event.tick_number == 1
    )

    assert decision.internals.goal is None
    assert decision.internals.intention is None
    assert decision.internals.memory_influences == []
    assert decision.internals.rationale == "The group should take shelter"
    assert "goal" not in decision.internals.present_payload()
    assert "candidate_actions" not in decision.internals.present_payload()
    assert "risk" not in decision.internals.present_payload()


def test_single_agent_run_remains_replayable() -> None:
    fixture = build_persisted_run(agent_count=1)

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    assert len(timeline.agents) == 1
    assert all(
        event.target_agent_id is None
        for scene in timeline.scenes
        for event in scene.events
        if event.source_type == "message"
    )


def test_agent_dropout_does_not_create_later_activity() -> None:
    fixture = build_persisted_run(dropout_after_tick=2)
    dropped_agent = fixture.agent_ids[-1]

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    later_events = [event for scene in timeline.scenes[2:] for event in scene.events]
    assert all(event.actor_agent_id != dropped_agent for event in later_events)


def test_timestamp_fallback_works_only_without_overlapping_run() -> None:
    fixture = build_persisted_run(include_markers=False)

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)
    assert timeline.run.boundary_source == "timestamp_fallback"

    with Session(fixture.engine) as session:
        session.add(
            RunMetadata(
                id=fixed_uuid(9_000),
                scenario_id=fixture.scenario_id,
                started_at=BASE_TIME,
                ended_at=BASE_TIME.replace(second=40),
                ticks_requested=4,
            )
        )
        session.commit()

    with pytest.raises(AmbiguousRunBoundaryError):
        get_run_timeline(fixture.run_id, engine=fixture.engine)
