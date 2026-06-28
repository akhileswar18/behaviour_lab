import hashlib
import json

import pytest
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, func, select

from app.narrative.digest import digest
from app.narrative.narration import narrate
from app.narrative.read_repository import query_only_session
from app.narrative.service import get_run_timeline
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
from tests.fixtures.narrative.run_factory import build_persisted_run, fixed_uuid


def _fingerprint(engine) -> tuple:
    models = (
        Scenario,
        RunMetadata,
        Agent,
        PersonaProfile,
        Goal,
        Intention,
        AgentStateSnapshot,
        Message,
        DecisionLog,
        SimulationEvent,
        Memory,
        MemoryRetrievalTrace,
        TickResult,
        Zone,
    )
    with Session(engine) as session:
        fingerprints = []
        for model in models:
            rows = list(session.exec(select(model).order_by(model.id)))
            serialized = json.dumps(
                [row.model_dump(mode="json") for row in rows],
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
            fingerprints.append(
                (
                    model.__name__,
                    session.exec(select(func.count()).select_from(model)).one(),
                    hashlib.sha256(serialized).hexdigest(),
                )
            )
        return tuple(fingerprints)


def test_full_reconstruction_does_not_change_persisted_rows() -> None:
    fixture = build_persisted_run()
    before = _fingerprint(fixture.engine)

    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)
    for scene in timeline.scenes:
        for event in scene.events:
            assert narrate(event) == event.narration
            event.internals.present_payload()
    without_digest = timeline.model_copy(deep=True, update={"digest": None})
    assert digest(without_digest) == timeline.digest

    assert _fingerprint(fixture.engine) == before


def test_query_only_context_rejects_write_and_restores_connection() -> None:
    fixture = build_persisted_run()

    with pytest.raises((OperationalError, RuntimeError)):
        with query_only_session(fixture.engine) as session:
            session.add(
                Agent(
                    id=fixed_uuid(9_999),
                    scenario_id=fixture.scenario_id,
                    persona_profile_id=fixed_uuid(9_998),
                    name="Must not persist",
                )
            )
            session.flush()

    with Session(fixture.engine) as session:
        assert session.get(Agent, fixed_uuid(9_999)) is None
