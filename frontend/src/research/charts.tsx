// Phase 2.6.1 — corrected SVG research charts.
//  * GroupedBars uses ONE value→y mapping: scale(0) IS the zero axis;
//    signed metrics (MBE, deltas) plot in the correct direction and
//    proportion. Null metrics render as N/A — never as a 0-height bar.
//  * preservePeaks chunks BY INDEX, so the first and last true points are
//    always included; per-bin min/max ranges are disclosed in the caption.
import { useMemo } from "react";

export interface SeriesPoint { t: number; v: number }
type BarValue = number | null; // null = MISSING/NOT_COMPUTED — never drawn as 0

const HOUR = 3600;
const GAP_HOURS = 2; // a gap longer than this between valid hours is a real hole

export interface TimeBin { t0: number; t1: number; lo: number; hi: number; n: number; gapBefore: boolean }

/** Time-aware bins. Points are grouped by their REAL timestamps into equal
 *  time windows, so a multi-hour hole stays an empty stretch on the axis
 *  instead of being glued to the next observation. The first and last valid
 *  timestamps are the bin edges, never a midpoint. */
export function timeBins(points: SeriesPoint[], targetBins: number): { bins: TimeBin[]; nOriginal: number; nFinite: number } {
  const finite = points.filter((p) => Number.isFinite(p.v)).slice().sort((a, b) => a.t - b.t);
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
    let lo = Infinity; let hi = -Infinity; let n = 0; let first = Infinity; let last = -Infinity;
    while (cursor < finite.length && finite[cursor].t < end) {
      if (finite[cursor].t >= start) {
        lo = Math.min(lo, finite[cursor].v); hi = Math.max(hi, finite[cursor].v);
        first = Math.min(first, finite[cursor].t); last = Math.max(last, finite[cursor].t);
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
  /** The binning must conserve the first and last VALID timestamps (as real
   *  bin edges, not midpoints), the global extremes, and the point count. */
  const { bins, nFinite } = timeBins(points, targetBins);
  const errors: string[] = [];
  if (points.length === 0) return errors;
  const finite = points.filter((p) => Number.isFinite(p.v)).slice().sort((a, b) => a.t - b.t);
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

export function LineChart({ series, height = 220, unit, downsampleTo = 400, formatTime }: LineChartProps) {
  const prepared = useMemo(() => series.map((s) => ({ ...s, prep: timeBins(s.points, downsampleTo) })), [series, downsampleTo]);
  const all = prepared.flatMap((s) => s.points.map((p) => p.v)).filter(Number.isFinite);
  if (!all.length) return <div className="research-chart-empty">no data</div>;
  const t0 = Math.min(...prepared.flatMap((s) => s.points.map((p) => p.t)));
  const t1 = Math.max(...prepared.flatMap((s) => s.points.map((p) => p.t)));
  const vMin = Math.min(...all) - 0.5;
  const vMax = Math.max(...all) + 0.5;
  const W = 900; const H = height; const padL = 34; const padB = 30;
  const x = (t: number) => padL + ((t - t0) / Math.max(1, t1 - t0)) * (W - padL - 8);
  const y = (v: number) => 8 + (1 - (v - vMin) / Math.max(0.1, vMax - vMin)) * (H - padB - 8);
  const fmt = formatTime ?? ((t: number) => new Date(t * 1000).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", dateStyle: "short", timeStyle: "short" }));
  const ticks = Array.from({ length: 5 }, (_, i) => t0 + ((t1 - t0) * i) / 4);
  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((f) => vMin + f * (vMax - vMin));
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`time series in ${unit}`} style={{ width: "100%", height: "auto" }}>
        {gridLines.map((v, i) => (
          <g key={i}>
            <line x1={padL} x2={W - 8} y1={y(v)} y2={y(v)} stroke="#d8e0e7" strokeWidth={0.6} />
            <text x={4} y={y(v) + 3} fontSize={9} fill="#657183">{v.toFixed(0)}</text>
          </g>
        ))}
        {prepared.map((s) => (
          <g key={s.label}>
            {s.prep.bins.map((b, i) => (
              <g key={i}>
                {b.gapBefore && (
                  <rect x={x(s.prep.bins[i - 1].t1)} y={8} width={Math.max(0, x(b.t0) - x(s.prep.bins[i - 1].t1))} height={H - padB - 8} fill="#ff8a4c" opacity={0.06} />
                )}
                <line x1={x(b.t0)} x2={x(b.t1)} y1={y((b.lo + b.hi) / 2)} y2={y((b.lo + b.hi) / 2)} stroke={s.color} strokeWidth={1.4}>
                  <title>{`${s.label}: ${fmt(b.t0)} – ${fmt(b.t1)} · range ${b.lo.toFixed(1)}–${b.hi.toFixed(1)} °C (${b.n} h)`}</title>
                </line>
                <line x1={x(b.t0)} x2={x(b.t0)} y1={y(b.lo)} y2={y(b.hi)} stroke={s.color} strokeWidth={1.1} opacity={0.85}>
                  <title>{`${s.label}: ${fmt(b.t0)} · ${b.lo.toFixed(1)}–${b.hi.toFixed(1)} °C`}</title>
                </line>
              </g>
            ))}
          </g>
        ))}
        {/* real time axis labels — the UTC/BJT toggle changes these */}
        {ticks.map((t, i) => (
          <text key={i} x={x(t)} y={H - 16} fontSize={9} fill="#657183" textAnchor={i === 0 ? "start" : i === 4 ? "end" : "middle"}>
            {fmt(t)}
          </text>
        ))}
        <line x1={padL} x2={W - 8} y1={H - padB + 2} y2={H - padB + 2} stroke="#8a97a5" />
      </svg>
      <figcaption className="research-caption">
        {prepared.map((s) => (
          <span key={s.label} className="research-legend"><i style={{ background: s.color }} />{s.label}</span>
        ))}
        <span className="research-caption-note">
          each mark spans its real time window (min–max); a tinted band marks a gap longer than {GAP_HOURS} h — no interpolation; {prepared[0]?.prep.nFinite ?? 0} valid of {prepared[0]?.prep.nOriginal ?? 0} points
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

export function GroupedBars({ groups, unit, height = 200, highlightLabels = [], decimals = 2 }: BarsProps) {
  const finiteValues = groups.flatMap((g) => g.bars.map((b) => b.value)).filter((v): v is number => v !== null && Number.isFinite(v));
  if (!finiteValues.length && !groups.some((g) => g.bars.some((b) => b.value === null))) {
    return <div className="research-chart-empty">no data</div>;
  }
  // ONE coordinate mapping: scale(0) IS the zero line. Negative values go
  // down, positive up, bar length ∝ |value|. Nulls never enter the scale.
  const vMax = Math.max(...finiteValues.map(Math.abs), 0.0001);
  const W = 900; const H = height; const padB = 30;
  const topPad = 12; const bottomPad = padB;
  const yTop = topPad; const yBottom = H - bottomPad;
  const span = yBottom - yTop;
  const hasNegative = finiteValues.some((v) => v < -1e-12);
  const hasPositive = finiteValues.some((v) => v > 1e-12);
  // vertical shares: upShare of the span is available above zero,
  // downShare below — so |v| = vMax always lands exactly on the plot edge
  const upShare = hasNegative && hasPositive ? 0.5 : hasNegative ? 0.1 : 0.9;
  const downShare = 1 - upShare;
  const zeroY = yBottom - span * downShare;
  const scale = (v: number): number => (
    v >= 0 ? zeroY - span * upShare * (v / vMax)
           : zeroY + span * downShare * (Math.abs(v) / vMax)
  );
  const groupW = (W - 40) / Math.max(1, groups.length);
  const barW = Math.min(26, (groupW - 14) / Math.max(1, ...groups.map((g) => g.bars.length)));
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`bar chart in ${unit}`} style={{ width: "100%", height: "auto" }}>
        <line x1={10} x2={W - 10} y1={zeroY} y2={zeroY} stroke="#8a97a5" />
        {groups.map((g, gi) => (
          <g key={g.label || gi}>
            {g.bars.map((b, bi) => {
              const bx = 20 + gi * groupW + 7 + bi * (barW + 3);
              if (b.value === null || !Number.isFinite(b.value)) {
                return (
                  <g key={bi}>
                    <text x={bx + barW / 2} y={zeroY - 4} fontSize={9} fill="#9aa4b1" textAnchor="middle">N/A</text>
                  </g>
                );
              }
              const yTopBar = scale(b.value);
              const barHeight = Math.abs(yTopBar - zeroY);
              const rectY = b.value >= 0 ? yTopBar : zeroY;
              const highlighted = highlightLabels.includes(b.label);
              return (
                <g key={bi}>
                  <rect x={bx} y={rectY} width={barW} height={Math.max(b.value === 0 ? 1 : 0.5, barHeight)} fill={b.color} stroke={highlighted ? "#ffffff" : "none"} strokeWidth={highlighted ? 1 : 0} />
                  <text x={bx + barW / 2} y={b.value >= 0 ? rectY - 3 : rectY + barHeight + 9} fontSize={8} fill={highlighted ? "#ff9b6a" : "#7d93ad"} textAnchor="middle">{b.value.toFixed(decimals)}</text>
                </g>
              );
            })}
            <text x={20 + gi * groupW + groupW / 2} y={H - 10} fontSize={10} fill="#33415c" textAnchor="middle">{g.label}</text>
          </g>
        ))}
      </svg>
      <figcaption className="research-caption">
        {groups[0]?.bars.map((b) => (
          <span key={b.label} className="research-legend"><i style={{ background: b.color }} />{b.label}</span>
        ))}
        <span className="research-caption-note">unit: {unit} · N/A = metric missing/not computed (never shown as zero)</span>
      </figcaption>
    </figure>
  );
}

export function CiBars({ items, unit }: { items: { label: string; point: number; lo: number; hi: number; containsZero: boolean }[]; unit: string }) {
  const usable = items.filter((i) => Number.isFinite(i.point) && Number.isFinite(i.lo) && Number.isFinite(i.hi));
  if (!usable.length) return <div className="research-chart-empty">N/A — no interval data</div>;
  const lo = Math.min(...usable.map((i) => i.lo), 0) - 0.05;
  const hi = Math.max(...usable.map((i) => i.hi)) + 0.05;
  const W = 900; const H = 46 + usable.length * 30;
  const labelW = 150; // reserved right margin so interval labels never clip
  const x = (v: number) => 150 + ((v - lo) / (hi - lo)) * (W - 150 - labelW);
  const axisTicks = [lo, 0, hi].filter((v, i, arr) => arr.findIndex(o => Math.abs(o - v) < 1e-9) === i);
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`confidence intervals in ${unit}`} style={{ width: "100%", height: "auto" }}>
        <line x1={x(0)} x2={x(0)} y1={6} y2={H - 10} stroke="#8a97a5" />
        {axisTicks.map((v, i) => (
          <text key={i} x={x(v)} y={H} fontSize={10} fill="#657183" textAnchor="middle">{v.toFixed(2)}</text>
        ))}
        {usable.map((item, i) => {
          const cy = 30 + i * 30;
          const labelRight = x(item.hi) + 6 + 130 <= W; // flip label inside if it would clip
          return (
            <g key={item.label}>
              <text x={8} y={cy + 3} fontSize={11} fill="#33415c">{item.label}</text>
              <line x1={x(item.lo)} x2={x(item.hi)} y1={cy} y2={cy} stroke={item.containsZero ? "#d29a35" : "#2e8764"} strokeWidth={2} />
              <circle cx={x(item.point)} cy={cy} r={3} fill="#0c192c" />
              <text
                x={labelRight ? x(item.hi) + 6 : x(item.hi) - 6}
                y={cy + 3}
                fontSize={11}
                fill={item.containsZero ? "#9a6b1f" : "#2e8764"}
                textAnchor={labelRight ? "start" : "end"}
              >
                [{item.lo.toFixed(2)}, {item.hi.toFixed(2)}]{item.containsZero ? " ⚠0" : ""}
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption className="research-caption"><span className="research-caption-note">unit: {unit} · green = interval excludes 0, amber = includes 0 · conditional on observed years, not a future-year guarantee</span></figcaption>
    </figure>
  );
}
