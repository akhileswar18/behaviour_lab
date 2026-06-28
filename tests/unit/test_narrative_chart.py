from app.dashboard.components.narrative import build_trajectory_figure, internals_sections
from app.narrative.models import StateTrajectory, TrajectoryPoint
from tests.fixtures.narrative.run_factory import fixed_uuid


def test_trajectory_figure_uses_selected_metric_values_and_label() -> None:
    trajectory = StateTrajectory(
        agent_id=fixed_uuid(1),
        metric="social_need",
        points=[
            TrajectoryPoint(tick_number=1, value=0.2),
            TrajectoryPoint(tick_number=2, value=0.7),
        ],
    )

    figure = build_trajectory_figure(trajectory, active_tick=2)

    assert list(figure.data[0].x) == [1, 2]
    assert list(figure.data[0].y) == [0.2, 0.7]
    assert figure.data[0].name == "social_need"
    assert figure.layout.yaxis.title.text == "Social Need"


def test_internals_sections_supports_instances_created_before_hot_reload() -> None:
    class LegacyInternals:
        recorded_fields = ["inventory"]

        def model_dump(self, **_kwargs):
            return {
                "goal": None,
                "inventory": {},
                "rationale": "Recorded reason",
                "candidate_actions": [],
                "recorded_fields": ["inventory"],
                "unavailable_fields": ["candidate_actions", "risk"],
                "source_references": [],
            }

    sections = internals_sections(LegacyInternals())

    assert sections == [("Rationale", "Recorded reason"), ("Inventory", {})]
