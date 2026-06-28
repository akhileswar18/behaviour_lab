from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.narrative.models import EventOrderingKey, TimelineEvent

EVENT_TYPE_PRIORITIES = {
    "world_context": 10,
    "planning": 20,
    "decision": 30,
    "action": 40,
    "communication": 50,
    "consequence": 60,
    "state_change": 70,
    "system": 80,
}

SOURCE_TYPE_PRIORITIES = {
    "decision_log": 10,
    "message": 20,
    "simulation_event": 30,
    "state_snapshot": 40,
}

SUBTYPE_CATEGORIES = {
    "world_event": "world_context",
    "plan_change": "planning",
    "interruption": "planning",
    "decision": "decision",
    "move": "action",
    "acquire": "action",
    "consume": "action",
    "resource_shortage": "action",
    "need_threshold": "action",
    "message": "communication",
    "relationship_update": "consequence",
    "memory_write": "consequence",
    "state_change": "state_change",
    "system": "system",
}


def canonical_uuid(value: UUID | str) -> str:
    return str(UUID(str(value))).lower()


def canonical_category(subtype: str) -> str:
    return SUBTYPE_CATEGORIES.get(subtype, "system")


def build_ordering_key(
    *,
    tick_number: int,
    event_type: str,
    created_at: datetime,
    source_type: str,
    source_id: UUID | str,
) -> EventOrderingKey:
    return EventOrderingKey(
        tick_number=tick_number,
        event_type_priority=EVENT_TYPE_PRIORITIES[event_type],
        created_at=created_at,
        source_type_priority=SOURCE_TYPE_PRIORITIES[source_type],
        source_id=canonical_uuid(source_id),
    )


def sort_timeline_events(events: list[TimelineEvent]) -> list[TimelineEvent]:
    return sorted(events, key=lambda event: event.ordering_key.as_tuple())
