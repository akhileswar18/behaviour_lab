from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from app.narrative.digest import _Candidate, digest
from app.narrative.service import get_run_timeline
from tests.fixtures.narrative.run_factory import build_persisted_run, fixed_uuid

GOLDEN = Path("tests/fixtures/narrative/representative_digest.json")


def _bytes(result) -> bytes:
    payload = result.model_dump(mode="json")
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _golden_bytes() -> bytes:
    return GOLDEN.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")


def test_digest_detects_ranked_behavioral_turning_points() -> None:
    fixture = build_persisted_run()
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    result = digest(timeline)

    assert result.summary == (
        "The run centered on rising safety needs across the group before the run ended after "
        "Ari headed toward shelter."
    )
    assert 3 <= len(result.beats) <= 5
    assert [beat.beat_type for beat in result.beats][0] == "start"
    assert "need_change" in [beat.beat_type for beat in result.beats]
    assert [beat.beat_type for beat in result.beats][-1] == "end"
    assert result.beats == sorted(
        result.beats,
        key=lambda beat: (beat.tick_number, beat.beat_type_priority, beat.beat_id),
    )


def test_digest_detects_single_intent_proposal_and_later_escalation() -> None:
    fixture = build_persisted_run()
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine).model_copy(deep=True)
    original = next(
        event for scene in timeline.scenes for event in scene.events if event.event_type == "communication"
    )
    ben_id = fixture.agent_ids[1]
    for tick in (1, 3, 4):
        copied = original.model_copy(
            deep=True,
            update={
                "event_id": f"message:{fixed_uuid(8_000 + tick)}",
                "source_id": fixed_uuid(8_000 + tick),
                "tick_number": tick,
                "actor_agent_id": ben_id,
                "actor_name": "Ben",
                "target_agent_id": None,
                "target_name": None,
                "intent": "propose",
                "emotional_tone": "urgent" if tick > 1 else "neutral",
            },
        )
        copied.ordering_key.tick_number = tick
        copied.ordering_key.source_id = str(copied.source_id)
        timeline.scenes[tick - 1].events.append(copied)

    result = digest(timeline)
    types = {beat.beat_type for beat in result.beats}

    assert len(result.beats) == 5
    assert "unanswered_proposals" in types
    assert "single_intent" in types or "escalation" in types


def test_digest_is_byte_identical_across_reconstruction() -> None:
    first_fixture = build_persisted_run()
    second_fixture = build_persisted_run()

    first_timeline = get_run_timeline(first_fixture.run_id, engine=first_fixture.engine)
    first = digest(first_timeline)
    second = digest(get_run_timeline(second_fixture.run_id, engine=second_fixture.engine))
    reordered = first_timeline.model_copy(deep=True)
    reordered.scenes.reverse()
    for scene in reordered.scenes:
        scene.events.reverse()
    reordered.trajectories.reverse()
    for trajectory in reordered.trajectories:
        trajectory.points.reverse()

    assert _bytes(first) == _bytes(second)
    assert _bytes(first) == _bytes(digest(reordered))
    assert _bytes(first) == _golden_bytes()


def test_digest_summary_end_clause_is_lowercase() -> None:
    fixture = build_persisted_run()
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine).model_copy(deep=True)
    for scene in timeline.scenes:
        scene.events = [event for event in scene.events if event.event_type != "action"]

    summary = digest(timeline).summary

    assert " before " in summary
    after = summary.split(" before ", 1)[1]
    assert after[:1].islower(), summary


def test_candidate_rank_key_handles_none_agent_id_on_tie() -> None:
    nameless = _Candidate("need_change", 5, "A.", 100, None, ("e1",))
    named = _Candidate("need_change", 5, "B.", 100, uuid4(), ("e2",))

    ordered = sorted([named, nameless], key=lambda candidate: candidate.rank_key)

    assert len(ordered) == 2
    assert ordered == sorted(ordered, key=lambda candidate: candidate.rank_key)
    assert ordered[0] is nameless
