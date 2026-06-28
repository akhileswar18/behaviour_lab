from __future__ import annotations

from collections import defaultdict
from typing import Any
from uuid import UUID

from app.narrative.models import (
    AgentIdentity,
    EventInternals,
    RunDescriptor,
    RunTimeline,
    StateDelta,
    StateTrajectory,
    TickScene,
    TimelineEvent,
    TrajectoryPoint,
)
from app.narrative.narration import narrate
from app.narrative.ordering import (
    EVENT_TYPE_PRIORITIES,
    build_ordering_key,
    canonical_category,
    sort_timeline_events,
)
from app.narrative.read_repository import NarrativeRows
from app.persistence.models import AgentStateSnapshot

STATE_FIELDS = (
    "active_goals",
    "beliefs",
    "energy",
    "hunger",
    "inventory",
    "mood",
    "safety_need",
    "social_need",
    "stress",
    "tile_x",
    "tile_y",
    "zone_id",
)
NEED_FIELDS = {"hunger", "safety_need", "social_need"}


def _plain(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _plain(value[key]) for key in sorted(value, key=str)}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


def compute_state_deltas(
    before: AgentStateSnapshot | None,
    after: AgentStateSnapshot,
) -> dict[str, StateDelta]:
    if before is None:
        return {}
    deltas: dict[str, StateDelta] = {}
    for field in sorted(STATE_FIELDS):
        previous = _plain(getattr(before, field, None))
        current = _plain(getattr(after, field, None))
        if previous == current:
            continue
        numeric_delta = None
        if isinstance(previous, (int, float)) and isinstance(current, (int, float)):
            numeric_delta = round(float(current) - float(previous), 10)
            kind = "increased" if numeric_delta > 0 else "decreased"
        elif previous is None:
            kind = "added"
        elif current is None:
            kind = "removed"
        else:
            kind = "changed"
        deltas[field] = StateDelta(
            field=field,
            before=previous,
            after=current,
            numeric_delta=numeric_delta,
            change_kind=kind,
        )
    return deltas


def is_meaningful_state_change(deltas: dict[str, StateDelta]) -> bool:
    if any(field in deltas for field in ("active_goals", "inventory", "mood", "zone_id")):
        return True
    for field in sorted(NEED_FIELDS & deltas.keys()):
        delta = deltas[field]
        if delta.numeric_delta is not None and abs(delta.numeric_delta) >= 0.2:
            return True
        if isinstance(delta.before, (int, float)) and isinstance(delta.after, (int, float)):
            for threshold in (0.5, 0.8):
                if (delta.before < threshold <= delta.after) or (
                    delta.after < threshold <= delta.before
                ):
                    return True
    return False


def _clean_content(content: str, actor_name: str | None = None) -> str:
    compact = " ".join(content.split()).strip().rstrip(".!?")
    if actor_name and compact.lower().startswith(actor_name.lower() + " ") and ":" in compact:
        compact = compact.split(":", 1)[1].strip()
    return compact


def _internals_for_snapshot(
    snapshot: AgentStateSnapshot,
    deltas: dict[str, StateDelta],
    zone_name: str | None = None,
) -> EventInternals:
    return EventInternals(
        needs={
            "hunger": round(float(snapshot.hunger), 10),
            "safety_need": round(float(snapshot.safety_need), 10),
            "social_need": round(float(snapshot.social_need), 10),
        },
        mood=snapshot.mood,
        location={
            "zone_id": str(snapshot.zone_id) if snapshot.zone_id else None,
            "zone_name": zone_name,
            "tile_x": snapshot.tile_x,
            "tile_y": snapshot.tile_y,
        },
        inventory={key: snapshot.inventory[key] for key in sorted(snapshot.inventory)},
        state_deltas=deltas,
        recorded_fields=["inventory", "location", "mood", "needs", "state_deltas"],
        unavailable_fields=["candidate_actions", "risk"],
        source_references=[{"source_type": "state_snapshot", "source_id": str(snapshot.id)}],
    )


def _uuid_from(value: Any) -> UUID | None:
    if not value:
        return None
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None


