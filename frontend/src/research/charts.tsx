// Theme-aware scientific SVG charts preserving exact conservation invariants:
//  * GroupedBars uses ONE value→y mapping: scale(0) IS the zero line; signed
//    metrics plot symmetrically around zero; null renders as N/A (never 0).
//  * timeBins groups points by REAL timestamps so multi-hour holes remain gaps,
//    conserving first/last valid timestamps, global extremes, and sample count.
import { useMemo } from "react";

export interface SeriesPoint {
  t: number;
  v: number;
}
type BarValue = number | null;

const HOUR = 3600;
const GAP_HOURS = 2;

export interface TimeBin {
  t0: number;
  t1: number;
  lo: number;
  hi: number;
  n: number;
  gapBefore: boolean;
}

export function timeBins(
  points: SeriesPoint[],
  targetBins: number,
): { bins: TimeBin[]; nOriginal: number; nFinite: number } {
  const finite = points
    .filter((p) => Number.isFinite(p.v))
    .slice()
    .sort((a, b) => a.t - b.t);
  if (finite.length === 0) return { bins: [], nOriginal: points.length, nFinite: 0 };
  const t0 = finite[0].t;
  const t1 = finite[finite.length - 1].t;
  const span = Math.max(HOUR, t1 - t0);
  const nBins = Math.max(1, Math.min(targetBins, finite.length));
  const width = span / nBins;
  const bins: TimeBin[] = [];
  let cursor = 0;
  let prevEnd = t0;
  for (let b = 0; b < nBins; b++) {
    const start = t0 + b * width;
    const end = b === nBins - 1 ? t1 + 1 : t0 + (b + 1) * width;
    let lo = Infinity;
    let hi = -Infinity;
    let n = 0;
    let first = Infinity;
    let last = -Infinity;
    while (cursor < finite.length && finite[cursor].t < end) {
      if (finite[cursor].t >= start) {
        lo = Math.min(lo, finite[cursor].v);
        hi = Math.max(hi, finite[cursor].v);
        first = Math.min(first, finite[cursor].t);
        last = Math.max(last, finite[cursor].t);
        n++;
      }
      cursor++;
    }
    if (n === 0) continue;
    const gapBefore = first - prevEnd > GAP_HOURS * HOUR;
    bins.push({ t0: first, t1: last, lo, hi, n, gapBefore });
    prevEnd = last;
  }
  return { bins, nOriginal: points.length, nFinite: finite.length };
}

export function assertSeriesConservation(points: SeriesPoint[], targetBins: number): string[] {
  const { bins, nFinite } = timeBins(points, targetBins);
  const errors: string[] = [];
  if (points.length === 0) return errors;
  const finite = points
    .filter((p) => Number.isFinite(p.v))
    .slice()
    .sort((a, b) => a.t - b.t);
  if (finite.length === 0) return errors;
  const first = finite[0];
  const last = finite[finite.length - 1];
  if (bins[0].t0 !== first.t) errors.push("first timestamp not at bin edge");
  if (bins[bins.length - 1].t1 !== last.t) errors.push("last timestamp not at bin edge");
  if (!bins.some((b) => b.lo <= first.v && first.v <= b.hi)) errors.push("first value lost");
  if (!bins.some((b) => b.lo <= last.v && last.v <= b.hi)) errors.push("last value lost");
  const gMax = Math.max(...finite.map((p) => p.v));
  const gMin = Math.min(...finite.map((p) => p.v));
  if (!bins.some((b) => b.hi === gMax)) errors.push("global max lost");
  if (!bins.some((b) => b.lo === gMin)) errors.push("global min lost");
  const total = bins.reduce((sum, b) => sum + b.n, 0);
  if (total !== nFinite) errors.push(`count conserved ${total} != ${nFinite}`);
  return errors;
}

interface LineChartProps {
  series: { label: string; color: string; points: SeriesPoint[] }[];
  height?: number;
  unit: string;
  downsampleTo?: number;
  formatTime?: (t: number) => string;
}

