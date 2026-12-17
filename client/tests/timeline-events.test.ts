import { describe, expect, it } from "vitest";

import { appendSnapshot, buildNowFeed, buildTimelineMarkers } from "../src/panels/timelineEvents";
import type { AgentSnapshot, WorldSnapshot } from "../src/types/world";

function agent(id: string, name: string, overrides: Partial<AgentSnapshot> = {}): AgentSnapshot {
  return {
    agent_id: id,
    name,
    position: null,
    mood: "calm",
    action: "observe",
    needs: { hunger: 0, safety_need: 0, social_need: 0 },
    recent_decisions: [],
    ...overrides,
  };
}

function snap(tick: number, extra: Partial<WorldSnapshot> = {}): WorldSnapshot {
  return {
    schema_version: "1.0",
    type: "tick_update",
    scenario_id: "s",
    tick_number: tick,
    sim_time: "",
    time_of_day: "day",
    agents: [],
    conversations: [],
    world_events: [],
    ...extra,
  };
}

const decision = (tick: number, source: string, fallback: string | null = null) => ({
  tick_number: tick,
  action: "move",
  rationale: "Hungry, heading to Storage.",
  confidence: 0.8,
  decision_source: source,
  parser_status: "valid",
  fallback_reason: fallback,
  latency_ms: null,
  recalled_memories: [],
});

describe("timeline markers", () => {
  it("emits one marker per kind per tick, positioned across the tick range", () => {
    const snapshots = [
      snap(1, { conversations: [{ source_agent_id: "a", target_agent_id: "b", intent: "propose", tone: "warm", content: "hi" }] }),
      snap(2, { world_events: [{ event_type: "resource_shortage", content: "food low" }, { event_type: "consume", content: "ate" }] }),
      snap(3, { world_events: [{ event_type: "interruption", content: "alarm" }] }),
      snap(5, { agents: [agent("a", "Ava", { last_decision: decision(5, "fallback_deterministic", "timeout") })] }),
    ];
    expect(buildTimelineMarkers(snapshots)).toEqual([
      { tick: 1, kind: "message", percent: 0 },
      { tick: 2, kind: "resource", percent: 25 },
      { tick: 3, kind: "conflict", percent: 50 },
      { tick: 5, kind: "fallback", percent: 100 },
    ]);
  });

  it("ignores fallback decisions made on an earlier tick", () => {
    const snapshots = [snap(4), snap(6, { agents: [agent("a", "Ava", { last_decision: decision(4, "fallback_deterministic") })] })];
    expect(buildTimelineMarkers(snapshots)).toEqual([]);
  });
});

describe("now feed", () => {
  it("lists this tick's decisions and messages with names and source", () => {
    const snapshot = snap(7, {
      agents: [
        agent("a", "Ava", { last_decision: decision(7, "llm") }),
        agent("b", "Ben", { last_decision: decision(6, "deterministic") }),
      ],
      conversations: [{ source_agent_id: "b", target_agent_id: "a", intent: "propose_trade", tone: "warm", content: "deal?" }],
    });
    expect(buildNowFeed(snapshot)).toEqual([
      { tick: 7, actor: "Ava", text: "move · Hungry, heading to Storage.", tag: "llm" },
      { tick: 7, actor: "Ben", text: "propose_trade → Ava: deal?", tag: "message" },
    ]);
  });

  it("returns an empty feed with no snapshot", () => {
    expect(buildNowFeed(null)).toEqual([]);
  });
});

describe("live history", () => {
  it("appends new ticks, replaces a repeated tick and caps length", () => {
    let history: WorldSnapshot[] = [];
    for (let tick = 1; tick <= 5; tick += 1) {
      history = appendSnapshot(history, snap(tick), 3);
    }
    expect(history.map((item) => item.tick_number)).toEqual([3, 4, 5]);
    const replaced = appendSnapshot(history, snap(5, { time_of_day: "night" }), 3);
    expect(replaced.map((item) => item.tick_number)).toEqual([3, 4, 5]);
    expect(replaced[2].time_of_day).toBe("night");
  });
});
