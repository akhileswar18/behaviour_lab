import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { TimelineBar } from "../src/panels/TimelineBar";

const noop = () => undefined;
const base = {
  currentTick: 5,
  liveTickNumber: 5,
  mode: "live" as const,
  replayTicks: [],
  isLoading: false,
  isPlaying: false,
  playbackSpeed: 1 as const,
  followSelectedAgent: false,
  hasSelection: false,
  onLoadReplay: noop,
  onTogglePlayback: noop,
  onResumeLive: noop,
  onSetPlaybackSpeed: noop,
  onScrub: noop,
  onToggleFollowSelectedAgent: noop,
};

describe("TimelineBar markers and now feed", () => {
  it("renders a marker per event with an accessible label, plus the legend", () => {
    const html = renderToStaticMarkup(
      <TimelineBar
        {...base}
        markers={[
          { tick: 1, kind: "message", percent: 0 },
          { tick: 4, kind: "fallback", percent: 75 },
        ]}
      />,
    );
    expect(html).toContain('aria-label="t 1 message"');
    expect(html).toContain('aria-label="t 4 LLM fallback"');
    expect(html).toContain("left:75%");
    expect(html).toContain("top:1px");
    expect(html).toContain("top:34px");
    expect(html).toContain("resource change");
  });

  it("renders the now feed rows", () => {
    const html = renderToStaticMarkup(
      <TimelineBar {...base} feed={[{ tick: 5, actor: "Ava", text: "move · Hungry", tag: "llm" }]} />,
    );
    expect(html).toContain("t 5");
    expect(html).toContain("Ava");
    expect(html).toContain("move · Hungry");
    expect(html).toContain("llm");
  });

  it("says so when nothing happened this tick", () => {
    const html = renderToStaticMarkup(<TimelineBar {...base} feed={[]} />);
    expect(html).toContain("Nothing happened this tick.");
  });
});
