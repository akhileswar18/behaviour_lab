from __future__ import annotations

import streamlit as st

from app.dashboard.components.narrative import (
    render_digest,
    render_playback_controls,
    render_scene_window,
    render_trajectory,
)
from app.dashboard.navigation import (
    CONTEXT_AWARE_PAGES,
    CONTEXT_RUN_KEY,
    CONTEXT_SCENARIO_KEY,
    SECONDARY_NAVIGATION,
)
from app.narrative.playback import PlaybackState, advance, load_run
from app.narrative.service import get_run_timeline, list_replayable_runs

STATE_KEY = "narrative_playback_state"


def _detail_page_link(path: str, label: str) -> None:
    try:
        st.page_link(path, label=label)
    except KeyError:
        # Direct `streamlit run .../run_narrative.py` launches have no multipage
        # registry. Keep the evidence page usable and direct users to main.py.
        st.caption(f"{label} · available from the grouped navigation in the observatory")

st.title("Watch a run")
st.caption("Replay a completed simulation as a chronological, read-only screenplay.")

runs = list_replayable_runs()
if not runs:
    st.info("No completed replayable runs are available yet. Run a scenario, then return here.")
    st.stop()

runs_by_id = {str(run.run_id): run for run in runs}
run_ids = list(runs_by_id)
query_run_id = st.query_params.get("run_id")
preferred_run_id = query_run_id or st.session_state.get(CONTEXT_RUN_KEY)
default_index = run_ids.index(preferred_run_id) if preferred_run_id in runs_by_id else 0
selected_run_id = st.selectbox(
    "Completed run",
    options=run_ids,
    index=default_index,
    format_func=lambda run_id: (
        f"{runs_by_id[run_id].scenario_name} · "
        f"ticks {runs_by_id[run_id].start_tick}–{runs_by_id[run_id].end_tick} · "
        f"{runs_by_id[run_id].variant_name}"
    ),
)
selected_run = runs_by_id[selected_run_id]
st.session_state[CONTEXT_RUN_KEY] = selected_run_id
st.session_state[CONTEXT_SCENARIO_KEY] = str(selected_run.scenario_id)
if st.query_params.get("run_id") != selected_run_id:
    st.query_params["run_id"] = selected_run_id
if st.query_params.get("scenario_id") != str(selected_run.scenario_id):
    st.query_params["scenario_id"] = str(selected_run.scenario_id)

timeline = get_run_timeline(selected_run.run_id)
render_digest(timeline.digest)

with st.expander("Explore this run in detail", expanded=False):
    st.caption(
        "The selected scenario stays available when opening context-aware timeline and "
        "social drill-down pages."
    )
    for group, items in SECONDARY_NAVIGATION.items():
        st.markdown(f"**{group}**")
        for title, path in items:
            suffix = " · selected scenario" if path in CONTEXT_AWARE_PAGES else ""
            _detail_page_link(path, f"{title}{suffix}")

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
