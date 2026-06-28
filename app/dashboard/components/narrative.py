from __future__ import annotations

from uuid import UUID

import plotly.graph_objects as go
import streamlit as st

from app.narrative.models import (
    EventInternals,
    RunDigest,
    RunTimeline,
    StateTrajectory,
    TickScene,
)
from app.narrative.playback import (
    SUPPORTED_SPEEDS,
    PlaybackState,
    pause,
    play,
    scene_window_indices,
    scrub,
    set_speed,
)


def render_playback_controls(
    state: PlaybackState,
    scene_ticks: list[int],
    state_key: str | None = None,
) -> PlaybackState:
    play_column, pause_column, status_column = st.columns([1, 1, 4])
    if play_column.button("Play", use_container_width=True):
        state = play(state)
        if state_key:
            st.session_state[state_key] = state
            st.rerun(scope="app")
    if pause_column.button("Pause", use_container_width=True):
        state = pause(state)
        if state_key:
            st.session_state[state_key] = state
            st.rerun(scope="app")
    status_column.caption(
        f"Tick {scene_ticks[state.scene_index]} · "
        f"{'playing' if state.is_playing else 'paused'} · {state.speed:g}x"
    )

    selected_speed = st.select_slider(
        "Playback speed",
        options=list(SUPPORTED_SPEEDS),
        value=state.speed,
        format_func=lambda value: f"{value:g}x",
    )
    if float(selected_speed) != state.speed:
        was_playing = state.is_playing
        state = set_speed(state, float(selected_speed))
        if was_playing and state_key:
            st.session_state[state_key] = state
            st.rerun(scope="app")

    current_tick = scene_ticks[state.scene_index]
    selected_tick = st.slider(
        "Run tick",
        min_value=scene_ticks[0],
        max_value=scene_ticks[-1],
        value=current_tick,
        step=1,
    )
    if selected_tick != current_tick:
        was_playing = state.is_playing
        state = scrub(state, scene_ticks.index(selected_tick))
        if was_playing and state_key:
            st.session_state[state_key] = state
            st.rerun(scope="app")
    return state


def render_digest(run_digest: RunDigest | None) -> None:
    st.markdown("## Run digest")
    if run_digest is None:
        st.caption("No digest is available for this run.")
        return
    st.markdown(run_digest.summary)
    for beat in run_digest.beats:
        st.markdown(f"- **Tick {beat.tick_number}:** {beat.text}")


def _trajectory_label(trajectory: StateTrajectory, names: dict[UUID, str]) -> str:
    return f"{names.get(trajectory.agent_id, str(trajectory.agent_id))} · {trajectory.metric}"


def build_trajectory_figure(
    trajectory: StateTrajectory,
    active_tick: int,
) -> go.Figure:
    figure = go.Figure(
        go.Scatter(
            x=[point.tick_number for point in trajectory.points],
            y=[point.value for point in trajectory.points],
            mode="lines+markers",
            name=trajectory.metric,
        )
    )
    figure.add_vline(x=active_tick, line_dash="dash", line_color="#f5b942")
    figure.update_layout(
        height=260,
        margin={"l": 20, "r": 20, "t": 25, "b": 20},
        xaxis_title="Tick",
        yaxis_title=trajectory.metric.replace("_", " ").title(),
    )
    return figure


def render_trajectory(
    timeline: RunTimeline,
    active_tick: int,
    selected_key: str | None = None,
) -> None:
    if not timeline.trajectories:
        st.info("No state trajectory was recorded for this run.")
        return
    names = {agent.agent_id: agent.name for agent in timeline.agents}
    options = {
        f"{trajectory.agent_id}:{trajectory.metric}": trajectory
        for trajectory in timeline.trajectories
        if trajectory.points
    }
    if not options:
        st.info("No state trajectory was recorded for this run.")
        return
    keys = sorted(options, key=lambda key: _trajectory_label(options[key], names).lower())
    default_key = selected_key if selected_key in options else keys[0]
    selected = st.selectbox(
        "State trajectory",
        options=keys,
        index=keys.index(default_key),
        format_func=lambda key: _trajectory_label(options[key], names),
    )
    trajectory = options[selected]
    figure = build_trajectory_figure(trajectory, active_tick)
    st.plotly_chart(figure, width="stretch")


_INTERNAL_LABELS = {
    "goal": "Goal",
    "intention": "Intention",
    "rationale": "Rationale",
    "memory_influences": "Memory influences",
    "candidate_actions": "Candidate actions",
    "chosen_action": "Chosen action",
    "needs": "Needs",
    "risk": "Risk",
    "risk_tolerance": "Risk tolerance",
    "confidence": "Decision confidence",
    "decision_source": "Decision source",
    "parser_status": "Parser status",
    "fallback_reason": "Fallback reason",
    "mood": "Mood",
    "emotional_tone": "Emotional tone",
    "location": "Location",
    "inventory": "Inventory",
    "state_deltas": "State deltas",
    "persona_factors": "Persona factors",
    "relationship_factors": "Relationship factors",
    "world_factors": "World factors",
    "source_references": "Sources",
}


def _present_internals_payload(internals: EventInternals | object) -> dict[str, object]:
    extractor = getattr(internals, "present_payload", None)
    if callable(extractor):
        return extractor()

    # Streamlit fragments can retain model instances created before a hot reload.
    # Older EventInternals objects still expose Pydantic's model_dump(), so derive
    # the same conditional payload without requiring the newly added instance method.
    payload = internals.model_dump(mode="json", exclude_none=True)
    recorded = set(getattr(internals, "recorded_fields", []))
    excluded = {"recorded_fields", "unavailable_fields"}
    return {
        key: value
        for key, value in payload.items()
        if key not in excluded and value is not None and (value not in ([], {}) or key in recorded)
    }


def internals_sections(internals: EventInternals | object) -> list[tuple[str, object]]:
    payload = _present_internals_payload(internals)
    return [
        (_INTERNAL_LABELS[field], payload[field])
        for field in _INTERNAL_LABELS
        if field in payload
    ]


def render_event_internals(internals: EventInternals) -> None:
    sections = internals_sections(internals)
    if not sections:
        return
    with st.expander("Inspect event internals", expanded=False):
        for label, value in sections:
            st.markdown(f"**{label}**")
            if isinstance(value, (dict, list)):
                st.json(value)
            else:
                st.write(value)


def render_scene(scene: TickScene, active: bool) -> None:
    marker = " — Now" if active else ""
    st.markdown(f"### Tick {scene.tick_number}{marker}")
    if scene.is_quiet:
        st.caption("No recorded activity in this scene.")
        return
    for event in scene.events:
        with st.chat_message("assistant"):
            actor = event.actor_name or "World"
            tags = [event.event_subtype.replace("_", " ")]
            if event.intent:
                tags.append(event.intent)
            if event.emotional_tone:
                tags.append(event.emotional_tone)
            st.markdown(f"**{actor}** · {' · '.join(tags)}")
            st.write(event.narration)
            render_event_internals(event.internals)


def render_scene_window(timeline: RunTimeline, state: PlaybackState) -> None:
    indices = scene_window_indices(
        total_scenes=len(timeline.scenes),
        scene_index=state.scene_index,
        max_scenes=25,
    )
    for index in indices:
        render_scene(timeline.scenes[index], active=index == state.scene_index)
