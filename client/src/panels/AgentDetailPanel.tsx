import type { CSSProperties, ReactNode } from "react";

import type { DecisionSourceKind, SelectedAgentView } from "../hooks/useSimulationState";

interface AgentDetailPanelProps {
  detail: SelectedAgentView | null;
}

const MONO = "'JetBrains Mono', ui-monospace, monospace";
const MUTED = "#9AABC0";
const SOFT = "#C3CFDD";

const SOURCE_COLOR: Record<DecisionSourceKind, string> = {
  llm: "#7FE3D6",
  deterministic: MUTED,
  fallback: "#F5C46A",
};

const heading: CSSProperties = {
  margin: 0,
  fontSize: 11,
  letterSpacing: 1,
  textTransform: "uppercase",
  color: MUTED,
  fontWeight: 600,
};

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section style={{ display: "grid", gap: 8 }}>
      <h3 style={heading}>{title}</h3>
      {children}
    </section>
  );
}

function Empty({ children }: { children: ReactNode }) {
  return <div style={{ color: MUTED, fontSize: 12 }}>{children}</div>;
}

export function AgentDetailPanel({ detail }: AgentDetailPanelProps) {
  if (!detail) {
    return (
      <aside style={{ padding: 16, color: "#E6EDF5" }}>
        <strong style={{ fontSize: 20 }}>Agent Detail</strong>
        <p style={{ color: MUTED }}>Select an agent in the world to inspect current needs and decisions.</p>
      </aside>
    );
  }
  const { agent, lastDecision } = detail;

  return (
    <aside
      style={{
        padding: 16,
        display: "grid",
        alignContent: "start",
        gap: 16,
        background: "#121821",
        color: "#E6EDF5",
        borderLeft: "1px solid #222C3A",
        fontSize: 13,
        overflowY: "auto",
      }}
    >
      <header>
        <div style={{ fontSize: 18, fontWeight: 600 }}>{agent.name}</div>
        <div style={{ color: MUTED, fontSize: 12, marginTop: 2 }}>
          {agent.zone_name ?? "Unknown zone"} · {agent.mood} · {agent.action}
        </div>
      </header>

      <Section title="Needs">
        {detail.needs.map((need) => (
          <div
            key={need.label}
            style={{ display: "grid", gridTemplateColumns: "56px minmax(0, 1fr) 40px", gap: 10, alignItems: "center" }}
          >
            <span>{need.label}</span>
            <div style={{ height: 8, borderRadius: 999, background: "#1C2532" }}>
              <div
                style={{
                  width: `${need.percent}%`,
                  height: "100%",
                  borderRadius: 999,
                  background: need.color,
                  transition: "width 0.5s ease-out",
                }}
              />
            </div>
            <span style={{ fontFamily: MONO, color: SOFT, textAlign: "right" }}>{Math.round(need.percent)}%</span>
          </div>
        ))}
      </Section>

      <Section title="Desires">
        {detail.desires.length === 0 ? (
          <Empty>No active goals.</Empty>
        ) : (
          detail.desires.map((desire, index) => (
            <div key={desire.label} style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
              <span style={{ fontWeight: index === 0 ? 600 : 400, color: index === 0 ? "#E6EDF5" : SOFT }}>
                {desire.label}
              </span>
              <span style={{ fontFamily: MONO, fontSize: 11, color: MUTED }}>p {desire.priorityLabel}</span>
            </div>
          ))
        )}
      </Section>

      <Section title="Intention">
        {detail.intention ? (
          <div style={{ display: "grid", gap: 4 }}>
            <div style={{ fontFamily: MONO }}>
              {detail.intention.target
                ? `${detail.intention.action} → ${detail.intention.target}`
                : detail.intention.action}
            </div>
            {detail.intention.goal ? (
              <div style={{ color: MUTED, fontSize: 12 }}>for {detail.intention.goal}</div>
            ) : null}
          </div>
        ) : (
          <Empty>No active intention.</Empty>
        )}
      </Section>

      <section
        style={{
          border: "1px solid #2A3647",
          borderRadius: 10,
          padding: 12,
          display: "grid",
          gap: 6,
          background: "#0F141B",
        }}
      >
        {lastDecision ? (
          <>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "center" }}>
              <h3 style={heading}>Last decision · t {lastDecision.tickNumber}</h3>
              <span style={{ fontFamily: MONO, fontSize: 11, color: SOURCE_COLOR[lastDecision.sourceKind] }}>
                {lastDecision.sourceLabel}
              </span>
            </div>
            <div style={{ fontFamily: MONO, fontSize: 13 }}>{lastDecision.action}</div>
            <div style={{ color: SOFT, lineHeight: 1.45 }}>{lastDecision.rationale}</div>
          </>
        ) : (
          <>
            <h3 style={heading}>Last decision</h3>
            <Empty>No decision yet.</Empty>
          </>
        )}
      </section>

      <Section title="Memories used for this decision">
        {detail.memories.length === 0 ? (
          <Empty>No memories recalled.</Empty>
        ) : (
          detail.memories.map((memory, index) => (
            <div
              key={`${index}-${memory.content}`}
              style={{ display: "grid", gridTemplateColumns: "40px minmax(0, 1fr)", gap: 10 }}
            >
              <span style={{ fontFamily: MONO, fontSize: 12, color: index === 0 ? "#F5C46A" : MUTED }}>
                {memory.relevanceLabel}
              </span>
              <span style={{ lineHeight: 1.4 }}>{memory.content}</span>
            </div>
          ))
        )}
      </Section>

      <Section title={`Trust from ${agent.name}`}>
        {detail.trust.length === 0 ? (
          <Empty>No relationships yet.</Empty>
        ) : (
          detail.trust.map((row) => (
            <div
              key={row.name}
              title={row.stance}
              style={{ display: "grid", gridTemplateColumns: "48px minmax(0, 1fr) 48px", gap: 10, alignItems: "center" }}
            >
              <span>{row.name}</span>
              <div style={{ position: "relative", height: 8, borderRadius: 999, background: "#1C2532" }}>
                <div style={{ position: "absolute", left: "50%", top: -3, width: 1, height: 14, background: "#3A4A5E" }} />
                <div
                  style={{
                    position: "absolute",
                    height: "100%",
                    left: row.percent >= 0 ? "50%" : `${50 + row.percent / 2}%`,
                    width: `${Math.abs(row.percent) / 2}%`,
                    background: row.percent >= 0 ? "#5B9DF5" : "#F2734D",
                    borderRadius: 999,
                  }}
                />
              </div>
              <span style={{ fontFamily: MONO, color: SOFT, textAlign: "right" }}>{row.valueLabel}</span>
            </div>
          ))
        )}
      </Section>

      <Section title="Conversation">
        {detail.conversationFeed.length === 0 ? (
          <Empty>No live messages yet.</Empty>
        ) : (
          <div style={{ maxHeight: 170, overflowY: "auto", display: "grid", gap: 8, paddingRight: 4 }}>
            {detail.conversationFeed.map((entry, index) => (
              <div key={`${entry.tickNumber}-${entry.senderName}-${index}`}>
                <div style={{ color: MUTED, fontSize: 12 }}>
                  t {entry.tickNumber} · {entry.senderName}
                </div>
                <div>{entry.message}</div>
              </div>
            ))}
          </div>
        )}
      </Section>
    </aside>
  );
}
