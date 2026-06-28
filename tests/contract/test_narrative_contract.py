from datetime import datetime

from app.narrative.models import (
    EventInternals,
    EventOrderingKey,
    RunDescriptor,
    RunTimeline,
    StateTrajectory,
    TickScene,
    TimelineEvent,
    TrajectoryPoint,
)
from tests.fixtures.narrative.run_factory import fixed_uuid


def test_foundation_dtos_expose_stable_contract_fields() -> None:
    run = RunDescriptor(
        run_id=fixed_uuid(1),
        scenario_id=fixed_uuid(2),
        scenario_name="Fixture",
        run_kind="direct_run",
        variant_name="baseline",
        policy_mode="deterministic",
        started_at=datetime(2026, 1, 1),
        ended_at=datetime(2026, 1, 1, 0, 1),
        start_tick=1,
        end_tick=1,
        ticks_requested=1,
        ticks_completed=1,
        boundary_source="marker_events",
    )
    event = TimelineEvent(
        event_id=f"decision_log:{fixed_uuid(3)}",
        run_id=run.run_id,
        scenario_id=run.scenario_id,
        tick_number=1,
        event_type="decision",
        event_subtype="decision",
        event_type_priority=30,
        created_at=datetime(2026, 1, 1),
        source_type="decision_log",
        source_id=fixed_uuid(3),
        narration="Ari chose to wait.",
        internals=EventInternals(unavailable_fields=["candidate_actions", "risk"]),
        ordering_key=EventOrderingKey(
            tick_number=1,
            event_type_priority=30,
            created_at=datetime(2026, 1, 1),
            source_type_priority=20,
            source_id=str(fixed_uuid(3)),
        ),
    )
    timeline = RunTimeline(
        run=run,
        scenes=[TickScene(tick_number=1, events=[event], agent_ids_present=[])],
        trajectories=[
            StateTrajectory(
                agent_id=fixed_uuid(4),
                metric="hunger",
                points=[TrajectoryPoint(tick_number=1, value=0.2)],
            )
        ],
    )

    payload = timeline.model_dump(mode="json")
    assert payload["run"]["boundary_source"] == "marker_events"
    assert payload["scenes"][0]["events"][0]["narration"].endswith(".")
    assert payload["scenes"][0]["events"][0]["internals"]["unavailable_fields"] == [
        "candidate_actions",
        "risk",
    ]


def test_quiet_scene_contract_contains_no_invented_event() -> None:
    scene = TickScene(tick_number=2, events=[], agent_ids_present=[])

    assert scene.is_quiet is True
    assert scene.events == []


def test_internals_canonicalize_recorded_collections_deterministically() -> None:
    internals = EventInternals(
        memory_influences=[
            {"memory_id": "z", "relevance_score": 0.2},
            {"memory_id": "a", "relevance_score": 0.8},
        ],
        candidate_actions=["wait", "move", "wait"],
        state_deltas={
            "stress": {"field": "stress", "before": 0.1, "after": 0.2, "change_kind": "increased"},
            "hunger": {"field": "hunger", "before": 0.2, "after": 0.1, "change_kind": "decreased"},
        },
        recorded_fields=["rationale", "goal", "rationale"],
        unavailable_fields=["risk", "candidate_actions", "risk"],
        source_references=[
            {"source_type": "memory", "source_id": "z"},
            {"source_type": "decision_log", "source_id": "a"},
        ],
    )

    assert [item["memory_id"] for item in internals.memory_influences] == ["a", "z"]
    assert internals.candidate_actions == ["move", "wait"]
    assert list(internals.state_deltas) == ["hunger", "stress"]
    assert internals.recorded_fields == ["goal", "rationale"]
    assert internals.unavailable_fields == ["candidate_actions", "risk"]
    assert [item["source_id"] for item in internals.source_references] == ["a", "z"]


def test_internals_present_payload_omits_unrecorded_fields() -> None:
    internals = EventInternals(rationale="Recorded reason", chosen_action="wait")

    assert internals.present_payload() == {
        "chosen_action": "wait",
        "rationale": "Recorded reason",
    }
