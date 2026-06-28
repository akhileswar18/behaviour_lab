from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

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

BASE_TIME = datetime(2026, 1, 1, 12, 0, 0)


def fixed_uuid(value: int) -> UUID:
    return UUID(int=value)


@dataclass(frozen=True)
class NarrativeFixture:
    engine: object
    run_id: UUID
    scenario_id: UUID
    agent_ids: tuple[UUID, ...]
    start_tick: int = 1
    end_tick: int = 4
    silent_tick: int = 2


def _engine(database_url: str | None = None):
    url = database_url or "sqlite://"
    options = {"connect_args": {"check_same_thread": False}}
    if database_url is None:
        options["poolclass"] = StaticPool
    engine = create_engine(url, **options)
    SQLModel.metadata.create_all(engine)
    return engine


def build_persisted_run(
    *,
    agent_count: int = 3,
    dropout_after_tick: int | None = None,
    include_markers: bool = True,
    database_url: str | None = None,
) -> NarrativeFixture:
    engine = _engine(database_url)
    scenario_id = fixed_uuid(100)
    run_id = fixed_uuid(200)
    agent_ids = tuple(fixed_uuid(300 + index) for index in range(agent_count))
    goal_ids: dict[UUID, UUID] = {}
    intention_ids: dict[UUID, UUID] = {}

    with Session(engine) as session:
        session.add(
            Scenario(
                id=scenario_id,
                name="Narrative fixture",
                description="Deterministic persisted run for narrative tests",
                status="paused",
                created_at=BASE_TIME - timedelta(minutes=1),
                updated_at=BASE_TIME + timedelta(minutes=2),
            )
        )
        zone = Zone(
            id=fixed_uuid(400),
            scenario_id=scenario_id,
            name="Commons",
            zone_type="commons",
            created_at=BASE_TIME - timedelta(minutes=1),
        )
        session.add(zone)

        for index, agent_id in enumerate(agent_ids):
            persona_id = fixed_uuid(500 + index)
            session.add(
                PersonaProfile(
                    id=persona_id,
                    label=f"persona-{index + 1}",
                    communication_style="assertive" if index == 0 else "neutral",
                    created_at=BASE_TIME - timedelta(minutes=1),
                )
            )
            session.add(
                Agent(
                    id=agent_id,
                    scenario_id=scenario_id,
                    persona_profile_id=persona_id,
                    name=("Ari", "Ben", "Cy")[index] if index < 3 else f"Agent {index + 1}",
                    created_at=BASE_TIME - timedelta(minutes=1),
                )
            )

            goal_id = fixed_uuid(600 + index)
            intention_id = fixed_uuid(700 + index)
            goal_ids[agent_id] = goal_id
            intention_ids[agent_id] = intention_id
            session.add(
                Goal(
                    id=goal_id,
                    scenario_id=scenario_id,
                    agent_id=agent_id,
                    goal_type="stay_safe",
                    status="active",
                    created_at=BASE_TIME,
                    updated_at=BASE_TIME + timedelta(seconds=40),
                )
            )
            session.add(
                Intention(
                    id=intention_id,
                    scenario_id=scenario_id,
                    agent_id=agent_id,
                    goal_id=goal_id,
                    current_action_type="observe",
                    rationale="Monitor the group",
                    started_at=BASE_TIME,
                    updated_at=BASE_TIME + timedelta(seconds=40),
                )
            )

            for tick in range(0, 5):
                if dropout_after_tick is not None and index == agent_count - 1 and tick > dropout_after_tick:
                    continue
                mood = "alert" if index == 0 and tick >= 3 else "neutral"
                hunger = min(0.1 + tick * 0.05, 1.0)
                safety = 0.2 if tick < 3 else 0.85
                inventory = {"food": 1} if tick < 4 else {}
                session.add(
                    AgentStateSnapshot(
                        id=fixed_uuid(1_000 + index * 10 + tick),
                        agent_id=agent_id,
                        tick_number=tick,
                        mood=mood,
                        active_goals=["stay_safe"],
                        hunger=hunger,
                        safety_need=safety,
                        social_need=0.2 + tick * 0.03,
                        zone_id=zone.id,
                        tile_x=index + tick,
                        tile_y=index,
                        inventory=inventory,
                        created_at=BASE_TIME + timedelta(seconds=tick * 10 + index),
                    )
                )

        session.add(
            RunMetadata(
                id=run_id,
                scenario_id=scenario_id,
                run_kind="direct_run",
                variant_name="fixture",
                policy_mode="deterministic",
                ticks_requested=4,
                created_at=BASE_TIME,
                started_at=BASE_TIME,
                ended_at=BASE_TIME + timedelta(seconds=50),
            )
        )

        if include_markers:
            session.add(
                SimulationEvent(
                    id=fixed_uuid(2_000),
                    scenario_id=scenario_id,
                    tick_number=1,
                    event_type="system",
                    content="run_started:4_ticks",
                    payload={
                        "label": "simulation_run_started",
                        "start_tick": 1,
                        "ticks_requested": 4,
                        "run_metadata_id": str(run_id),
                    },
                    created_at=BASE_TIME + timedelta(seconds=1),
                )
            )

        for tick in range(1, 5):
            session.add(
                TickResult(
                    id=fixed_uuid(2_100 + tick),
                    scenario_id=scenario_id,
                    tick_number=tick,
                    status="completed",
                    processed_agents=agent_count,
                    created_at=BASE_TIME + timedelta(seconds=tick * 10 + 8),
                )
            )

        if agent_ids:
            first_agent = agent_ids[0]
            second_agent = agent_ids[1] if len(agent_ids) > 1 else None
            decision_id = fixed_uuid(3_000)
            message_id = fixed_uuid(3_100)
            same_time = BASE_TIME + timedelta(seconds=10)
            session.add(
                DecisionLog(
                    id=decision_id,
                    scenario_id=scenario_id,
                    agent_id=first_agent,
                    tick_number=1,
                    selected_action="warn",
                    rationale="The group should take shelter",
                    confidence=0.8,
                    persona_factors={"risk_tolerance": 0.4},
                    relationship_factors={},
                    world_event_factors={"zone": "Commons"},
                    decision_source="deterministic",
                    message_id=message_id,
                    created_at=same_time,
                )
            )
            session.add(
                Message(
                    id=message_id,
                    scenario_id=scenario_id,
                    tick_number=1,
                    sender_agent_id=first_agent,
                    receiver_agent_id=second_agent,
                    content="Ari warns: The group should take shelter",
                    intent="warn",
                    emotional_tone="urgent",
                    created_at=same_time,
                )
            )
            session.add(
                SimulationEvent(
                    id=fixed_uuid(3_200),
                    scenario_id=scenario_id,
                    tick_number=1,
                    event_type="world_event",
                    content="A storm approaches",
                    payload={"event_name": "storm", "urgency": 0.9},
                    created_at=same_time,
                )
            )
            session.add(
                SimulationEvent(
                    id=fixed_uuid(3_201),
                    scenario_id=scenario_id,
                    tick_number=1,
                    event_type="decision",
                    actor_agent_id=first_agent,
                    content="The group should take shelter",
                    payload={
                        "action": "warn",
                        "decision_id": str(decision_id),
                        "goal_id": str(goal_ids[first_agent]),
                        "intention_id": str(intention_ids[first_agent]),
                    },
                    created_at=same_time,
                )
            )
            session.add(
                SimulationEvent(
                    id=fixed_uuid(3_202),
                    scenario_id=scenario_id,
                    tick_number=1,
                    event_type="message",
                    actor_agent_id=first_agent,
                    target_agent_id=second_agent,
                    content="Ari warns: The group should take shelter",
                    payload={"message_id": str(message_id), "decision_log_id": str(decision_id)},
                    created_at=same_time,
                )
            )

            memory_id = fixed_uuid(3_300)
            session.add(
                Memory(
                    id=memory_id,
                    agent_id=first_agent,
                    source_event_id=fixed_uuid(3_200),
                    memory_type="observation",
                    content="The storm was approaching",
                    salience=0.9,
                    created_at=BASE_TIME + timedelta(seconds=5),
                )
            )
            session.add(
                MemoryRetrievalTrace(
                    id=fixed_uuid(3_301),
                    agent_id=first_agent,
                    tick_number=1,
                    decision_log_id=decision_id,
                    memory_id=memory_id,
                    relevance_score=0.8,
                    created_at=same_time,
                )
            )

            session.add(
                DecisionLog(
                    id=fixed_uuid(3_400),
                    scenario_id=scenario_id,
                    agent_id=first_agent,
                    tick_number=3,
                    selected_action="move",
                    rationale="Shelter is safer",
                    confidence=0.9,
                    decision_source="deterministic",
                    created_at=BASE_TIME + timedelta(seconds=30),
                )
            )
            session.add(
                SimulationEvent(
                    id=fixed_uuid(3_401),
                    scenario_id=scenario_id,
                    tick_number=3,
                    event_type="move",
                    actor_agent_id=first_agent,
                    content="Ari moved toward shelter",
                    payload={
                        "action": "move toward shelter",
                        "decision_id": str(fixed_uuid(3_400)),
                        "zone_id": str(zone.id),
                    },
                    created_at=BASE_TIME + timedelta(seconds=31),
                )
            )

        if include_markers:
            session.add(
                SimulationEvent(
                    id=fixed_uuid(4_000),
                    scenario_id=scenario_id,
                    tick_number=4,
                    event_type="system",
                    content="run_completed",
                    payload={
                        "label": "simulation_run_completed",
                        "start_tick": 1,
                        "end_tick": 4,
                        "run_metadata_id": str(run_id),
                    },
                    created_at=BASE_TIME + timedelta(seconds=51),
                )
            )

        session.commit()

    return NarrativeFixture(
        engine=engine,
        run_id=run_id,
        scenario_id=scenario_id,
        agent_ids=agent_ids,
    )