export function LineChart({ series, height = 240, unit, downsampleTo = 400, formatTime }: LineChartProps) {
  const prepared = useMemo(
    () => series.map((s) => ({ ...s, prep: timeBins(s.points, downsampleTo) })),
    [series, downsampleTo],
  );
  const all = prepared.flatMap((s) => s.points.map((p) => p.v)).filter(Number.isFinite);
  if (!all.length) return <div className="research-chart-empty">no data</div>;
  const t0 = Math.min(...prepared.flatMap((s) => s.points.map((p) => p.t)));
  const t1 = Math.max(...prepared.flatMap((s) => s.points.map((p) => p.t)));
  const vMin = Math.min(...all) - 0.5;
  const vMax = Math.max(...all) + 0.5;
  const W = 900;
  const H = height;
  const padL = 42;
  const padB = 34;
  const x = (t: number) => padL + ((t - t0) / Math.max(1, t1 - t0)) * (W - padL - 12);
  const y = (v: number) => 12 + (1 - (v - vMin) / Math.max(0.1, vMax - vMin)) * (H - padB - 12);
  const fmt =
    formatTime ??
    ((t: number) =>
      new Date(t * 1000).toLocaleString("zh-CN", {
        timeZone: "Asia/Shanghai",
        dateStyle: "short",
        timeStyle: "short",
      }));
  const ticks = Array.from({ length: 5 }, (_, i) => t0 + ((t1 - t0) * i) / 4);
  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((f) => vMin + f * (vMax - vMin));
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`time series in ${unit}`} style={{ width: "100%", height: "auto" }}>
        {gridLines.map((v, i) => (
          <g key={i}>
            <line x1={padL} x2={W - 12} y1={y(v)} y2={y(v)} stroke="var(--line)" strokeWidth={1} />
            <text x={padL - 8} y={y(v) + 4} fontSize={10.5} fill="var(--muted)" textAnchor="end">
              {v.toFixed(0)}
            </text>
          </g>
        ))}
        {prepared.map((s) => (
          <g key={s.label}>
            {s.prep.bins.map((b, i) => {
              const prev = i > 0 ? s.prep.bins[i - 1] : null;
              return (
                <g key={i}>
                  {b.gapBefore && prev && (
                    <rect
                      x={x(prev.t1)}
                      y={12}
                      width={Math.max(0, x(b.t0) - x(prev.t1))}
                      height={H - padB - 12}
                      fill="var(--heat)"
                      opacity={0.08}
                    />
                  )}
                  {!b.gapBefore && prev && (
                    <line
                      x1={x(prev.t1)}
                      x2={x(b.t0)}
                      y1={y((prev.lo + prev.hi) / 2)}
                      y2={y((b.lo + b.hi) / 2)}
                      stroke={s.color}
                      strokeWidth={1.6}
                      strokeLinecap="round"
                      opacity={0.92}
                    />
                  )}
                  <line
                    x1={x(b.t0)}
                    x2={x(b.t1)}
                    y1={y((b.lo + b.hi) / 2)}
                    y2={y((b.lo + b.hi) / 2)}
                    stroke={s.color}
                    strokeWidth={1.7}
                    strokeLinecap="round"
                  >
                    <title>{`${s.label}: ${fmt(b.t0)} – ${fmt(b.t1)} · ${b.lo.toFixed(1)}–${b.hi.toFixed(1)} °C (${b.n} h)`}</title>
                  </line>
                  {b.hi - b.lo > 0.05 && (
                    <line
                      x1={x(b.t0)}
                      x2={x(b.t0)}
                      y1={y(b.lo)}
                      y2={y(b.hi)}
                      stroke={s.color}
                      strokeWidth={1.4}
                      opacity={0.55}
                    >
                      <title>{`${s.label}: ${fmt(b.t0)} · ${b.lo.toFixed(1)}–${b.hi.toFixed(1)} °C`}</title>
                    </line>
                  )}
                </g>
              );
            })}
          </g>
        ))}
        {ticks.map((t, i) => (
          <text
            key={i}
            x={x(t)}
            y={H - 12}
            fontSize={10.5}
            fill="var(--muted)"
            textAnchor={i === 0 ? "start" : i === 4 ? "end" : "middle"}
          >
            {fmt(t)}
          </text>
        ))}
        <line x1={padL} x2={W - 12} y1={H - padB + 2} y2={H - padB + 2} stroke="var(--line-strong)" />
      </svg>
      <figcaption className="research-caption">
        {prepared.map((s) => (
          <span key={s.label} className="research-legend">
            <i style={{ background: s.color }} />
            {s.label}
          </span>
        ))}
        <span className="research-caption-note">
          gap &gt; {GAP_HOURS} h shaded (no interpolation) · {prepared[0]?.prep.nFinite ?? 0} / {prepared[0]?.prep.nOriginal ?? 0} valid
        </span>
      </figcaption>
    </figure>
  );
}

