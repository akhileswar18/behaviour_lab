from datetime import datetime

from app.narrative.timeline import compute_state_deltas, is_meaningful_state_change
from app.persistence.models import AgentStateSnapshot
from tests.fixtures.narrative.run_factory import fixed_uuid


def _snapshot(tick: int, **overrides) -> AgentStateSnapshot:
    values = {
        "id": fixed_uuid(100 + tick),
        "agent_id": fixed_uuid(1),
        "tick_number": tick,
        "mood": "neutral",
        "active_goals": ["observe"],
        "hunger": 0.2,
        "safety_need": 0.2,
        "social_need": 0.2,
        "zone_id": fixed_uuid(2),
        "tile_x": 1,
        "tile_y": 1,
        "inventory": {"food": 1},
        "created_at": datetime(2026, 1, 1, 0, 0, tick),
    }
    values.update(overrides)
    return AgentStateSnapshot(**values)


def test_deltas_are_deterministic_and_field_sorted() -> None:
    before = _snapshot(1)
    after = _snapshot(
        2,
        mood="alert",
        hunger=0.45,
        zone_id=fixed_uuid(3),
        tile_x=2,
        inventory={},
    )

    deltas = compute_state_deltas(before, after)

    assert list(deltas) == sorted(deltas)
    assert deltas["hunger"].numeric_delta == 0.25
    assert deltas["mood"].change_kind == "changed"
    assert deltas["inventory"].after == {}
    assert is_meaningful_state_change(deltas) is True


def test_threshold_crossing_is_meaningful_but_small_routine_delta_is_not() -> None:
    crossing = compute_state_deltas(
        _snapshot(1, safety_need=0.49),
        _snapshot(2, safety_need=0.51),
    )
    routine = compute_state_deltas(
        _snapshot(1, hunger=0.2),
        _snapshot(2, hunger=0.23),
    )

    assert is_meaningful_state_change(crossing) is True
    assert is_meaningful_state_change(routine) is False


def test_missing_prior_snapshot_returns_no_invented_delta() -> None:
    assert compute_state_deltas(None, _snapshot(1)) == {}
