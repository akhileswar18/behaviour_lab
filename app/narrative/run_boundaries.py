from __future__ import annotations

from uuid import UUID

from app.narrative.models import (
    AmbiguousRunBoundaryError,
    RunDescriptor,
    RunNotCompleteError,
    RunNotReplayableError,
)
from app.persistence.models import RunMetadata, SimulationEvent, TickResult


def _matches_run(event: SimulationEvent, run_id: UUID, label: str) -> bool:
    payload = event.payload or {}
    return payload.get("label") == label and payload.get("run_metadata_id") == str(run_id)


def _overlaps(run: RunMetadata, sibling: RunMetadata) -> bool:
    if sibling.id == run.id or run.ended_at is None or sibling.ended_at is None:
        return False
    return sibling.started_at < run.ended_at and sibling.ended_at > run.started_at


def resolve_run_descriptor(
    *,
    run: RunMetadata,
    scenario_name: str,
    events: list[SimulationEvent],
    tick_results: list[TickResult],
    sibling_runs: list[RunMetadata],
) -> RunDescriptor:
    if run.ended_at is None:
        raise RunNotCompleteError(f"Run {run.id} has not completed")

    started = sorted(
        (event for event in events if _matches_run(event, run.id, "simulation_run_started")),
        key=lambda event: (event.created_at, str(event.id)),
    )
    completed = sorted(
        (event for event in events if _matches_run(event, run.id, "simulation_run_completed")),
        key=lambda event: (event.created_at, str(event.id)),
    )

    if started and completed:
        start_tick = int((started[0].payload or {}).get("start_tick", started[0].tick_number))
        end_tick = int((completed[-1].payload or {}).get("end_tick", completed[-1].tick_number))
        boundary_source = "marker_events"
    else:
        if any(_overlaps(run, sibling) for sibling in sibling_runs):
            raise AmbiguousRunBoundaryError(
                f"Run {run.id} overlaps another run and has no complete marker pair"
            )
        matching_ticks = sorted(
            {
                row.tick_number
                for row in tick_results
                if run.started_at <= row.created_at <= run.ended_at and row.status == "completed"
            }
        )
        if not matching_ticks:
            raise RunNotReplayableError(f"Run {run.id} has no completed ticks")
        start_tick = matching_ticks[0]
        end_tick = matching_ticks[-1]
        boundary_source = "timestamp_fallback"

    if end_tick < start_tick:
        raise RunNotReplayableError(f"Run {run.id} has an invalid tick range")

    completed_ticks = {
        row.tick_number for row in tick_results if start_tick <= row.tick_number <= end_tick
    }
    if not completed_ticks:
        raise RunNotReplayableError(f"Run {run.id} has no persisted tick results")

    return RunDescriptor(
        run_id=run.id,
        scenario_id=run.scenario_id,
        scenario_name=scenario_name,
        run_kind=run.run_kind,
        variant_name=run.variant_name,
        policy_mode=run.policy_mode,
        started_at=run.started_at,
        ended_at=run.ended_at,
        start_tick=start_tick,
        end_tick=end_tick,
        ticks_requested=run.ticks_requested,
        ticks_completed=len(completed_ticks),
        boundary_source=boundary_source,
    )
