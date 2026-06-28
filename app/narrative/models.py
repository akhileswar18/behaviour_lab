from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class NarrativeError(RuntimeError):
    """Base error for completed-run narrative reconstruction."""


class RunNotFoundError(NarrativeError):
    pass


class RunNotCompleteError(NarrativeError):
    pass


class RunNotReplayableError(NarrativeError):
    pass


class AmbiguousRunBoundaryError(NarrativeError):
    pass


class NarrativeContractError(NarrativeError):
    pass


class RunDescriptor(BaseModel):
    run_id: UUID
    scenario_id: UUID
    scenario_name: str
    run_kind: str
    variant_name: str
    policy_mode: str
    started_at: datetime
    ended_at: datetime
    start_tick: int = Field(ge=0)
    end_tick: int = Field(ge=0)
    ticks_requested: int = Field(ge=0)
    ticks_completed: int = Field(gt=0)
    boundary_source: Literal["marker_events", "timestamp_fallback"]

    @model_validator(mode="after")
    def validate_tick_range(self) -> "RunDescriptor":
        if self.end_tick < self.start_tick:
            raise ValueError("end_tick must be greater than or equal to start_tick")
        return self


class AgentIdentity(BaseModel):
    agent_id: UUID
    name: str
    persona_label: str | None = None
    communication_style: str | None = None


class StateDelta(BaseModel):
    field: str
    before: Any = None
    after: Any = None
    numeric_delta: float | None = None
    change_kind: Literal["increased", "decreased", "changed", "added", "removed"]


class EventInternals(BaseModel):
    needs: dict[str, float] | None = None
    risk: float | None = None
    risk_tolerance: float | None = None
    confidence: float | None = None
    decision_source: str | None = None
    parser_status: str | None = None
    fallback_reason: str | None = None
    goal: dict[str, Any] | None = None
    intention: dict[str, Any] | None = None
    rationale: str | None = None
    memory_influences: list[dict[str, Any]] = Field(default_factory=list)
    candidate_actions: list[str] = Field(default_factory=list)
    chosen_action: str | None = None
    mood: str | None = None
    emotional_tone: str | None = None
    location: dict[str, Any] | None = None
    inventory: dict[str, int] | None = None
    state_deltas: dict[str, StateDelta] = Field(default_factory=dict)
    persona_factors: dict[str, Any] = Field(default_factory=dict)
    relationship_factors: dict[str, Any] = Field(default_factory=dict)
    world_factors: dict[str, Any] = Field(default_factory=dict)
    recorded_fields: list[str] = Field(default_factory=list)
    unavailable_fields: list[str] = Field(default_factory=list)
    source_references: list[dict[str, str]] = Field(default_factory=list)

    @model_validator(mode="after")
    def canonicalize_collections(self) -> "EventInternals":
        self.memory_influences = sorted(
            self.memory_influences,
            key=lambda item: (
                str(item.get("memory_id", "")),
                str(item.get("trace_id", "")),
            ),
        )
        self.candidate_actions = sorted(set(self.candidate_actions))
        self.state_deltas = {key: self.state_deltas[key] for key in sorted(self.state_deltas)}
        self.persona_factors = {
            key: self.persona_factors[key] for key in sorted(self.persona_factors)
        }
        self.relationship_factors = {
            key: self.relationship_factors[key] for key in sorted(self.relationship_factors)
        }
        self.world_factors = {key: self.world_factors[key] for key in sorted(self.world_factors)}
        self.recorded_fields = sorted(set(self.recorded_fields))
        self.unavailable_fields = sorted(set(self.unavailable_fields))
        self.source_references = sorted(
            self.source_references,
            key=lambda item: (item.get("source_type", ""), item.get("source_id", "")),
        )
        return self

    def present_payload(self) -> dict[str, Any]:
        """Return only evidence that was actually recorded or deterministically derived."""

        excluded = {"recorded_fields", "unavailable_fields"}
        payload = self.model_dump(mode="json", exclude_none=True, exclude=excluded)
        recorded = set(self.recorded_fields)
        return {
            key: value
            for key, value in payload.items()
            if value not in ([], {}) or key in recorded
        }


class EventOrderingKey(BaseModel):
    tick_number: int
    event_type_priority: int
    created_at: datetime
    source_type_priority: int
    source_id: str

    def as_tuple(self) -> tuple[int, int, datetime, int, str]:
        return (
            self.tick_number,
            self.event_type_priority,
            self.created_at,
            self.source_type_priority,
            self.source_id,
        )


class TimelineEvent(BaseModel):
    event_id: str
    run_id: UUID
    scenario_id: UUID
    tick_number: int = Field(ge=0)
    event_type: Literal[
        "world_context",
        "planning",
        "decision",
        "action",
        "communication",
        "consequence",
        "state_change",
        "system",
    ]
    event_subtype: str
    event_type_priority: int
    created_at: datetime
    source_type: Literal["message", "decision_log", "simulation_event", "state_snapshot"]
    source_id: UUID
    actor_agent_id: UUID | None = None
    actor_name: str | None = None
    target_agent_id: UUID | None = None
    target_name: str | None = None
    intent: str | None = None
    emotional_tone: str | None = None
    action: str | None = None
    normalized_content: str | None = None
    narration: str
    internals: EventInternals = Field(default_factory=EventInternals)
    ordering_key: EventOrderingKey


class TickScene(BaseModel):
    tick_number: int = Field(ge=0)
    events: list[TimelineEvent] = Field(default_factory=list)
    is_quiet: bool | None = None
    agent_ids_present: list[UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def derive_quiet_state(self) -> "TickScene":
        self.is_quiet = not self.events
        return self


class TrajectoryPoint(BaseModel):
    tick_number: int = Field(ge=0)
    value: float


class StateTrajectory(BaseModel):
    agent_id: UUID
    metric: Literal["hunger", "safety_need", "social_need", "energy", "stress"]
    points: list[TrajectoryPoint] = Field(default_factory=list)


class DigestBeat(BaseModel):
    beat_id: str
    beat_type: str
    beat_type_priority: int
    tick_number: int = Field(ge=0)
    text: str
    score: int = Field(ge=0)
    agent_id: UUID | None = None
    evidence_event_ids: list[str] = Field(default_factory=list)


class RunDigest(BaseModel):
    summary: str
    beats: list[DigestBeat]

    @model_validator(mode="after")
    def validate_shape(self) -> "RunDigest":
        if not 3 <= len(self.beats) <= 5:
            raise ValueError("digest must contain between three and five beats")
        return self


class RunTimeline(BaseModel):
    run: RunDescriptor
    agents: list[AgentIdentity] = Field(default_factory=list)
    scenes: list[TickScene]
    trajectories: list[StateTrajectory] = Field(default_factory=list)
    digest: RunDigest | None = None
    missing_field_summary: list[str] = Field(default_factory=list)
    contract_version: str = "1.0-foundation"
