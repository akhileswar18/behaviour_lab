from __future__ import annotations

CONTEXT_RUN_KEY = "observatory_selected_run_id"
CONTEXT_SCENARIO_KEY = "observatory_selected_scenario_id"

PRIMARY_NAVIGATION = (
    ("Observatory home", None),
    ("Watch a run", "pages/run_narrative.py"),
)

SECONDARY_NAVIGATION = {
    "Understand agents": (
        ("Agent intelligence", "pages/agent_intelligence.py"),
        ("Agents", "pages/agents.py"),
        ("Goals and intentions", "pages/goals.py"),
        ("Memories", "pages/memories.py"),
    ),
    "Communication and social": (
        ("Communication", "pages/communication.py"),
        ("Relationships", "pages/relationships.py"),
        ("Social interaction", "pages/social_interaction.py"),
    ),
    "World and time": (
        ("Timeline", "pages/timeline.py"),
        ("World simulation", "pages/world_simulation.py"),
        ("Zones", "pages/zones.py"),
        ("Resources", "pages/resources.py"),
    ),
    "Experiments": (("Run comparison", "pages/comparison.py"),),
}

CONTEXT_AWARE_PAGES = {
    "pages/communication.py",
    "pages/relationships.py",
    "pages/social_interaction.py",
    "pages/timeline.py",
}
