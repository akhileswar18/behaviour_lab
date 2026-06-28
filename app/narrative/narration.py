from __future__ import annotations

import re

from app.narrative.models import StateDelta, TimelineEvent

_NUMBER = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?%?")
_ASSIGNMENT = re.compile(r"\b[a-zA-Z_][\w-]*\s*[=:]\s*[-+]?\d+(?:\.\d+)?%?")
_SPACE = re.compile(r"\s+")

_TONE_ADVERBS = {
    "urgent": "urgently",
    "assertive": "firmly",
    "angry": "angrily",
    "calm": "calmly",
    "concerned": "with concern",
    "supportive": "supportively",
}

_STATE_LABELS = {
    "safety_need": "safety need",
    "social_need": "social need",
    "hunger": "hunger",
    "mood": "mood",
    "active_goals": "active goal",
    "inventory": "inventory",
    "zone_id": "location",
    "tile_x": "location",
    "tile_y": "location",
    "energy": "energy",
    "stress": "stress",
}

_STATE_PRIORITY = (
    "safety_need",
    "inventory",
    "mood",
    "active_goals",
    "zone_id",
    "tile_x",
    "tile_y",
    "social_need",
    "hunger",
    "energy",
    "stress",
)


def _plain_phrase(value: str | None, fallback: str) -> str:
    phrase = (value or "").replace("_", " ").strip()
    phrase = _ASSIGNMENT.sub("", phrase)
    phrase = _NUMBER.sub("", phrase)
    phrase = _SPACE.sub(" ", phrase).strip(" .,:;!?-_")
    return phrase or fallback


def _state_sentence(actor: str, deltas: dict[str, StateDelta]) -> str:
    selected = next((field for field in _STATE_PRIORITY if field in deltas), None)
    if selected is None and deltas:
        selected = sorted(deltas)[0]
    if selected is None:
        return f"{actor}'s recorded state was updated."

    delta = deltas[selected]
    label = _STATE_LABELS.get(selected, _plain_phrase(selected, "state"))
    if delta.change_kind == "increased":
        verb = "rose"
    elif delta.change_kind == "decreased":
        verb = "fell"
    elif delta.change_kind == "added":
        verb = "was added"
    elif delta.change_kind == "removed":
        verb = "was removed"
    else:
        verb = "changed"
    return f"{actor}'s {label} {verb}."


def narrate(event: TimelineEvent) -> str:
    """Return one deterministic sentence built only from structured event fields."""

    actor = event.actor_name or "The system"
    target = event.target_name or "the group"
    action = _plain_phrase(event.action or event.event_subtype, "wait")
    intent = _plain_phrase(event.intent, "communicate").lower()
    tone = _TONE_ADVERBS.get((event.emotional_tone or "").lower())

    if event.event_type == "decision":
        return f"{actor} chose to {action}."

    if event.event_type == "communication":
        if intent in {"warn", "warning", "alert"}:
            modifier = f"{tone} " if tone else ""
            return f"{actor} {modifier}warned {target}."
        if intent in {"propose", "proposal", "suggest"}:
            modifier = f"{tone} " if tone else ""
            return f"{actor} {modifier}proposed a plan to {target}."
        if intent in {"ask", "question", "request"}:
            return f"{actor} asked {target} for a response."
        if intent in {"reassure", "support"}:
            return f"{actor} reassured {target}."
        return f"{actor} communicated with {target} in a {intent} manner."

    if event.event_type == "world_context":
        subject = _plain_phrase(event.action or event.event_subtype, "world event")
        return f"The world shifted as a {subject} unfolded."

    if event.event_type == "planning":
        return f"{actor} revised the plan."

    if event.event_type == "action":
        if action == "move":
            return f"{actor} moved to a new location."
        if action.startswith("move toward "):
            return f"{actor} headed toward {action.removeprefix('move toward ')}."
        if action.startswith("move to "):
            return f"{actor} moved to {action.removeprefix('move to ')}."
        return f"{actor} carried out {action}."

    if event.event_type == "consequence":
        consequence = _plain_phrase(event.event_subtype, "consequence")
        return f"{actor} experienced a {consequence}."

    if event.event_type == "state_change":
        return _state_sentence(actor, event.internals.state_deltas)

    subtype = event.event_subtype.lower()
    if subtype in {"simulation_run_started", "run_started"}:
        return "The simulation run began."
    if subtype in {"simulation_run_completed", "run_completed"}:
        return "The simulation run ended."
    return f"The run recorded a {_plain_phrase(event.event_subtype, 'system event')}."
