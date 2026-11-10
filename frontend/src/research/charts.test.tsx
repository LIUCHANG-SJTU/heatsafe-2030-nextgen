// Phase 2.6.1 — chart numeric-correctness tests: signed-bar geometry,
// downsampling conservation, N/A for missing metrics, real UTC/BJT labels.
import { describe, expect, it, afterEach } from "vitest";
import { render, screen, cleanup } from "@testing-library/react";
import { GroupedBars, LineChart, assertSeriesConservation, timeBins } from "./charts";

afterEach(() => cleanup());

function barRects(container: HTMLElement): { y: number; height: number }[] {
  return [...container.querySelectorAll("svg rect")].map((r) => {
    const y = Number(r.getAttribute("y"));
    const height = Number(r.getAttribute("height"));
    return { y, height };
  });
}

describe("GroupedBars signed geometry", () => {
  it("[-2,-1,0,1,2]: direction, zero axis and proportional heights", () => {
    const groups = [{
      label: "g",
      bars: [-2, -1, 0, 1, 2].map((v, i) => ({ label: `b${i}`, color: "#123456", value: v })),
    }];
    const { container } = render(<GroupedBars groups={groups} unit="°C" />);
    const rects = barRects(container);
    expect(rects).toHaveLength(5);
    const svg = container.querySelector("svg")!;
    const viewBox = svg.getAttribute("viewBox")!.split(" ").map(Number);
    const H = viewBox[3];
    const span = H - 30 - 12;
    const zeroLineY = H - 30 - span * 0.5; // mixed signs → zero at middle
    const neg = rects.slice(0, 2);
    const zero = rects[2];
    const pos = rects.slice(3, 5);
    // negative bars hang DOWN from the zero line (top edge on the axis)
    for (const r of neg) expect(Math.abs(r.y - zeroLineY)).toBeLessThanOrEqual(1.5);
    // positive bars rise UP from the zero line (bottom edge on the axis)
    for (const r of pos) expect(Math.abs((r.y + r.height) - zeroLineY)).toBeLessThanOrEqual(1.5);
    // proportionality: |−2| bar twice |−1| bar (±small px)
    expect(neg[0].height).toBeGreaterThan(neg[1].height * 1.7);
    expect(pos[1].height).toBeGreaterThan(pos[0].height * 1.7);
    // zero bar is ~zero-height but exists
    expect(rects[2].height).toBeLessThanOrEqual(1.5);
  });

  it("all-negative data places zero near the top, not mid-chart", () => {
    const { container } = render(<GroupedBars groups={[{ label: "g", bars: [{ label: "a", color: "#000", value: -3 }] }]} unit="°C" />);
    const svg = container.querySelector("svg")!;
    const H = Number(svg.getAttribute("viewBox")!.split(" ")[3]);
    const r = barRects(container)[0];
    expect(r.y).toBeLessThan(H * 0.3); // zero axis in the top region
    expect(r.height).toBeGreaterThan(H * 0.5); // long downward bar
  });

  it("missing metric renders N/A text, not a zero-height fake bar", () => {
    render(<GroupedBars groups={[{ label: "g", bars: [
      { label: "A", color: "#000", value: 1.5 },
      { label: "C", color: "#111", value: null },
    ] }]} unit="°C" />);
    expect(screen.getByText("N/A")).toBeInTheDocument();
    const rects = barRects(screen.getByRole("img").parentElement as HTMLElement);
    expect(rects.filter((r) => r.height < 2)).toHaveLength(0); // no fake ~0 bars for missing
  });
});

describe("LineChart downsampling conservation", () => {
  it("keeps first, last, global max and min", () => {
    const points = Array.from({ length: 3000 }, (_, i) => ({
      t: 1700000000 + i * 3600,
      v: 20 + Math.sin(i / 10),
    }));
    points[1500] = { t: points[1500].t, v: 42 };   // spike
    points[2999] = { t: points[2999].t, v: 15 };   // explicit last point
    const errors = assertSeriesConservation(points, 400);
    expect(errors).toEqual([]);
  });

  it("single point and duplicate timestamps are conserved", () => {
    expect(assertSeriesConservation([{ t: 1, v: 5 }], 400)).toEqual([]);
    const dupes = [{ t: 1, v: 3 }, { t: 1, v: 4 }, { t: 2, v: 5 }];
    expect(assertSeriesConservation(dupes, 400)).toEqual([]);
  });

  it("a multi-hour hole is a real gap, not glued to the next point", () => {
    const base = Date.UTC(2025, 6, 1) / 1000;
    const points = [
      { t: base, v: 30 },
      { t: base + 3600, v: 31 },
      { t: base + 5 * 3600, v: 35 }, // 02:00, 03:00, 04:00 missing
    ];
    const { bins } = timeBins(points, 6);
    const gapBin = bins.find((b) => b.gapBefore);
    expect(gapBin).toBeTruthy();
    expect(gapBin!.t0).toBe(base + 5 * 3600); // resumes at the real timestamp
    expect(assertSeriesConservation(points, 6)).toEqual([]);
  });

  it("a 24-hour hole stays a gap and extremes keep their real time", () => {
    const base = Date.UTC(2025, 6, 1) / 1000;
    const points = [
      { t: base, v: 20 },
      { t: base + 3600, v: 42 },
      { t: base + 26 * 3600, v: 15 },
    ];
    const { bins } = timeBins(points, 30);
    expect(bins.some((b) => b.gapBefore)).toBe(true);
    const peak = bins.find((b) => b.hi === 42)!;
    expect(peak.t0).toBeLessThanOrEqual(base + 3600);
    expect(peak.t1).toBeGreaterThanOrEqual(base + 3600);
    expect(assertSeriesConservation(points, 30)).toEqual([]);
  });
});

describe("LineChart UTC/BJT axis labels", () => {
  const points = Array.from({ length: 48 }, (_, i) => ({
    t: Date.UTC(2025, 6, 27, 0, 0, 0) / 1000 + i * 3600,
    v: 30,
  }));

  it("UTC formatter prints Z-suffixed timestamps differing from BJT labels", () => {
    const utc = (t: number) => new Date(t * 1000).toISOString().slice(0, 16).replace("T", " ") + "Z";
    const bjt = (t: number) => new Date(t * 1000).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", dateStyle: "short", timeStyle: "short" });
    const t0 = points[0].t;
    // same instant: BJT is UTC+8 — labels must differ
    expect(bjt(t0)).not.toBe(utc(t0));
  });

  it("axis <text> nodes change when formatTime changes", () => {
    const mk = (fmt: (t: number) => string) => {
      const { container, unmount } = render(
        <LineChart series={[{ label: "s", color: "#000", points }]} unit="°C" formatTime={fmt} height={120} />);
      const labels = [...container.querySelectorAll("svg text")].map((n) => n.textContent ?? "");
      unmount();
      cleanup();
      return labels;
    };
    const utcLabels = mk((t) => new Date(t * 1000).toISOString().slice(11, 16) + "Z");
    const bjtLabels = mk((t) => new Date(t * 1000).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", hour12: false, hour: "2-digit", minute: "2-digit" }));
    expect(utcLabels.some((l) => l.endsWith("Z"))).toBe(true);
    expect(utcLabels).not.toEqual(bjtLabels);
  });
});