def _goal_evidence(goal: Any | None) -> dict[str, Any] | None:
    if goal is None:
        return None
    return {
        "goal_id": str(goal.id),
        "goal_type": goal.goal_type,
        "priority": goal.priority,
        "source": goal.source,
        "status_at_reconstruction": goal.status,
        "target": _plain(goal.target),
    }


def _intention_evidence(intention: Any | None) -> dict[str, Any] | None:
    if intention is None:
        return None
    return {
        "current_action_type": intention.current_action_type,
        "goal_id": str(intention.goal_id) if intention.goal_id else None,
        "intention_id": str(intention.id),
        "is_interruptible": intention.is_interruptible,
        "rationale": intention.rationale,
        "status_at_reconstruction": intention.status,
        "target_resource_id": (
            str(intention.target_resource_id) if intention.target_resource_id else None
        ),
        "target_zone_id": str(intention.target_zone_id) if intention.target_zone_id else None,
    }


def _memory_evidence(decision_id: UUID, rows: NarrativeRows) -> list[dict[str, Any]]:
    memories = {memory.id: memory for memory in rows.memories}
    evidence = []
    for trace in sorted(
        (trace for trace in rows.memory_traces if trace.decision_log_id == decision_id),
        key=lambda item: (str(item.memory_id), str(item.id)),
    ):
        memory = memories.get(trace.memory_id)
        if memory is None:
            continue
        evidence.append(
            {
                "content": memory.content,
                "memory_id": str(memory.id),
                "memory_type": memory.memory_type,
                "relevance_score": trace.relevance_score,
                "salience": memory.salience,
                "source_event_id": str(memory.source_event_id) if memory.source_event_id else None,
                "trace_id": str(trace.id),
                "valence": memory.valence,
            }
        )
    return evidence


def _merge_snapshot_evidence(
    internals: EventInternals,
    snapshot: AgentStateSnapshot | None,
    deltas: dict[str, StateDelta],
    zone_names: dict[UUID, str],
) -> None:
    if snapshot is None:
        return
    snapshot_evidence = _internals_for_snapshot(
        snapshot,
        deltas,
        zone_names.get(snapshot.zone_id) if snapshot.zone_id else None,
    )
    internals.needs = snapshot_evidence.needs
    internals.mood = snapshot_evidence.mood
    internals.location = snapshot_evidence.location
    internals.inventory = snapshot_evidence.inventory
    internals.state_deltas = snapshot_evidence.state_deltas
    internals.recorded_fields.extend(snapshot_evidence.recorded_fields)
    internals.source_references.extend(snapshot_evidence.source_references)
    internals.canonicalize_collections()


