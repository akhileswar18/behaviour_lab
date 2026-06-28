from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

SUPPORTED_SPEEDS = (0.5, 1.0, 2.0, 5.0)


@dataclass(frozen=True)
class PlaybackState:
    run_id: UUID | None = None
    scene_index: int = 0
    is_playing: bool = False
    speed: float = 1.0
    total_scenes: int = 0


def load_run(state: PlaybackState, run_id: UUID, total_scenes: int) -> PlaybackState:
    if total_scenes < 1:
        raise ValueError("total_scenes must be at least one")
    if state.run_id == run_id and state.total_scenes == total_scenes:
        return state
    return PlaybackState(run_id=run_id, total_scenes=total_scenes)


def play(state: PlaybackState) -> PlaybackState:
    if state.total_scenes < 1 or state.scene_index >= state.total_scenes - 1:
        return replace(state, is_playing=False)
    return replace(state, is_playing=True)


def pause(state: PlaybackState) -> PlaybackState:
    return replace(state, is_playing=False)


def set_speed(state: PlaybackState, speed: float) -> PlaybackState:
    normalized = float(speed)
    if normalized not in SUPPORTED_SPEEDS:
        raise ValueError(f"speed must be one of {SUPPORTED_SPEEDS}")
    return replace(state, speed=normalized)


def scrub(state: PlaybackState, scene_index: int) -> PlaybackState:
    if not 0 <= scene_index < state.total_scenes:
        raise ValueError("scene_index is outside the loaded run")
    return replace(state, scene_index=scene_index, is_playing=False)


def advance(state: PlaybackState) -> PlaybackState:
    if state.total_scenes < 1:
        return replace(state, is_playing=False)
    if state.scene_index >= state.total_scenes - 1:
        return replace(state, scene_index=state.total_scenes - 1, is_playing=False)
    next_index = state.scene_index + 1
    return replace(
        state,
        scene_index=next_index,
        is_playing=state.is_playing and next_index < state.total_scenes - 1,
    )


def scene_window_indices(
    *,
    total_scenes: int,
    scene_index: int,
    max_scenes: int = 25,
) -> list[int]:
    if total_scenes < 1:
        return []
    if not 0 <= scene_index < total_scenes:
        raise ValueError("scene_index is outside the timeline")
    if max_scenes < 1:
        raise ValueError("max_scenes must be positive")
    width = min(total_scenes, max_scenes)
    before = width // 2
    start = max(0, scene_index - before)
    end = min(total_scenes, start + width)
    start = max(0, end - width)
    return list(range(start, end))