interface BarsProps {
  groups: { label: string; bars: { label: string; color: string; value: BarValue }[] }[];
  unit: string;
  height?: number;
  highlightLabels?: string[];
  decimals?: number;
}

export function GroupedBars({ groups, unit, height = 216, highlightLabels = [], decimals = 2 }: BarsProps) {
  const finiteValues = groups
    .flatMap((g) => g.bars.map((b) => b.value))
    .filter((v): v is number => v !== null && Number.isFinite(v));
  if (!finiteValues.length && !groups.some((g) => g.bars.some((b) => b.value === null))) {
    return <div className="research-chart-empty">no data</div>;
  }
  const vMax = Math.max(...finiteValues.map(Math.abs), 0.0001);
  const W = 900;
  const H = height;
  const padB = 30;
  const topPad = 12;
  const yTop = topPad;
  const yBottom = H - padB;
  const span = yBottom - yTop;
  const hasNegative = finiteValues.some((v) => v < -1e-12);
  const hasPositive = finiteValues.some((v) => v > 1e-12);
  const upShare = hasNegative && hasPositive ? 0.5 : hasNegative ? 0.1 : 0.9;
  const downShare = 1 - upShare;
  const zeroY = yBottom - span * downShare;
  const scale = (v: number): number =>
    v >= 0 ? zeroY - span * upShare * (v / vMax) : zeroY + span * downShare * (Math.abs(v) / vMax);
  const groupW = (W - 40) / Math.max(1, groups.length);
  const barW = Math.min(34, (groupW - 18) / Math.max(1, ...groups.map((g) => g.bars.length)));

  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`bar chart in ${unit}`} style={{ width: "100%", height: "auto" }}>
        <line x1={12} x2={W - 12} y1={zeroY} y2={zeroY} stroke="var(--line-strong)" strokeWidth={1.2} />
        {groups.map((g, gi) => (
          <g key={g.label || gi}>
            {g.bars.map((b, bi) => {
              const bx =
                20 +
                gi * groupW +
                (groupW - g.bars.length * (barW + 4) + 4) / 2 +
                bi * (barW + 4);
              if (b.value === null || !Number.isFinite(b.value)) {
                return (
                  <g key={bi}>
                    <text x={bx + barW / 2} y={zeroY - 6} fontSize={10} fill="var(--muted-dim)" textAnchor="middle">
                      N/A
                    </text>
                  </g>
                );
              }
              const yTopBar = scale(b.value);
              const barHeight = Math.abs(yTopBar - zeroY);
              const rectY = b.value >= 0 ? yTopBar : zeroY;
              const highlighted = highlightLabels.includes(b.label);
              return (
                <g key={bi}>
                  <rect
                    x={bx}
                    y={rectY}
                    width={barW}
                    height={Math.max(b.value === 0 ? 1 : 0.5, barHeight)}
                    rx={Math.min(4, barHeight / 2)}
                    fill={b.color}
                    stroke={highlighted ? "var(--ink)" : "none"}
                    strokeWidth={highlighted ? 1.2 : 0}
                  />
                  <text
                    x={bx + barW / 2}
                    y={b.value >= 0 ? rectY - 5 : rectY + barHeight + 12}
                    fontSize={10}
                    fontWeight={highlighted ? "700" : "500"}
                    fill={highlighted ? "var(--heat)" : "var(--muted)"}
                    textAnchor="middle"
                  >
                    {b.value.toFixed(decimals)}
                  </text>
                </g>
              );
            })}
            <text x={20 + gi * groupW + groupW / 2} y={H - 8} fontSize={11.5} fontWeight="600" fill="var(--ink)" textAnchor="middle">
              {g.label}
            </text>
          </g>
        ))}
      </svg>
      <figcaption className="research-caption">
        {groups[0]?.bars.map((b) => (
          <span key={b.label} className="research-legend">
            <i style={{ background: b.color }} />
            {b.label}
          </span>
        ))}
        <span className="research-caption-note">unit: {unit} · N/A = missing (never zero)</span>
      </figcaption>
    </figure>
  );
}

