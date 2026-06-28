from __future__ import annotations

import streamlit as st

from app.dashboard.components.narrative import (
    render_digest,
    render_playback_controls,
    render_scene_window,
    render_trajectory,
)
from app.narrative.playback import PlaybackState, advance, load_run
from app.narrative.service import get_run_timeline, list_replayable_runs

STATE_KEY = "narrative_playback_state"

st.title("Watch a run")
st.caption("Replay a completed simulation as a chronological, read-only screenplay.")

runs = list_replayable_runs()
if not runs:
    st.info("No completed replayable runs are available yet. Run a scenario, then return here.")
    st.stop()

runs_by_id = {str(run.run_id): run for run in runs}
selected_run_id = st.selectbox(
    "Completed run",
    options=list(runs_by_id),
    format_func=lambda run_id: (
        f"{runs_by_id[run_id].scenario_name} · "
        f"ticks {runs_by_id[run_id].start_tick}–{runs_by_id[run_id].end_tick} · "
        f"{runs_by_id[run_id].variant_name}"
    ),
)
timeline = get_run_timeline(runs_by_id[selected_run_id].run_id)
render_digest(timeline.digest)

stored_state = st.session_state.get(STATE_KEY, PlaybackState())
state = load_run(stored_state, timeline.run.run_id, total_scenes=len(timeline.scenes))
st.session_state[STATE_KEY] = state


def _run_every(current: PlaybackState) -> float | None:
    return (1.0 / current.speed) if current.is_playing else None


@st.fragment(run_every=_run_every(state))
def playback_panel() -> None:
    current = st.session_state[STATE_KEY]
    if current.is_playing:
        was_playing = current.is_playing
        current = advance(current)
        st.session_state[STATE_KEY] = current
        if was_playing and not current.is_playing:
            st.rerun(scope="app")
    ticks = [scene.tick_number for scene in timeline.scenes]
    current = render_playback_controls(current, ticks, state_key=STATE_KEY)
    st.session_state[STATE_KEY] = current
    active_tick = timeline.scenes[current.scene_index].tick_number
    render_trajectory(timeline, active_tick)
    st.markdown("## Screenplay")
    render_scene_window(timeline, current)


playback_panel()
