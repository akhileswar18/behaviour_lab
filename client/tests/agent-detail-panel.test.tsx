import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentDetailPanel } from "../src/panels/AgentDetailPanel";
import type { SelectedAgentView } from "../src/hooks/useSimulationState";

function buildDetail(): SelectedAgentView {
  return {
    agent: {
      agent_id: "cyra",
      name: "Cyra",
      zone_name: "Shelter",
      position: { tile_x: 4, tile_y: 8 },
      mood: "guarded",
      action: "avoid",
      needs: { hunger: 0.53, safety_need: 0.45, social_need: 0.12 },
      recent_decisions: [],
    },
    needs: [
      { label: "Hunger", percent: 53, color: "#F39C12" },
      { label: "Safety", percent: 45, color: "#F39C12" },
      { label: "Social", percent: 12, color: "#27AE60" },
    ],
    goalLabel: "maintain_context",
    goalPriorityLabel: "0.40",
    decisionLog: [
      { tickNumber: 11, action: "avoid", rationale: "Keep distance from nearby peers." },
      { tickNumber: 10, action: "avoid", rationale: "Room pressure still high." },
    ],
    conversationFeed: [
      { tickNumber: 11, senderName: "Cyra", message: "Keeping my distance for now." },
    ],
    desires: [{ label: "seek_safety", priorityLabel: "0.90" }],
    intention: { action: "move", target: "Shelter", goal: "seek_safety", rationale: "Get away from Ben." },
    lastDecision: {
      tickNumber: 11,
      action: "avoid",
      rationale: "Keep distance from nearby peers.",
      sourceKind: "fallback",
      sourceLabel: "fallback · timeout",
    },
    memories: [{ content: "Ben shouted at me", relevanceLabel: "0.91" }],
    trust: [{ name: "Ben", value: -0.3, percent: -30, valueLabel: "-0.30", stance: "wary" }],
  };
}

describe("AgentDetailPanel", () => {
  it("renders empty-state guidance when no agent is selected", () => {
    const html = renderToStaticMarkup(<AgentDetailPanel detail={null} />);
    expect(html).toContain("Agent Detail");
    expect(html).toContain("Select an agent in the world");
  });

  it("renders needs, desires, intention, last decision, memories, trust and conversation", () => {
    const html = renderToStaticMarkup(<AgentDetailPanel detail={buildDetail()} />);

    expect(html).toContain("Cyra");
    expect(html).toContain("Hunger");
    expect(html).toContain("width:53%");
    expect(html).toContain("seek_safety");
    expect(html).toContain("p 0.90");
    expect(html).toContain("move → Shelter");
    expect(html).toContain("Last decision · t 11");
    expect(html).toContain("fallback · timeout");
    expect(html).toContain("avoid");
    expect(html).toContain("Ben shouted at me");
    expect(html).toContain("-0.30");
    expect(html).toContain("Keeping my distance for now.");
  });

  it("shows empty states when the server sends no cognition data", () => {
    const detail = { ...buildDetail(), desires: [], intention: null, lastDecision: null, memories: [], trust: [] };
    const html = renderToStaticMarkup(<AgentDetailPanel detail={detail} />);
    expect(html).toContain("No active goals");
    expect(html).toContain("No decision yet");
  });
});

