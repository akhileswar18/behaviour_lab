from datetime import datetime

from app.narrative.models import EventInternals, TimelineEvent
from app.narrative.ordering import build_ordering_key, sort_timeline_events
from tests.fixtures.narrative.run_factory import fixed_uuid


def _event(source_id: int, category: str, subtype: str) -> TimelineEvent:
    ordering_key = build_ordering_key(
        tick_number=1,
        event_type=category,
        created_at=datetime(2026, 1, 1),
        source_type="simulation_event",
        source_id=fixed_uuid(source_id),
    )
    return TimelineEvent(
        event_id=f"simulation_event:{fixed_uuid(source_id)}",
        run_id=fixed_uuid(1),
        scenario_id=fixed_uuid(2),
        tick_number=1,
        event_type=category,
        event_subtype=subtype,
        event_type_priority=ordering_key.event_type_priority,
        created_at=ordering_key.created_at,
        source_type="simulation_event",
        source_id=fixed_uuid(source_id),
        narration="A stable event occurred.",
        internals=EventInternals(),
        ordering_key=ordering_key,
    )


def test_total_order_is_stable_for_shuffled_equal_timestamp_events() -> None:
    events = [
        _event(9, "communication", "message"),
        _event(8, "action", "move"),
        _event(7, "decision", "decision"),
        _event(6, "world_context", "world_event"),
        _event(5, "planning", "plan_change"),
    ]

    forward = sort_timeline_events(events)
    backward = sort_timeline_events(list(reversed(events)))

    assert [event.event_id for event in forward] == [event.event_id for event in backward]
    assert [event.event_type for event in forward] == [
        "world_context",
        "planning",
        "decision",
        "action",
        "communication",
    ]


def test_uuid_is_final_stable_tiebreaker() -> None:
    events = [_event(12, "system", "system"), _event(10, "system", "system")]

    ordered = sort_timeline_events(events)

    assert [event.source_id for event in ordered] == [fixed_uuid(10), fixed_uuid(12)]
