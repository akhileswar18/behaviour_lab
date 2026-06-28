from app.narrative.playback import PlaybackState, advance, load_run, play
from app.narrative.service import get_run_timeline
from tests.fixtures.narrative.run_factory import build_persisted_run


def test_fixture_run_can_be_followed_from_first_scene_to_last() -> None:
    fixture = build_persisted_run(dropout_after_tick=2)
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)
    state = load_run(PlaybackState(), fixture.run_id, total_scenes=len(timeline.scenes))

    visited = []
    state = play(state)
    while True:
        scene = timeline.scenes[state.scene_index]
        visited.append(scene.tick_number)
        next_state = advance(state)
        if next_state.scene_index == state.scene_index:
            state = next_state
            break
        state = next_state

    lines = [event.narration for scene in timeline.scenes for event in scene.events]
    assert visited == [1, 2, 3, 4]
    assert timeline.scenes[1].is_quiet is True
    assert any("storm" in line.lower() for line in lines)
    assert any("shelter" in line.lower() for line in lines)
    assert state.is_playing is False


def test_silent_tick_and_dropout_do_not_invent_agent_activity() -> None:
    fixture = build_persisted_run(dropout_after_tick=2)
    dropped_agent = fixture.agent_ids[-1]
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    assert timeline.scenes[1].events == []
    assert all(
        event.actor_agent_id != dropped_agent
        for scene in timeline.scenes[2:]
        for event in scene.events
    )
