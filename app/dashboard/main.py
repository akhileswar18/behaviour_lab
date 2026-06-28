from __future__ import annotations

import streamlit as st

from app.dashboard.navigation import (
    CONTEXT_RUN_KEY,
    CONTEXT_SCENARIO_KEY,
    PRIMARY_NAVIGATION,
    SECONDARY_NAVIGATION,
)
from app.narrative.service import list_replayable_runs

st.set_page_config(page_title="Behavior Lab Observatory", layout="wide")


def render_observatory_home() -> None:
    st.title("Behavior Lab Observatory")
    st.markdown("## What happened in this run?")
    st.caption(
        "Start with the complete behavioral story, then use the grouped secondary views "
        "when you need underlying detail."
    )

    runs = list_replayable_runs()
    if not runs:
        st.info(
            "No completed replayable runs are available. Run a scenario to produce a "
            "completed run, then return here to watch it."
        )
        return

    runs_by_id = {str(run.run_id): run for run in runs}
    run_ids = list(runs_by_id)
    preferred = st.session_state.get(CONTEXT_RUN_KEY)
    default_index = run_ids.index(preferred) if preferred in runs_by_id else 0
    selected_run_id = st.selectbox(
        "Completed run to watch",
        options=run_ids,
        index=default_index,
        format_func=lambda run_id: (
            f"{runs_by_id[run_id].scenario_name} · "
            f"ticks {runs_by_id[run_id].start_tick}–{runs_by_id[run_id].end_tick} · "
            f"{runs_by_id[run_id].variant_name}"
        ),
    )
    selected = runs_by_id[selected_run_id]
    st.session_state[CONTEXT_RUN_KEY] = selected_run_id
    st.session_state[CONTEXT_SCENARIO_KEY] = str(selected.scenario_id)
    st.page_link(
        "pages/run_narrative.py",
        label="Watch selected run",
        icon="▶️",
        use_container_width=True,
    )


navigation_groups: dict[str, list[st.Page]] = {
    "Watch": [
        st.Page(render_observatory_home, title=PRIMARY_NAVIGATION[0][0], default=True),
        st.Page(PRIMARY_NAVIGATION[1][1], title=PRIMARY_NAVIGATION[1][0]),
    ]
}
for group, items in SECONDARY_NAVIGATION.items():
    navigation_groups[group] = [st.Page(path, title=title) for title, path in items]

st.navigation(navigation_groups, position="sidebar").run()
