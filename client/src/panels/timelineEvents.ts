import type { AgentSnapshot, WorldSnapshot } from "../types/world";

export type TimelineMarkerKind = "message" | "conflict" | "resource" | "fallback";

export interface TimelineMarker {
  tick: number;
  kind: TimelineMarkerKind;
  percent: number;
}

export interface NowFeedRow {
  tick: number;
  actor: string;
  text: string;
  tag: "llm" | "deterministic" | "fallback" | "message";
}

const MARKER_ORDER: TimelineMarkerKind[] = ["message", "conflict", "resource", "fallback"];
const CONFLICT_EVENTS = new Set(["interruption"]);
const RESOURCE_EVENTS = new Set(["acquire", "consume", "resource_shortage"]);

function isFallback(agent: AgentSnapshot): boolean {
  const decision = agent.last_decision;
  return Boolean(decision && (decision.decision_source.startsWith("fallback") || decision.fallback_reason));
}

function kindsForTick(snapshot: WorldSnapshot): Set<TimelineMarkerKind> {
  const kinds = new Set<TimelineMarkerKind>();
  if (snapshot.conversations.length > 0) {
    kinds.add("message");
  }
  for (const event of snapshot.world_events) {
    if (CONFLICT_EVENTS.has(event.event_type)) {
      kinds.add("conflict");
    }
    if (RESOURCE_EVENTS.has(event.event_type)) {
      kinds.add("resource");
    }
  }
  const fallbackThisTick = snapshot.agents.some(
    (agent) => agent.last_decision?.tick_number === snapshot.tick_number && isFallback(agent),
  );
  if (fallbackThisTick) {
    kinds.add("fallback");
  }
  return kinds;
}

export function buildTimelineMarkers(snapshots: WorldSnapshot[]): TimelineMarker[] {
  if (snapshots.length === 0) {
    return [];
  }
  const first = snapshots[0].tick_number;
  const last = snapshots[snapshots.length - 1].tick_number;
  const span = Math.max(last - first, 1);
  const markers: TimelineMarker[] = [];
  for (const snapshot of snapshots) {
    const kinds = kindsForTick(snapshot);
    for (const kind of MARKER_ORDER) {
      if (kinds.has(kind)) {
        markers.push({ tick: snapshot.tick_number, kind, percent: ((snapshot.tick_number - first) / span) * 100 });
      }
    }
  }
  return markers;
}

export function buildNowFeed(snapshot: WorldSnapshot | null, limit = 4): NowFeedRow[] {
  if (!snapshot) {
    return [];
  }
  const namesById = new Map(snapshot.agents.map((agent) => [agent.agent_id, agent.name]));
  const rows: NowFeedRow[] = [];
  for (const agent of snapshot.agents) {
    const decision = agent.last_decision;
    if (!decision || decision.tick_number !== snapshot.tick_number) {
      continue;
    }
    rows.push({
      tick: snapshot.tick_number,
      actor: agent.name,
      text: decision.rationale ? `${decision.action} · ${decision.rationale}` : decision.action,
      tag: isFallback(agent) ? "fallback" : decision.decision_source === "llm" ? "llm" : "deterministic",
    });
  }
  for (const message of snapshot.conversations) {
    const target = message.target_agent_id ? namesById.get(message.target_agent_id) ?? message.target_agent_id : "all";
    rows.push({
      tick: snapshot.tick_number,
      actor: namesById.get(message.source_agent_id) ?? message.source_agent_id,
      text: `${message.intent} → ${target}: ${message.content}`,
      tag: "message",
    });
  }
  return rows.slice(0, limit);
}

export function appendSnapshot(history: WorldSnapshot[], snapshot: WorldSnapshot, cap = 500): WorldSnapshot[] {
  const withoutTick = history.filter((item) => item.tick_number !== snapshot.tick_number);
  const next = [...withoutTick, snapshot].sort((left, right) => left.tick_number - right.tick_number);
  return next.slice(Math.max(next.length - cap, 0));
}
