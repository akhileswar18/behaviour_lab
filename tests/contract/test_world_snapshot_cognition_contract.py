"""Contract: each agent in a tick snapshot carries the data the live inspector needs.

The inspector shows desires, the current intention, where the last decision came
from (and how long it took), the memories recalled for it, and trust toward others.
"""

from pathlib import Path

from fastapi.testclient import TestClient

DECISION_SOURCES = {"deterministic", "llm", "fallback", "hybrid"}


def _run_and_fetch_latest(client: TestClient, ticks: int = 3) -> dict:
    scenario_id = client.get("/scenarios").json()[0]["id"]
    run = client.post(f"/scenarios/{scenario_id}/run", json={"ticks": ticks})
    assert run.status_code == 200
    replay = client.get(f"/api/world/replay/1/{ticks}?scenario_id={scenario_id}")
    assert replay.status_code == 200
    return replay.json()["snapshots"][-1]


def test_snapshot_agents_expose_desires_sorted_by_priority(phase3_seeded_client: TestClient) -> None:
    snapshot = _run_and_fetch_latest(phase3_seeded_client)

    for agent in snapshot["agents"]:
        desires = agent["desires"]
        assert isinstance(desires, list)
        priorities = [item["priority"] for item in desires]
        assert priorities == sorted(priorities, reverse=True)
        for item in desires:
            assert isinstance(item["goal_type"], str)


def test_snapshot_agents_expose_last_decision_with_source_and_memories(
    phase3_seeded_client: TestClient,
) -> None:
    snapshot = _run_and_fetch_latest(phase3_seeded_client)

    for agent in snapshot["agents"]:
        decision = agent["last_decision"]
        assert decision is not None
        assert decision["tick_number"] <= snapshot["tick_number"]
        assert decision["action"] == agent["action"]
        assert decision["decision_source"] in DECISION_SOURCES
        assert isinstance(decision["parser_status"], str)
        assert "fallback_reason" in decision
        assert "latency_ms" in decision
        assert 0.0 <= decision["confidence"] <= 1.0
        for memory in decision["recalled_memories"]:
            assert isinstance(memory["content"], str)
            assert isinstance(memory["relevance_score"], float)
            assert isinstance(memory["salience"], float)


def test_snapshot_agents_expose_intention(phase3_seeded_client: TestClient) -> None:
    snapshot = _run_and_fetch_latest(phase3_seeded_client)

    agents_with_intention = [agent for agent in snapshot["agents"] if agent["intention"] is not None]
    assert agents_with_intention, "expected at least one agent with an active intention after a run"
    for agent in agents_with_intention:
        intention = agent["intention"]
        assert isinstance(intention["action_type"], str)
        assert isinstance(intention["status"], str)
        assert "target_zone_name" in intention
        assert "goal_type" in intention
        assert "rationale" in intention


def test_snapshot_agents_expose_relationships_to_every_other_agent(phase3_seeded_client: TestClient) -> None:
    snapshot = _run_and_fetch_latest(phase3_seeded_client)
    names = {agent["name"] for agent in snapshot["agents"]}

    for agent in snapshot["agents"]:
        relationships = agent["relationships"]
        targets = {item["target_name"] for item in relationships}
        assert targets == names - {agent["name"]}
        for item in relationships:
            assert -1.0 <= item["trust"] <= 1.0
            assert -1.0 <= item["affinity"] <= 1.0
            assert isinstance(item["stance"], str)
            assert isinstance(item["last_updated_tick"], int)


def test_snapshot_cognition_fields_are_deterministic_across_rebuilds(phase3_seeded_client: TestClient) -> None:
    scenario_id = phase3_seeded_client.get("/scenarios").json()[0]["id"]
    phase3_seeded_client.post(f"/scenarios/{scenario_id}/run", json={"ticks": 2})
    first = phase3_seeded_client.get(f"/api/world/replay/2/2?scenario_id={scenario_id}").json()["snapshots"][0]
    second = phase3_seeded_client.get(f"/api/world/replay/2/2?scenario_id={scenario_id}").json()["snapshots"][0]

    keys = ("desires", "intention", "last_decision", "relationships")
    for left, right in zip(first["agents"], second["agents"], strict=True):
        assert {key: left[key] for key in keys} == {key: right[key] for key in keys}


def test_client_world_types_declare_cognition_fields() -> None:
    content = Path("client/src/types/world.ts").read_text(encoding="utf-8")
    for name in (
        "interface DecisionDetail",
        "interface RecalledMemory",
        "interface IntentionSummary",
        "interface RelationshipSummary",
        "last_decision",
        "recalled_memories",
        "desires",
        "intention",
        "relationships",
    ):
        assert name in content, name
