from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID

from app.narrative.models import DigestBeat, RunDigest, RunTimeline, TimelineEvent

_NEED_LABELS = {
    "hunger": "hunger",
    "safety_need": "safety need",
    "social_need": "social need",
}
_ASSERTIVE_TONES = {"angry", "assertive", "urgent"}
_ASSERTIVE_INTENTS = {"alert", "demand", "warn", "warning"}
_BEAT_PRIORITIES = {
    "start": 10,
    "need_change": 30,
    "single_intent": 40,
    "unanswered_proposals": 50,
    "escalation": 60,
    "stable": 70,
    "end": 90,
}


@dataclass(frozen=True)
class _Candidate:
    beat_type: str
    tick_number: int
    text: str
    score: int
    agent_id: UUID | None
    evidence_event_ids: tuple[str, ...]

    @property
    def rank_key(self) -> tuple[int, int, int, str, str]:
        first_evidence = self.evidence_event_ids[0] if self.evidence_event_ids else ""
        return (
            -self.score,
            self.tick_number,
            _BEAT_PRIORITIES[self.beat_type],
            "" if self.agent_id is None else str(self.agent_id),
            first_evidence,
        )

    def as_beat(self) -> DigestBeat:
        identity = str(self.agent_id) if self.agent_id else "run"
        evidence = self.evidence_event_ids[0] if self.evidence_event_ids else "none"
        return DigestBeat(
            beat_id=f"{self.beat_type}:{self.tick_number}:{identity}:{evidence}",
            beat_type=self.beat_type,
            beat_type_priority=_BEAT_PRIORITIES[self.beat_type],
            tick_number=self.tick_number,
            text=self.text,
            score=self.score,
            agent_id=self.agent_id,
            evidence_event_ids=list(self.evidence_event_ids),
        )


def _events(timeline: RunTimeline) -> list[TimelineEvent]:
    return sorted(
        (event for scene in timeline.scenes for event in scene.events),
        key=lambda event: event.ordering_key.as_tuple(),
    )


def _human_list(names: list[str]) -> str:
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def _start_candidate(timeline: RunTimeline, events: list[TimelineEvent]) -> _Candidate:
    world = next((event for event in events if event.event_type == "world_context"), None)
    if world and world.action:
        text = f"The run opened as a {world.action.replace('_', ' ')} unfolded."
        evidence = (world.event_id,)
    else:
        text = "The run opened with its first persisted scene."
        evidence = (events[0].event_id,) if events else ()
    return _Candidate("start", timeline.run.start_tick, text, 100, None, evidence)


def _last_action(events: list[TimelineEvent]) -> TimelineEvent | None:
    actions = [event for event in events if event.event_type == "action" and event.action]
    return actions[-1] if actions else None


def _end_candidate(timeline: RunTimeline, events: list[TimelineEvent]) -> _Candidate:
    action = _last_action(events)
    if action and action.action and action.action.startswith("move toward "):
        destination = action.action.removeprefix("move toward ").replace("_", " ")
        text = f"The run ended after {action.actor_name or 'an agent'} headed toward {destination}."
        evidence = (action.event_id,)
        agent_id = action.actor_agent_id
    elif action:
        text = f"The run ended after {action.actor_name or 'an agent'} completed the last recorded action."
        evidence = (action.event_id,)
        agent_id = action.actor_agent_id
    else:
        final = events[-1] if events else None
        text = "The run reached its recorded end without a final agent action."
        evidence = (final.event_id,) if final else ()
        agent_id = None
    return _Candidate("end", timeline.run.end_tick, text, 200, agent_id, evidence)


def _need_candidates(
    timeline: RunTimeline,
    events: list[TimelineEvent],
) -> list[_Candidate]:
    names = {agent.agent_id: agent.name for agent in timeline.agents}
    grouped: dict[tuple[str, str], list[tuple[UUID, int, int]]] = defaultdict(list)
    for trajectory in sorted(timeline.trajectories, key=lambda item: (item.metric, str(item.agent_id))):
        if trajectory.metric not in _NEED_LABELS or len(trajectory.points) < 2:
            continue
        points = sorted(trajectory.points, key=lambda point: point.tick_number)
        difference = points[-1].value - points[0].value
        basis_points = int(round(abs(difference) * 10_000))
        if basis_points < 2_000:
            continue
        direction = "rose" if difference > 0 else "fell"
        change_tick = next(
            (
                point.tick_number
                for point in points[1:]
                if abs(point.value - points[0].value) >= 0.2
            ),
            points[-1].tick_number,
        )
        grouped[(trajectory.metric, direction)].append(
            (trajectory.agent_id, basis_points, change_tick)
        )

    candidates = []
    for (metric, direction), changes in sorted(grouped.items()):
        changes.sort(key=lambda item: str(item[0]))
        agent_names = [names.get(agent_id, str(agent_id)) for agent_id, _, _ in changes]
        if len(agent_names) > 1:
            text = f"{_NEED_LABELS[metric].capitalize()}s {direction} across {_human_list(agent_names)}."
        else:
            text = f"{agent_names[0]}'s {_NEED_LABELS[metric]} {direction} over the run."
        actor_ids = {agent_id for agent_id, _, _ in changes}
        evidence = tuple(
            event.event_id
            for event in events
            if event.event_type == "state_change"
            and event.actor_agent_id in actor_ids
            and metric in event.internals.state_deltas
        )
        candidates.append(
            _Candidate(
                "need_change",
                max(change_tick for _, _, change_tick in changes),
                text,
                max(score for _, score, _ in changes) + len(changes) * 100,
                changes[0][0],
                evidence,
            )
        )
    return candidates


