from app.narrative.playback import (
    PlaybackState,
    advance,
    load_run,
    pause,
    play,
    scene_window_indices,
    scrub,
    set_speed,
)
from tests.fixtures.narrative.run_factory import fixed_uuid


def test_load_play_pause_speed_scrub_and_run_switch() -> None:
    first_run = fixed_uuid(1)
    second_run = fixed_uuid(2)
    state = load_run(PlaybackState(), first_run, total_scenes=4)
    assert state.scene_index == 0
    assert state.is_playing is False

    state = play(state)
    state = set_speed(state, 2.0)
    state = advance(state)
    assert state.scene_index == 1
    assert state.speed == 2.0
    assert state.is_playing is True

    state = scrub(state, 3)
    assert state.scene_index == 3
    assert state.is_playing is False
    assert advance(play(state)).is_playing is False

    state = pause(play(state))
    assert state.is_playing is False
    switched = load_run(state, second_run, total_scenes=2)
    assert switched.run_id == second_run
    assert switched.scene_index == 0
    assert switched.speed == 1.0


def test_supported_speeds_and_window_for_five_hundred_scenes() -> None:
    state = load_run(PlaybackState(), fixed_uuid(1), total_scenes=500)
    for speed in (0.5, 1.0, 2.0, 5.0):
        state = set_speed(state, speed)
        assert state.speed == speed

    indices = scene_window_indices(total_scenes=500, scene_index=250, max_scenes=25)
    assert len(indices) == 25
    assert 250 in indices
    assert indices == list(range(indices[0], indices[-1] + 1))


def test_invalid_scrub_and_speed_are_rejected() -> None:
    state = load_run(PlaybackState(), fixed_uuid(1), total_scenes=4)

    try:
        scrub(state, 4)
    except ValueError as exc:
        assert "scene_index" in str(exc)
    else:
        raise AssertionError("out-of-range scrub should fail")

    try:
        set_speed(state, 3.0)
    except ValueError as exc:
        assert "speed" in str(exc)
    else:
        raise AssertionError("unsupported speed should fail")