def assemble_run_timeline(descriptor: RunDescriptor, rows: NarrativeRows) -> RunTimeline:
    personas_by_id = {persona.id: persona for persona in rows.personas}
    names = {agent.id: agent.name for agent in rows.agents}
    persona_by_agent = {
        agent.id: personas_by_id.get(agent.persona_profile_id) for agent in rows.agents
    }
    zone_names = {zone.id: zone.name for zone in rows.zones}
    goals_by_id = {goal.id: goal for goal in rows.goals}
    intentions_by_id = {intention.id: intention for intention in rows.intentions}
    linked_decision_events: dict[UUID, Any] = {}
    for source_event in sorted(rows.events, key=lambda item: (item.created_at, str(item.id))):
        decision_id = _uuid_from((source_event.payload or {}).get("decision_id"))
        if decision_id:
            linked_decision_events[decision_id] = source_event

    states_by_agent: dict[UUID, list[AgentStateSnapshot]] = defaultdict(list)
    for state in rows.states:
        states_by_agent[state.agent_id].append(state)
    snapshot_by_agent_tick: dict[tuple[UUID, int], AgentStateSnapshot] = {}
    deltas_by_snapshot: dict[UUID, dict[str, StateDelta]] = {}
    for agent_id in sorted(states_by_agent, key=str):
        ordered = sorted(
            states_by_agent[agent_id],
            key=lambda state: (state.tick_number, state.created_at, str(state.id)),
        )
        previous = None
        for state in ordered:
            deltas_by_snapshot[state.id] = compute_state_deltas(previous, state)
            snapshot_by_agent_tick[(agent_id, state.tick_number)] = state
            previous = state

    identities = []
    for agent in sorted(rows.agents, key=lambda row: (row.name.lower(), str(row.id))):
        persona = personas_by_id.get(agent.persona_profile_id)
        identities.append(
            AgentIdentity(
                agent_id=agent.id,
                name=agent.name,
                persona_label=persona.label if persona else None,
                communication_style=persona.communication_style if persona else None,
            )
        )

    events: list[TimelineEvent] = []
    decision_ids = {decision.id for decision in rows.decisions}
    decisions_by_id = {decision.id: decision for decision in rows.decisions}
    message_ids = {message.id for message in rows.messages}

    for decision in rows.decisions:
        category = "decision"
        ordering = build_ordering_key(
            tick_number=decision.tick_number,
            event_type=category,
            created_at=decision.created_at,
            source_type="decision_log",
            source_id=decision.id,
        )
        actor = names.get(decision.agent_id, str(decision.agent_id))
        linked_event = linked_decision_events.get(decision.id)
        linked_payload = linked_event.payload if linked_event else {}
        goal = goals_by_id.get(_uuid_from(linked_payload.get("goal_id")))
        intention = intentions_by_id.get(_uuid_from(linked_payload.get("intention_id")))
        memories = _memory_evidence(decision.id, rows)
        persona = persona_by_agent.get(decision.agent_id)
        recorded_fields = [
            "chosen_action",
            "confidence",
            "decision_source",
            "parser_status",
            "rationale",
        ]
        if decision.fallback_reason is not None:
            recorded_fields.append("fallback_reason")
        if goal:
            recorded_fields.append("goal")
        if intention:
            recorded_fields.append("intention")
        if memories:
            recorded_fields.append("memory_influences")
        if persona:
            recorded_fields.append("risk_tolerance")
        if decision.persona_factors:
            recorded_fields.append("persona_factors")
        if decision.relationship_factors:
            recorded_fields.append("relationship_factors")
        if decision.world_event_factors:
            recorded_fields.append("world_factors")
        references = [{"source_type": "decision_log", "source_id": str(decision.id)}]
        if linked_event:
            references.append(
                {"source_type": "simulation_event", "source_id": str(linked_event.id)}
            )
        if goal:
            references.append({"source_type": "goal", "source_id": str(goal.id)})
        if intention:
            references.append({"source_type": "intention", "source_id": str(intention.id)})
        for memory in memories:
            references.extend(
                [
                    {"source_type": "memory", "source_id": memory["memory_id"]},
                    {"source_type": "memory_trace", "source_id": memory["trace_id"]},
                ]
            )
        internals = EventInternals(
            confidence=decision.confidence,
            decision_source=decision.decision_source,
            parser_status=decision.parser_status,
            fallback_reason=decision.fallback_reason,
            goal=_goal_evidence(goal),
            intention=_intention_evidence(intention),
            rationale=decision.rationale,
            memory_influences=memories,
            chosen_action=decision.selected_action,
            risk_tolerance=persona.risk_tolerance if persona else None,
            persona_factors={
                key: decision.persona_factors[key] for key in sorted(decision.persona_factors)
            },
            relationship_factors={
                key: decision.relationship_factors[key]
                for key in sorted(decision.relationship_factors)
            },
            world_factors={
                key: decision.world_event_factors[key]
                for key in sorted(decision.world_event_factors)
            },
            recorded_fields=recorded_fields,
            unavailable_fields=["candidate_actions", "risk"],
            source_references=references,
        )
        snapshot = snapshot_by_agent_tick.get((decision.agent_id, decision.tick_number))
        _merge_snapshot_evidence(
            internals,
            snapshot,
            deltas_by_snapshot.get(snapshot.id, {}) if snapshot else {},
            zone_names,
        )
        events.append(
            TimelineEvent(
                event_id=f"decision_log:{decision.id}",
                run_id=descriptor.run_id,
                scenario_id=descriptor.scenario_id,
                tick_number=decision.tick_number,
                event_type=category,
                event_subtype="decision",
                event_type_priority=EVENT_TYPE_PRIORITIES[category],
                created_at=decision.created_at,
                source_type="decision_log",
                source_id=decision.id,
                actor_agent_id=decision.agent_id,
                actor_name=actor,
                action=decision.selected_action,
                normalized_content=_clean_content(decision.rationale),
                narration="Pending narration.",
                internals=internals,
                ordering_key=ordering,
            )
        )

    for message in rows.messages:
        category = "communication"
        ordering = build_ordering_key(
            tick_number=message.tick_number,
            event_type=category,
            created_at=message.created_at,
            source_type="message",
            source_id=message.id,
        )
        actor = names.get(message.sender_agent_id, str(message.sender_agent_id))
        target = names.get(message.receiver_agent_id) if message.receiver_agent_id else None
        clean = _clean_content(message.content, actor)
        internals = EventInternals(
            emotional_tone=message.emotional_tone,
            recorded_fields=["emotional_tone", "intent"],
            unavailable_fields=["candidate_actions", "risk"],
            source_references=[{"source_type": "message", "source_id": str(message.id)}],
        )
        snapshot = snapshot_by_agent_tick.get(
            (message.sender_agent_id, message.tick_number)
        )
        _merge_snapshot_evidence(
            internals,
            snapshot,
            deltas_by_snapshot.get(snapshot.id, {}) if snapshot else {},
            zone_names,
        )
        events.append(
            TimelineEvent(
                event_id=f"message:{message.id}",
                run_id=descriptor.run_id,
                scenario_id=descriptor.scenario_id,
                tick_number=message.tick_number,
                event_type=category,
                event_subtype="message",
                event_type_priority=EVENT_TYPE_PRIORITIES[category],
                created_at=message.created_at,
                source_type="message",
                source_id=message.id,
                actor_agent_id=message.sender_agent_id,
                actor_name=actor,
                target_agent_id=message.receiver_agent_id,
                target_name=target,
                intent=message.intent,
                emotional_tone=message.emotional_tone,
                normalized_content=clean,
                narration="Pending narration.",
                internals=internals,
                ordering_key=ordering,
            )
        )

    for event in rows.events:
        payload = event.payload or {}
        if event.event_type == "decision" and payload.get("decision_id"):
            try:
                if UUID(str(payload["decision_id"])) in decision_ids:
                    continue
            except ValueError:
                pass
        if event.event_type == "message" and payload.get("message_id"):
            try:
                if UUID(str(payload["message_id"])) in message_ids:
                    continue
            except ValueError:
                pass
        category = canonical_category(event.event_type)
        ordering = build_ordering_key(
            tick_number=event.tick_number,
            event_type=category,
            created_at=event.created_at,
            source_type="simulation_event",
            source_id=event.id,
        )
        actor = names.get(event.actor_agent_id) if event.actor_agent_id else None
        target = names.get(event.target_agent_id) if event.target_agent_id else None
        linked_decision_id = _uuid_from(payload.get("decision_id"))
        linked_decision = decisions_by_id.get(linked_decision_id)
        event_recorded_fields = []
        event_references = [
            {"source_type": "simulation_event", "source_id": str(event.id)}
        ]
        event_internals = EventInternals(
            confidence=linked_decision.confidence if linked_decision else None,
            decision_source=linked_decision.decision_source if linked_decision else None,
            parser_status=linked_decision.parser_status if linked_decision else None,
            fallback_reason=linked_decision.fallback_reason if linked_decision else None,
            rationale=linked_decision.rationale if linked_decision else None,
            memory_influences=(
                _memory_evidence(linked_decision.id, rows) if linked_decision else []
            ),
            chosen_action=linked_decision.selected_action if linked_decision else None,
            emotional_tone=(str(payload["emotional_tone"]) if payload.get("emotional_tone") else None),
            recorded_fields=event_recorded_fields,
            unavailable_fields=["candidate_actions", "risk"],
            source_references=event_references,
        )
        if linked_decision:
            event_internals.recorded_fields.extend(
                ["chosen_action", "confidence", "decision_source", "parser_status", "rationale"]
            )
            event_internals.source_references.append(
                {"source_type": "decision_log", "source_id": str(linked_decision.id)}
            )
            if event_internals.memory_influences:
                event_internals.recorded_fields.append("memory_influences")
        if event.actor_agent_id:
            snapshot = snapshot_by_agent_tick.get(
                (event.actor_agent_id, event.tick_number)
            )
            _merge_snapshot_evidence(
                event_internals,
                snapshot,
                deltas_by_snapshot.get(snapshot.id, {}) if snapshot else {},
                zone_names,
            )
        event_internals.canonicalize_collections()
        events.append(
            TimelineEvent(
                event_id=f"simulation_event:{event.id}",
                run_id=descriptor.run_id,
                scenario_id=descriptor.scenario_id,
                tick_number=event.tick_number,
                event_type=category,
                event_subtype=str(payload.get("label") or event.event_type),
                event_type_priority=EVENT_TYPE_PRIORITIES[category],
                created_at=event.created_at,
                source_type="simulation_event",
                source_id=event.id,
                actor_agent_id=event.actor_agent_id,
                actor_name=actor,
                target_agent_id=event.target_agent_id,
                target_name=target,
                action=(
                    str(payload.get("action") or payload.get("event_name"))
                    if payload.get("action") or payload.get("event_name")
                    else None
                ),
                normalized_content=_clean_content(event.content, actor),
                narration="Pending narration.",
                internals=event_internals,
                ordering_key=ordering,
            )
        )

    trajectories: list[StateTrajectory] = []
    for agent_id in sorted(states_by_agent, key=str):
        ordered_states = sorted(
            states_by_agent[agent_id],
            key=lambda state: (state.tick_number, state.created_at, str(state.id)),
        )
        previous: AgentStateSnapshot | None = None
        for state in ordered_states:
            deltas = compute_state_deltas(previous, state)
            if descriptor.start_tick <= state.tick_number <= descriptor.end_tick:
                if is_meaningful_state_change(deltas):
                    category = "state_change"
                    ordering = build_ordering_key(
                        tick_number=state.tick_number,
                        event_type=category,
                        created_at=state.created_at,
                        source_type="state_snapshot",
                        source_id=state.id,
                    )
                    actor = names.get(agent_id, str(agent_id))
                    events.append(
                        TimelineEvent(
                            event_id=f"state_snapshot:{state.id}",
                            run_id=descriptor.run_id,
                            scenario_id=descriptor.scenario_id,
                            tick_number=state.tick_number,
                            event_type=category,
                            event_subtype="state_change",
                            event_type_priority=EVENT_TYPE_PRIORITIES[category],
                            created_at=state.created_at,
                            source_type="state_snapshot",
                            source_id=state.id,
                            actor_agent_id=agent_id,
                            actor_name=actor,
                            narration="Pending narration.",
                            internals=_internals_for_snapshot(
                                state,
                                deltas,
                                zone_names.get(state.zone_id) if state.zone_id else None,
                            ),
                            ordering_key=ordering,
                        )
                    )
            previous = state

        in_range = [
            state
            for state in ordered_states
            if descriptor.start_tick <= state.tick_number <= descriptor.end_tick
        ]
        for metric in ("energy", "hunger", "safety_need", "social_need", "stress"):
            trajectories.append(
                StateTrajectory(
                    agent_id=agent_id,
                    metric=metric,
                    points=[
                        TrajectoryPoint(
                            tick_number=state.tick_number,
                            value=float(getattr(state, metric)),
                        )
                        for state in in_range
                    ],
                )
            )

    for event in events:
        event.narration = narrate(event)

    ordered_events = sort_timeline_events(events)
    events_by_tick: dict[int, list[TimelineEvent]] = defaultdict(list)
    for event in ordered_events:
        events_by_tick[event.tick_number].append(event)

    scenes = []
    for tick in range(descriptor.start_tick, descriptor.end_tick + 1):
        tick_events = events_by_tick.get(tick, [])
        present = sorted(
            {
                agent_id
                for event in tick_events
                for agent_id in (event.actor_agent_id, event.target_agent_id)
                if agent_id is not None
            },
            key=str,
        )
        scenes.append(TickScene(tick_number=tick, events=tick_events, agent_ids_present=present))

    return RunTimeline(
        run=descriptor,
        agents=identities,
        scenes=scenes,
        trajectories=sorted(trajectories, key=lambda item: (str(item.agent_id), item.metric)),
        missing_field_summary=["candidate_actions", "risk"],
    )