def _communication_candidates(events: list[TimelineEvent]) -> list[_Candidate]:
    by_actor: dict[UUID, list[TimelineEvent]] = defaultdict(list)
    for event in events:
        if event.event_type == "communication" and event.actor_agent_id:
            by_actor[event.actor_agent_id].append(event)

    candidates: list[_Candidate] = []
    for agent_id in sorted(by_actor, key=str):
        communications = sorted(by_actor[agent_id], key=lambda event: event.ordering_key.as_tuple())
        intents = sorted({(event.intent or "general").lower() for event in communications})
        actor = communications[0].actor_name or str(agent_id)
        if len(communications) >= 2 and len(intents) == 1:
            intent = intents[0].replace("_", " ")
            candidates.append(
                _Candidate(
                    "single_intent",
                    communications[-1].tick_number,
                    f"{actor} communicated only with a {intent} intent.",
                    7_000 + len(communications),
                    agent_id,
                    tuple(event.event_id for event in communications),
                )
            )

        proposals = [
            event
            for event in communications
            if (event.intent or "").lower() in {"proposal", "propose", "suggest"}
        ]
        if len(proposals) >= 2:
            last_tick = proposals[-1].tick_number
            later_action = any(
                event.actor_agent_id == agent_id
                and event.event_type in {"action", "decision"}
                and event.tick_number > last_tick
                for event in events
            )
            if not later_action:
                candidates.append(
                    _Candidate(
                        "unanswered_proposals",
                        last_tick,
                        f"{actor}'s proposals received no recorded follow-through and then stopped.",
                        9_000 + len(proposals),
                        agent_id,
                        tuple(event.event_id for event in proposals),
                    )
                )
    return candidates


def _escalation_candidate(
    timeline: RunTimeline,
    events: list[TimelineEvent],
) -> _Candidate | None:
    midpoint = (timeline.run.start_tick + timeline.run.end_tick) // 2
    assertive = [
        event
        for event in events
        if event.event_type == "communication"
        and (
            (event.emotional_tone or "").lower() in _ASSERTIVE_TONES
            or (event.intent or "").lower() in _ASSERTIVE_INTENTS
        )
    ]
    early = [event for event in assertive if event.tick_number <= midpoint]
    late = [event for event in assertive if event.tick_number > midpoint]
    if len(late) <= len(early) or not late:
        return None
    return _Candidate(
        "escalation",
        late[0].tick_number,
        "Assertive communication became more frequent later in the run.",
        8_000 + len(late) - len(early),
        late[0].actor_agent_id,
        tuple(event.event_id for event in assertive),
    )


def _stable_candidate(timeline: RunTimeline, events: list[TimelineEvent]) -> _Candidate:
    midpoint = (timeline.run.start_tick + timeline.run.end_tick) // 2
    evidence = (events[0].event_id, events[-1].event_id) if events else ()
    return _Candidate(
        "stable",
        midpoint,
        "Recorded behavior remained steady without a notable shift.",
        50,
        None,
        evidence,
    )


def _summary(candidates: list[_Candidate], end: _Candidate) -> str:
    need = next((candidate for candidate in candidates if candidate.beat_type == "need_change"), None)
    if need:
        end_phrase = end.text.removesuffix(".")
        end_phrase = end_phrase[0].lower() + end_phrase[1:] if end_phrase else end_phrase
        if " across " in need.text:
            need_clause = need.text.split(" across ", 1)[0].lower()
            if need_clause.endswith(" rose"):
                need_phrase = f"rising {need_clause.removesuffix(' rose')}"
            elif need_clause.endswith(" fell"):
                need_phrase = f"falling {need_clause.removesuffix(' fell')}"
            else:
                need_phrase = need_clause
            return f"The run centered on {need_phrase} across the group before {end_phrase}."
        return f"The run centered on {need.text.removesuffix('.').lower()} before {end_phrase}."
    proposal = next(
        (candidate for candidate in candidates if candidate.beat_type == "unanswered_proposals"),
        None,
    )
    if proposal:
        return "The run centered on repeated proposals without recorded follow-through before it ended."
    escalation = next(
        (candidate for candidate in candidates if candidate.beat_type == "escalation"),
        None,
    )
    if escalation:
        return "The run grew more assertive before reaching its recorded end."
    return "The run remained behaviorally steady and reached its recorded end without a notable turning point."


def digest(timeline: RunTimeline) -> RunDigest:
    """Build a deterministic, evidence-grounded run digest without external state."""

    events = _events(timeline)
    start = _start_candidate(timeline, events)
    end = _end_candidate(timeline, events)
    candidates = _need_candidates(timeline, events)
    candidates.extend(_communication_candidates(events))
    escalation = _escalation_candidate(timeline, events)
    if escalation:
        candidates.append(escalation)

    ranked = sorted(candidates, key=lambda candidate: candidate.rank_key)
    selected = ranked[:3]
    if not selected:
        selected = [_stable_candidate(timeline, events)]
    beats = [start.as_beat(), *(candidate.as_beat() for candidate in selected), end.as_beat()]
    beats.sort(key=lambda beat: (beat.tick_number, beat.beat_type_priority, beat.beat_id))
    return RunDigest(summary=_summary(ranked, end), beats=beats)
