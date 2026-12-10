import { describe, expect, it } from "vitest";

import { buildSelectedAgentView } from "../src/hooks/useSimulationState";
import type { AgentSnapshot, WorldSnapshot } from "../src/types/world";

function agent(overrides: Partial<AgentSnapshot> = {}): AgentSnapshot {
  return {
    agent_id: "ava",
    name: "Ava",
    zone_name: "Commons",
    position: { tile_x: 1, tile_y: 1 },
    mood: "curious",
    action: "move",
    needs: { hunger: 0.71, safety_need: 0.25, social_need: 0.3 },
    recent_decisions: [],
    desires: [
      { goal_type: "acquire_food", priority: 0.82 },
      { goal_type: "reduce_conflict", priority: 0.55 },
    ],
    intention: {
      action_type: "move",
      status: "active",
      rationale: "Head to Storage for food.",
      goal_type: "acquire_food",
      target_zone_name: "Storage",
    },
    last_decision: {
      tick_number: 142,
      action: "move",
      rationale: "Hunger outranks mediating.",
      confidence: 0.8,
      decision_source: "llm",
      parser_status: "valid",
      fallback_reason: null,
      latency_ms: 840,
      recalled_memories: [
        { memory_id: "m1", content: "Ben promised food", memory_type: "social", salience: 0.9, relevance_score: 0.91 },
        { memory_id: "m2", content: "Storage had 3 food", memory_type: "observation", salience: 0.6, relevance_score: 0.74 },
        { memory_id: "m3", content: "Cyra helped me", memory_type: "social", salience: 0.5, relevance_score: 0.52 },
        { memory_id: "m4", content: "Fourth memory", memory_type: "social", salience: 0.4, relevance_score: 0.3 },
      ],
    },
    relationships: [
      { target_agent_id: "ben", target_name: "Ben", trust: 0.24, affinity: 0.3, stance: "allied", last_updated_tick: 141 },
      { target_agent_id: "cyra", target_name: "Cyra", trust: -0.4, affinity: -0.1, stance: "wary", last_updated_tick: 140 },
    ],
    ...overrides,
  };
}

function snapshot(item: AgentSnapshot): WorldSnapshot {
  return {
    schema_version: "1.0",
    type: "tick_update",
    scenario_id: "s",
    tick_number: 142,
    sim_time: "",
    time_of_day: "day",
    agents: [item],
    conversations: [],
    world_events: [],
  };
}

describe("inspector view model", () => {
  it("maps desires with priority labels in server order", () => {
    const view = buildSelectedAgentView(snapshot(agent()), "ava")!;
    expect(view.desires).toEqual([
      { label: "acquire_food", priorityLabel: "0.82" },
      { label: "reduce_conflict", priorityLabel: "0.55" },
    ]);
  });

  it("describes the active intention with its target and goal", () => {
    const view = buildSelectedAgentView(snapshot(agent()), "ava")!;
    expect(view.intention).toEqual({
      action: "move",
      target: "Storage",
      goal: "acquire_food",
      rationale: "Head to Storage for food.",
    });
  });

  it("labels the last decision source, latency and keeps the top 3 memories", () => {
    const view = buildSelectedAgentView(snapshot(agent()), "ava")!;
    expect(view.lastDecision?.sourceLabel).toBe("llm · 840 ms");
    expect(view.lastDecision?.sourceKind).toBe("llm");
    expect(view.lastDecision?.tickNumber).toBe(142);
    expect(view.lastDecision?.rationale).toBe("Hunger outranks mediating.");
    expect(view.memories.map((m) => m.relevanceLabel)).toEqual(["0.91", "0.74", "0.52"]);
  });

  it("marks fallback decisions with their reason", () => {
    const item = agent();
    item.last_decision = {
      ...item.last_decision!,
      decision_source: "fallback_deterministic",
      fallback_reason: "timeout",
      latency_ms: null,
    };
    const view = buildSelectedAgentView(snapshot(item), "ava")!;
    expect(view.lastDecision?.sourceKind).toBe("fallback");
    expect(view.lastDecision?.sourceLabel).toBe("fallback · timeout");
  });

  it("builds signed trust bars clamped to -100..100", () => {
    const view = buildSelectedAgentView(snapshot(agent()), "ava")!;
    expect(view.trust).toEqual([
      { name: "Ben", value: 0.24, percent: 24, valueLabel: "+0.24", stance: "allied" },
      { name: "Cyra", value: -0.4, percent: -40, valueLabel: "-0.40", stance: "wary" },
    ]);
  });

  it("tolerates snapshots from older servers without cognition fields", () => {
    const view = buildSelectedAgentView(
      snapshot(agent({ desires: undefined, intention: undefined, last_decision: undefined, relationships: undefined })),
      "ava",
    )!;
    expect(view.desires).toEqual([]);
    expect(view.intention).toBeNull();
    expect(view.lastDecision).toBeNull();
    expect(view.memories).toEqual([]);
    expect(view.trust).toEqual([]);
  });
});
