from __future__ import annotations

from uuid import UUID

from sqlalchemy.engine import Engine

from app.narrative.digest import digest
from app.narrative.models import RunDescriptor, RunNotFoundError, RunTimeline
from app.narrative.read_repository import NarrativeReadRepository, query_only_session
from app.narrative.run_boundaries import resolve_run_descriptor
from app.narrative.timeline import assemble_run_timeline
from app.persistence.engine import get_engine


def get_run_timeline(run_id: UUID, *, engine: Engine | None = None) -> RunTimeline:
    effective_engine = engine or get_engine()
    with query_only_session(effective_engine) as session:
        repository = NarrativeReadRepository(session)
        run = repository.get_run(run_id)
        if run is None:
            raise RunNotFoundError(f"Run {run_id} was not found")
        scenario = repository.get_scenario(run.scenario_id)
        events = repository.list_scenario_events(run.scenario_id)
        tick_results = repository.list_tick_results(run.scenario_id)
        sibling_runs = repository.list_runs_for_scenario(run.scenario_id)
        descriptor = resolve_run_descriptor(
            run=run,
            scenario_name=scenario.name if scenario else str(run.scenario_id),
            events=events,
            tick_results=tick_results,
            sibling_runs=sibling_runs,
        )
        rows = repository.load_rows(
            descriptor.scenario_id,
            descriptor.start_tick,
            descriptor.end_tick,
        )
        timeline = assemble_run_timeline(descriptor, rows)
        timeline.digest = digest(timeline)
        return timeline


def list_replayable_runs(*, engine: Engine | None = None) -> list[RunDescriptor]:
    effective_engine = engine or get_engine()
    descriptors: list[RunDescriptor] = []
    with query_only_session(effective_engine) as session:
        repository = NarrativeReadRepository(session)
        from sqlmodel import select

        from app.persistence.models import RunMetadata

        runs = list(
            session.exec(
                select(RunMetadata)
                .where(RunMetadata.ended_at.is_not(None))
                .order_by(RunMetadata.ended_at.desc(), RunMetadata.id)
            )
        )
        for run in runs:
            scenario = repository.get_scenario(run.scenario_id)
            try:
                descriptor = resolve_run_descriptor(
                    run=run,
                    scenario_name=scenario.name if scenario else str(run.scenario_id),
                    events=repository.list_scenario_events(run.scenario_id),
                    tick_results=repository.list_tick_results(run.scenario_id),
                    sibling_runs=repository.list_runs_for_scenario(run.scenario_id),
                )
            except RuntimeError:
                continue
            descriptors.append(descriptor)
    descriptors.sort(key=lambda item: str(item.run_id))
    descriptors.sort(key=lambda item: item.ended_at, reverse=True)
    return descriptors
