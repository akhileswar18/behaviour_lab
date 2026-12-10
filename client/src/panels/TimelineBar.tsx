import type { CSSProperties } from "react";

import type { PlaybackSpeed } from "../types/world";
import type { NowFeedRow, TimelineMarker, TimelineMarkerKind } from "./timelineEvents";

interface TimelineBarProps {
  currentTick: number;
  liveTickNumber: number;
  mode: "live" | "replay";
  replayTicks: number[];
  isLoading: boolean;
  isPlaying: boolean;
  playbackSpeed: PlaybackSpeed;
  followSelectedAgent: boolean;
  hasSelection: boolean;
  onLoadReplay: () => void;
  onTogglePlayback: () => void;
  onResumeLive: () => void;
  onSetPlaybackSpeed: (speed: PlaybackSpeed) => void;
  onScrub: (index: number) => void;
  onToggleFollowSelectedAgent: () => void;
  markers?: TimelineMarker[];
  feed?: NowFeedRow[];
}

const MARKER_LANE: Record<TimelineMarkerKind, number> = { message: 0, conflict: 1, resource: 2, fallback: 3 };
const LANE_HEIGHT = 11;

const MARKER_STYLE: Record<TimelineMarkerKind, { label: string; color: string; shape: "dot" | "square" | "diamond" | "ring" }> = {
  message: { label: "message", color: "#5B9DF5", shape: "dot" },
  conflict: { label: "conflict", color: "#F2734D", shape: "square" },
  resource: { label: "resource change", color: "#F5B544", shape: "diamond" },
  fallback: { label: "LLM fallback", color: "#C3CFDD", shape: "ring" },
};

const TAG_COLOR: Record<NowFeedRow["tag"], string> = {
  llm: "#7FE3D6",
  deterministic: "#9AABC0",
  fallback: "#F5C46A",
  message: "#8DBBF8",
};

function markerShape(kind: TimelineMarkerKind): CSSProperties {
  const { color, shape } = MARKER_STYLE[kind];
  const base: CSSProperties = { width: 9, height: 9, display: "inline-block", boxSizing: "border-box" };
  if (shape === "square") return { ...base, background: color, borderRadius: 2 };
  if (shape === "diamond") return { ...base, background: color, transform: "rotate(45deg)" };
  if (shape === "ring") return { ...base, border: `1.5px solid ${color}`, borderRadius: "50%", background: "#101b29" };
  return { ...base, background: color, borderRadius: "50%" };
}

const SPEED_OPTIONS: PlaybackSpeed[] = [1, 2, 5];

export function TimelineBar({
  currentTick,
  liveTickNumber,
  mode,
  replayTicks,
  isLoading,
  isPlaying,
  playbackSpeed,
  followSelectedAgent,
  hasSelection,
  onLoadReplay,
  onTogglePlayback,
  onResumeLive,
  onSetPlaybackSpeed,
  onScrub,
  onToggleFollowSelectedAgent,
  markers = [],
  feed,
}: TimelineBarProps) {
  const sliderValue = Math.max(
    0,
    replayTicks.findIndex((tick) => tick === currentTick),
  );

  return (
    <footer
      style={{
        padding: "12px 16px",
        borderTop: "1px solid #243041",
        background: "#101b29",
        display: "grid",
        gap: 10,
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 12,
          flexWrap: "wrap",
        }}
      >
        <div>
          <strong>{mode === "replay" ? "Replay timeline" : "Live timeline"}</strong>
          <div style={{ color: "#9fb3c8", fontSize: 13 }}>
            Current tick: {currentTick} | Live tick: {liveTickNumber}
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button type="button" onClick={onLoadReplay} disabled={isLoading || liveTickNumber < 1}>
            {isLoading ? "Loading..." : "Load Replay"}
          </button>
          <button type="button" onClick={onTogglePlayback} disabled={replayTicks.length === 0}>
            {isPlaying ? "Pause" : "Play"}
          </button>
          <button type="button" onClick={onResumeLive} disabled={mode === "live"}>
            Back To Live
          </button>
          <button
            type="button"
            onClick={onToggleFollowSelectedAgent}
            disabled={!hasSelection || replayTicks.length === 0}
          >
            {followSelectedAgent ? "Free Camera" : "Follow Selected"}
          </button>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 1fr) auto",
          gap: 12,
          alignItems: "center",
        }}
      >
        <div style={{ display: "grid", gap: 6 }}>
          <div aria-label="Event markers" style={{ position: "relative", height: LANE_HEIGHT * 4 }}>
            {markers.map((marker) => (
              <span
                key={`${marker.tick}-${marker.kind}`}
                aria-label={`t ${marker.tick} ${MARKER_STYLE[marker.kind].label}`}
                title={`t ${marker.tick} · ${MARKER_STYLE[marker.kind].label}`}
                style={{ position: "absolute", left: `${marker.percent}%`, top: 1 + MARKER_LANE[marker.kind] * LANE_HEIGHT, marginLeft: -4.5, ...markerShape(marker.kind) }}
              />
            ))}
          </div>
          <input
            aria-label="Replay tick scrubber"
            type="range"
            min={0}
            max={Math.max(replayTicks.length - 1, 0)}
            value={sliderValue}
            disabled={replayTicks.length === 0}
            onInput={(event) => onScrub(Number(event.currentTarget.value))}
          />
          <div style={{ color: "#9fb3c8", fontSize: 13 }}>
            {replayTicks.length === 0
              ? "Run ticks to unlock replay and scrubbing."
              : `Scrubbed tick: ${currentTick}`}
          </div>
        </div>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {SPEED_OPTIONS.map((speed) => (
            <button
              key={speed}
              type="button"
              onClick={() => onSetPlaybackSpeed(speed)}
              style={{
                fontWeight: playbackSpeed === speed ? 700 : 400,
              }}
            >
              {speed}x
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12, color: "#C3CFDD" }}>
        {(Object.keys(MARKER_STYLE) as TimelineMarkerKind[]).map((kind) => (
          <span key={kind} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span style={markerShape(kind)} />
            {MARKER_STYLE[kind].label}
          </span>
        ))}
      </div>

      {feed ? (
        <div aria-label="What happened this tick" style={{ display: "grid", fontSize: 13 }}>
          {feed.length === 0 ? (
            <div style={{ color: "#9fb3c8" }}>Nothing happened this tick.</div>
          ) : (
            feed.map((row, index) => (
              <div
                key={`${row.tick}-${row.actor}-${index}`}
                style={{
                  display: "grid",
                  gridTemplateColumns: "52px 70px minmax(0, 1fr) auto",
                  gap: 10,
                  padding: "6px 2px",
                  borderTop: "1px solid #1C2532",
                  alignItems: "center",
                }}
              >
                <span style={{ fontFamily: "'JetBrains Mono', monospace", color: "#9AABC0" }}>t {row.tick}</span>
                <span style={{ fontWeight: 600 }}>{row.actor}</span>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{row.text}</span>
                <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 11, color: TAG_COLOR[row.tag] }}>
                  {row.tag}
                </span>
              </div>
            ))
          )}
        </div>
      ) : null}
    </footer>
  );
}
