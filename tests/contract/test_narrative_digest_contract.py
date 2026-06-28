from app.narrative.digest import digest
from app.narrative.service import get_run_timeline
from tests.fixtures.narrative.run_factory import build_persisted_run


def test_digest_contract_is_one_summary_and_three_to_five_beats() -> None:
    fixture = build_persisted_run()
    result = digest(get_run_timeline(fixture.run_id, engine=fixture.engine))

    assert result.summary.count(".") == 1
    assert result.summary.endswith(".")
    assert 3 <= len(result.beats) <= 5
    assert all(beat.text.endswith(".") for beat in result.beats)


def test_no_arc_run_gets_truthful_stable_digest() -> None:
    fixture = build_persisted_run()
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine).model_copy(deep=True)
    for trajectory in timeline.trajectories:
        for point in trajectory.points:
            point.value = trajectory.points[0].value
    for scene in timeline.scenes:
        scene.events = [event for event in scene.events if event.event_type == "system"]
        scene.is_quiet = not scene.events

    result = digest(timeline)

    assert "steady" in result.summary
    assert [beat.beat_type for beat in result.beats] == ["start", "stable", "end"]
    assert not any("escalat" in beat.text.lower() for beat in result.beats)