export function CiBars({
  items,
  unit,
}: {
  items: { label: string; point: number; lo: number; hi: number; containsZero: boolean }[];
  unit: string;
}) {
  const usable = items.filter((i) => Number.isFinite(i.point) && Number.isFinite(i.lo) && Number.isFinite(i.hi));
  if (!usable.length) return <div className="research-chart-empty">N/A — no interval data</div>;
  const lo = Math.min(...usable.map((i) => i.lo), 0) - 0.05;
  const hi = Math.max(...usable.map((i) => i.hi)) + 0.05;
  const W = 900;
  const H = 54 + usable.length * 34;
  const labelW = 165;
  const x = (v: number) => 165 + ((v - lo) / (hi - lo)) * (W - 165 - labelW);
  const axisTicks = [lo, 0, hi].filter((v, i, arr) => arr.findIndex((o) => Math.abs(o - v) < 1e-9) === i);
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`confidence intervals in ${unit}`} style={{ width: "100%", height: "auto" }}>
        <line x1={x(0)} x2={x(0)} y1={8} y2={H - 18} stroke="var(--line-strong)" strokeWidth={1.2} strokeDasharray="3 3" />
        {axisTicks.map((v, i) => (
          <text key={i} x={x(v)} y={H - 2} fontSize={10.5} fill="var(--muted)" textAnchor="middle">
            {v.toFixed(2)}
          </text>
        ))}
        {usable.map((item, i) => {
          const cy = 30 + i * 34;
          const labelRight = x(item.hi) + 10 + 140 <= W;
          return (
            <g key={item.label}>
              <text x={8} y={cy + 4} fontSize={11.5} fontWeight="500" fill="var(--ink)">
                {item.label}
              </text>
              <line
                x1={x(item.lo)}
                x2={x(item.hi)}
                y1={cy}
                y2={cy}
                stroke={item.containsZero ? "var(--warn)" : "var(--green)"}
                strokeWidth={3}
                strokeLinecap="round"
              />
              <circle cx={x(item.point)} cy={cy} r={4.5} fill="var(--surface)" stroke="var(--ink)" strokeWidth={2} />
              <text
                x={labelRight ? x(item.hi) + 10 : x(item.hi) - 10}
                y={cy + 4}
                fontSize={11}
                fontWeight="600"
                fill={item.containsZero ? "var(--warn-text)" : "var(--ok-soft-text)"}
                textAnchor={labelRight ? "start" : "end"}
              >
                [{item.lo.toFixed(2)}, {item.hi.toFixed(2)}]{item.containsZero ? " (includes 0)" : ""}
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption className="research-caption">
        <span className="research-caption-note">
          unit: {unit} · emerald excludes 0, ochre includes 0 · conditional on observed years
        </span>
      </figcaption>
    </figure>
  );
}
