from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.persistence.models import (
    Agent,
    AgentStateSnapshot,
    DecisionLog,
    Goal,
    Intention,
    Memory,
    MemoryRetrievalTrace,
    Message,
    PersonaProfile,
    RunMetadata,
    Scenario,
    SimulationEvent,
    TickResult,
    Zone,
)


@contextmanager
def query_only_session(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    is_sqlite = connection.dialect.name == "sqlite"
    if is_sqlite:
        connection.exec_driver_sql("PRAGMA query_only = ON")
    session = Session(bind=connection, autoflush=False, expire_on_commit=False)
    raised = False
    try:
        yield session
    except BaseException:
        raised = True
        raise
    finally:
        mutated = bool(session.new or session.dirty or session.deleted)
        session.rollback()
        session.close()
        if is_sqlite:
            connection.exec_driver_sql("PRAGMA query_only = OFF")
        connection.close()
        if mutated and not raised:
            raise RuntimeError("Narrative query attempted to mutate persisted state")


@dataclass(frozen=True)
class NarrativeRows:
    agents: list[Agent]
    personas: list[PersonaProfile]
    states: list[AgentStateSnapshot]
    messages: list[Message]
    decisions: list[DecisionLog]
    events: list[SimulationEvent]
    zones: list[Zone]
    goals: list[Goal]
    intentions: list[Intention]
    memory_traces: list[MemoryRetrievalTrace]
    memories: list[Memory]


class NarrativeReadRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_run(self, run_id: UUID) -> RunMetadata | None:
        return self.session.get(RunMetadata, run_id)

    def get_scenario(self, scenario_id: UUID) -> Scenario | None:
        return self.session.get(Scenario, scenario_id)

    def list_runs_for_scenario(self, scenario_id: UUID) -> list[RunMetadata]:
        statement = (
            select(RunMetadata)
            .where(RunMetadata.scenario_id == scenario_id)
            .order_by(RunMetadata.started_at, RunMetadata.id)
        )
        return list(self.session.exec(statement))

    def list_scenario_events(self, scenario_id: UUID) -> list[SimulationEvent]:
        statement = (
            select(SimulationEvent)
            .where(SimulationEvent.scenario_id == scenario_id)
            .order_by(SimulationEvent.tick_number, SimulationEvent.created_at, SimulationEvent.id)
        )
        return list(self.session.exec(statement))

    def list_tick_results(self, scenario_id: UUID) -> list[TickResult]:
        statement = (
            select(TickResult)
            .where(TickResult.scenario_id == scenario_id)
            .order_by(TickResult.tick_number, TickResult.created_at, TickResult.id)
        )
        return list(self.session.exec(statement))

    def load_rows(self, scenario_id: UUID, start_tick: int, end_tick: int) -> NarrativeRows:
        agents = list(
            self.session.exec(
                select(Agent)
                .where(Agent.scenario_id == scenario_id)
                .order_by(Agent.name, Agent.id)
            )
        )
        agent_ids = [agent.id for agent in agents]
        persona_ids = [agent.persona_profile_id for agent in agents]
        personas = (
            list(
                self.session.exec(
                    select(PersonaProfile)
                    .where(PersonaProfile.id.in_(persona_ids))
                    .order_by(PersonaProfile.id)
                )
            )
            if persona_ids
            else []
        )
        states = (
            list(
                self.session.exec(
                    select(AgentStateSnapshot)
                    .where(AgentStateSnapshot.agent_id.in_(agent_ids))
                    .where(AgentStateSnapshot.tick_number <= end_tick)
                    .order_by(
                        AgentStateSnapshot.agent_id,
                        AgentStateSnapshot.tick_number,
                        AgentStateSnapshot.created_at,
                        AgentStateSnapshot.id,
                    )
                )
            )
            if agent_ids
            else []
        )

        def in_range(model):
            return (
                select(model)
                .where(model.scenario_id == scenario_id)
                .where(model.tick_number >= start_tick)
                .where(model.tick_number <= end_tick)
            )

        messages = list(
            self.session.exec(in_range(Message).order_by(Message.tick_number, Message.created_at, Message.id))
        )
        decisions = list(
            self.session.exec(
                in_range(DecisionLog).order_by(
                    DecisionLog.tick_number, DecisionLog.created_at, DecisionLog.id
                )
            )
        )
        events = list(
            self.session.exec(
                in_range(SimulationEvent).order_by(
                    SimulationEvent.tick_number, SimulationEvent.created_at, SimulationEvent.id
                )
            )
        )
        zones = list(
            self.session.exec(
                select(Zone).where(Zone.scenario_id == scenario_id).order_by(Zone.name, Zone.id)
            )
        )
        goals = list(
            self.session.exec(
                select(Goal).where(Goal.scenario_id == scenario_id).order_by(Goal.id)
            )
        )
        intentions = list(
            self.session.exec(
                select(Intention).where(Intention.scenario_id == scenario_id).order_by(Intention.id)
            )
        )
        decision_ids = [decision.id for decision in decisions]
        memory_traces = (
            list(
                self.session.exec(
                    select(MemoryRetrievalTrace)
                    .where(MemoryRetrievalTrace.decision_log_id.in_(decision_ids))
                    .order_by(MemoryRetrievalTrace.decision_log_id, MemoryRetrievalTrace.memory_id)
                )
            )
            if decision_ids
            else []
        )
        memory_ids = [trace.memory_id for trace in memory_traces]
        memories = (
            list(
                self.session.exec(
                    select(Memory).where(Memory.id.in_(memory_ids)).order_by(Memory.id)
                )
            )
            if memory_ids
            else []
        )
        return NarrativeRows(
            agents=agents,
            personas=personas,
            states=states,
            messages=messages,
            decisions=decisions,
            events=events,
            zones=zones,
            goals=goals,
            intentions=intentions,
            memory_traces=memory_traces,
            memories=memories,
        )
