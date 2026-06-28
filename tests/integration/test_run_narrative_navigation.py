from app.dashboard.navigation import (
    CONTEXT_RUN_KEY,
    CONTEXT_SCENARIO_KEY,
    PRIMARY_NAVIGATION,
    SECONDARY_NAVIGATION,
)


def test_navigation_manifest_groups_all_existing_drill_down_pages() -> None:
    assert PRIMARY_NAVIGATION == (
        ("Observatory home", None),
        ("Watch a run", "pages/run_narrative.py"),
    )
    assert list(SECONDARY_NAVIGATION) == [
        "Understand agents",
        "Communication and social",
        "World and time",
        "Experiments",
    ]
    paths = {
        path
        for items in SECONDARY_NAVIGATION.values()
        for _title, path in items
    }
    assert paths == {
        "pages/agent_intelligence.py",
        "pages/agents.py",
        "pages/communication.py",
        "pages/comparison.py",
        "pages/goals.py",
        "pages/memories.py",
        "pages/relationships.py",
        "pages/resources.py",
        "pages/social_interaction.py",
        "pages/timeline.py",
        "pages/world_simulation.py",
        "pages/zones.py",
    }


def test_selected_run_context_uses_stable_cross_page_keys() -> None:
    assert CONTEXT_RUN_KEY == "observatory_selected_run_id"
    assert CONTEXT_SCENARIO_KEY == "observatory_selected_scenario_id"
