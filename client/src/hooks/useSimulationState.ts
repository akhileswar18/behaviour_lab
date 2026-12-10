import { useCallback, useMemo, useState } from "react";

import type { AgentSnapshot, ConnectionAck, SocketMessage, WorldSnapshot } from "../types/world";
import { formatSpeechBubbleText, formatThoughtBubbleText } from "../game/ui/overlayText";

const RENDER_AGENT_SPRITE_KEYS = ["agent_1", "agent_2", "agent_3"] as const;
const MAX_DECISION_ROWS = 10;
const MAX_CONVERSATION_ROWS = 10;

export type RenderAgentSpriteKey = (typeof RENDER_AGENT_SPRITE_KEYS)[number];

export interface RenderAgentState {
  agent: AgentSnapshot;
  spriteKey: RenderAgentSpriteKey;
}

export interface NeedBarView {
  label: "Hunger" | "Safety" | "Social";
  percent: number;
  color: string;
}

export interface DecisionLogView {
  tickNumber: number;
  action: string;
  rationale: string;
}

export interface ConversationFeedView {
  tickNumber: number;
  senderName: string;
  message: string;
}

export interface DesireView {
  label: string;
  priorityLabel: string;
}

export interface IntentionView {
  action: string;
  target: string | null;
  goal: string | null;
  rationale: string;
}

export type DecisionSourceKind = "llm" | "deterministic" | "fallback";

export interface LastDecisionView {
  tickNumber: number;
  action: string;
  rationale: string;
  sourceKind: DecisionSourceKind;
  sourceLabel: string;
}

export interface MemoryView {
  content: string;
  relevanceLabel: string;
}

export interface TrustView {
  name: string;
  value: number;
  percent: number;
  valueLabel: string;
  stance: string;
}

export interface SelectedAgentView {
  agent: AgentSnapshot;
  needs: NeedBarView[];
  goalLabel: string;
  goalPriorityLabel: string;
  decisionLog: DecisionLogView[];
  conversationFeed: ConversationFeedView[];
  desires: DesireView[];
  intention: IntentionView | null;
  lastDecision: LastDecisionView | null;
  memories: MemoryView[];
  trust: TrustView[];
}

const MAX_MEMORY_ROWS = 3;

function signed(value: number): string {
  return `${value >= 0 ? "+" : "-"}${Math.abs(value).toFixed(2)}`;
}

function buildLastDecision(agent: AgentSnapshot): LastDecisionView | null {
  const decision = agent.last_decision;
  if (!decision) {
    return null;
  }
  const isFallback = decision.decision_source.startsWith("fallback") || Boolean(decision.fallback_reason);
  const sourceKind: DecisionSourceKind = isFallback
    ? "fallback"
    : decision.decision_source === "llm"
      ? "llm"
      : "deterministic";
  let sourceLabel: string = sourceKind;
  if (sourceKind === "fallback" && decision.fallback_reason) {
    sourceLabel = `fallback · ${decision.fallback_reason}`;
  } else if (sourceKind === "llm" && typeof decision.latency_ms === "number") {
    sourceLabel = `llm · ${decision.latency_ms} ms`;
  }
  return {
    tickNumber: decision.tick_number,
    action: decision.action,
    rationale: formatThoughtBubbleText(decision.rationale ?? ""),
    sourceKind,
    sourceLabel,
  };
}

function buildCognition(agent: AgentSnapshot) {
  const desires: DesireView[] = (agent.desires ?? []).map((goal) => ({
    label: goal.goal_type,
    priorityLabel: goal.priority.toFixed(2),
  }));
  const intention: IntentionView | null = agent.intention
    ? {
        action: agent.intention.action_type,
        target: agent.intention.target_zone_name ?? null,
        goal: agent.intention.goal_type ?? null,
        rationale: agent.intention.rationale,
      }
    : null;
  const memories: MemoryView[] = (agent.last_decision?.recalled_memories ?? [])
    .slice(0, MAX_MEMORY_ROWS)
    .map((memory) => ({ content: memory.content, relevanceLabel: memory.relevance_score.toFixed(2) }));
  const trust: TrustView[] = (agent.relationships ?? []).map((rel) => ({
    name: rel.target_name,
    value: rel.trust,
    percent: Math.round(Math.max(-1, Math.min(1, rel.trust)) * 100),
    valueLabel: signed(rel.trust),
    stance: rel.stance,
  }));
  return { desires, intention, lastDecision: buildLastDecision(agent), memories, trust };
}

function asPercent(value: number): number {
  const normalized = value <= 1 ? value * 100 : value;
  return Math.max(0, Math.min(100, normalized));
}

function needColor(percent: number): string {
  if (percent <= 30) {
    return "#27AE60";
  }
  if (percent <= 60) {
    return "#F39C12";
  }
  return "#E74C3C";
}

