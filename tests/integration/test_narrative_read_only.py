import pytest
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, func, select

from app.narrative.read_repository import query_only_session
from app.narrative.service import get_run_timeline
from app.persistence.models import Agent, DecisionLog, Message, SimulationEvent
from tests.fixtures.narrative.run_factory import build_persisted_run, fixed_uuid


def _fingerprint(engine) -> tuple:
    models = (Agent, DecisionLog, Message, SimulationEvent)
    with Session(engine) as session:
        return tuple(
            (model.__name__, session.exec(select(func.count()).select_from(model)).one())
            for model in models
        )


def test_full_reconstruction_does_not_change_persisted_rows() -> None:
    fixture = build_persisted_run()
    before = _fingerprint(fixture.engine)

    get_run_timeline(fixture.run_id, engine=fixture.engine)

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