function buildNeeds(agent: AgentSnapshot): NeedBarView[] {
  const hunger = asPercent(agent.needs.hunger);
  const safety = asPercent(agent.needs.safety_need);
  const social = asPercent(agent.needs.social_need);
  return [
    { label: "Hunger", percent: hunger, color: needColor(hunger) },
    { label: "Safety", percent: safety, color: needColor(safety) },
    { label: "Social", percent: social, color: needColor(social) },
  ];
}

function normalizeAgentOverlay(agent: AgentSnapshot): AgentSnapshot {
  return {
    ...agent,
    speech: agent.speech ? { ...agent.speech, content: formatSpeechBubbleText(agent.speech.content ?? "") } : null,
    thought: agent.thought ? { ...agent.thought, content: formatThoughtBubbleText(agent.thought.content ?? "") } : null,
    recent_decisions: [...agent.recent_decisions]
      .sort((left, right) => right.tick_number - left.tick_number)
      .slice(0, MAX_DECISION_ROWS),
  };
}

export function buildOverlayContent(payload: {
  speech?: { content?: string | null } | null;
  thought?: { content?: string | null } | null;
}) {
  return {
    speech: formatSpeechBubbleText(payload.speech?.content ?? ""),
    thought: formatThoughtBubbleText(payload.thought?.content ?? ""),
  };
}

export function buildSelectedAgentView(
  snapshot: WorldSnapshot | null,
  selectedAgentId: string | null,
): SelectedAgentView | null {
  if (!snapshot || !selectedAgentId) {
    return null;
  }
  const agent = snapshot.agents.find((item) => item.agent_id === selectedAgentId);
  if (!agent) {
    return null;
  }
  const normalizedAgent = normalizeAgentOverlay(agent);
  const namesById = new Map(snapshot.agents.map((item) => [item.agent_id, item.name]));
  const conversationFeed = snapshot.conversations
    .filter(
      (conversation) =>
        conversation.source_agent_id === selectedAgentId ||
        conversation.target_agent_id === selectedAgentId,
    )
    .slice(-MAX_CONVERSATION_ROWS)
    .reverse()
    .map((conversation) => ({
      tickNumber: snapshot.tick_number,
      senderName: namesById.get(conversation.source_agent_id) ?? conversation.source_agent_id,
      message: formatSpeechBubbleText(conversation.content ?? ""),
    }));

  return {
    agent: normalizedAgent,
    needs: buildNeeds(normalizedAgent),
    goalLabel: normalizedAgent.goal?.goal_type ?? "No active goal",
    goalPriorityLabel: normalizedAgent.goal ? normalizedAgent.goal.priority.toFixed(2) : "N/A",
    decisionLog: normalizedAgent.recent_decisions.map((decision) => ({
      tickNumber: decision.tick_number,
      action: decision.action,
      rationale: formatThoughtBubbleText(decision.rationale ?? ""),
    })),
    conversationFeed,
    ...buildCognition(normalizedAgent),
  };
}

export function buildRenderAgentState(
  snapshot: WorldSnapshot | null,
  selectedAgentId: string | null,
): { renderAgents: RenderAgentState[]; selectedAgent: AgentSnapshot | null; selectedAgentView: SelectedAgentView | null } {
  if (!snapshot) {
    return { renderAgents: [], selectedAgent: null, selectedAgentView: null };
  }

  const orderedAgents = [...snapshot.agents].sort((left, right) =>
    left.agent_id.localeCompare(right.agent_id),
  );
  const renderAgents = orderedAgents.map((agent, index) => ({
    agent: normalizeAgentOverlay(agent),
    spriteKey: RENDER_AGENT_SPRITE_KEYS[index % RENDER_AGENT_SPRITE_KEYS.length],
  }));
  const selectedAgent =
    renderAgents.find((item) => item.agent.agent_id === selectedAgentId)?.agent ?? null;
  const selectedAgentView = buildSelectedAgentView(snapshot, selectedAgentId);

  return { renderAgents, selectedAgent, selectedAgentView };
}

export function useSimulationState() {
  const [ack, setAck] = useState<ConnectionAck | null>(null);
  const [snapshot, setSnapshot] = useState<WorldSnapshot | null>(null);
  const [previousSnapshot, setPreviousSnapshot] = useState<WorldSnapshot | null>(null);
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);

  const handleMessage = useCallback((message: SocketMessage) => {
    if (message.type === "connection_ack") {
      setAck(message);
      return;
    }
    setSnapshot((current) => {
      setPreviousSnapshot(current);
      return message;
    });
  }, []);

  const renderState = useMemo(
    () => buildRenderAgentState(snapshot, selectedAgentId),
    [selectedAgentId, snapshot],
  );

  return {
    ack,
    snapshot,
    previousSnapshot,
    renderAgents: renderState.renderAgents,
    selectedAgent: renderState.selectedAgent,
    selectedAgentView: renderState.selectedAgentView,
    selectedAgentId,
    setSelectedAgentId,
    handleMessage,
  };
}
