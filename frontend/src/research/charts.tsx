// Phase 2.6 — lightweight SVG research charts. No chart library; full
// control over what is drawn. Downsampling preserves per-bin min/max so
// heat peaks and gaps stay visible, and the method is disclosed in the
// chart caption.
import { useMemo } from "react";

export interface SeriesPoint { t: number; v: number }

function preservePeaks(points: SeriesPoint[], targetBins: number): { bins: { t: number; lo: number; hi: number; missing: boolean }[]; binHours: number; nOriginal: number } {
  if (points.length === 0) return { bins: [], binHours: 0, nOriginal: 0 };
  const ts = points.map((p) => p.t);
  const t0 = Math.min(...ts);
  const t1 = Math.max(...ts);
  const span = Math.max(1, t1 - t0);
  const nBins = Math.min(targetBins, points.length);
  const binWidth = span / nBins;
  const bins: { t: number; lo: number; hi: number; missing: boolean }[] = [];
  let idx = 0;
  for (let b = 0; b < nBins; b++) {
    const cutoff = t0 + (b + 1) * binWidth;
    let lo = Infinity; let hi = -Infinity; let count = 0;
    while (idx < points.length && points[idx].t < cutoff) {
      lo = Math.min(lo, points[idx].v); hi = Math.max(hi, points[idx].v); count++; idx++;
    }
    bins.push({ t: t0 + (b + 0.5) * binWidth, lo, hi, missing: count === 0 });
  }
  const binHours = Math.round(binWidth / 3600);
  return { bins, binHours, nOriginal: points.length };
}

interface LineChartProps {
  series: { label: string; color: string; points: SeriesPoint[] }[];
  height?: number;
  unit: string;
  downsampleTo?: number;
  onHoverValue?: ((value: string) => void);
}

export function LineChart({ series, height = 220, unit, downsampleTo = 400 }: LineChartProps) {
  const prepared = useMemo(() => series.map((s) => ({ ...s, prep: preservePeaks(s.points, downsampleTo) })), [series, downsampleTo]);
  const all = prepared.flatMap((s) => s.points.map((p) => p.v));
  if (!all.length) return <div className="research-chart-empty">no data</div>;
  const t0 = Math.min(...prepared.flatMap((s) => s.points.map((p) => p.t)));
  const t1 = Math.max(...prepared.flatMap((s) => s.points.map((p) => p.t)));
  const vMin = Math.min(...all) - 0.5;
  const vMax = Math.max(...all) + 0.5;
  const W = 900; const H = height; const padL = 34; const padB = 18;
  const x = (t: number) => padL + ((t - t0) / Math.max(1, t1 - t0)) * (W - padL - 8);
  const y = (v: number) => 8 + (1 - (v - vMin) / Math.max(0.1, vMax - vMin)) * (H - padB - 8);
  const binHours = prepared[0]?.prep.binHours ?? 1;
  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((f) => vMin + f * (vMax - vMin));
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`time series in ${unit}`} style={{ width: "100%", height: "auto" }}>
        {gridLines.map((v, i) => (
          <g key={i}>
            <line x1={padL} x2={W - 8} y1={y(v)} y2={y(v)} stroke="#26364a" strokeWidth={0.6} />
            <text x={4} y={y(v) + 3} fontSize={9} fill="#7d93ad">{v.toFixed(0)}</text>
          </g>
        ))}
        {prepared.map((s) => {
          const visible = s.prep.bins.filter((b) => !b.missing);
          if (!visible.length) return null;
          return (
            <g key={s.label}>
              {/* vertical lo-hi bars keep true extrema inside each bin */}
              {visible.map((b, i) => (
                <line key={i} x1={x(b.t)} x2={x(b.t)} y1={y(b.lo)} y2={y(b.hi)} stroke={s.color} strokeWidth={1.1} opacity={0.85} />
              ))}
            </g>
          );
        })}
        <line x1={padL} x2={W - 8} y1={H - padB} y2={H - padB} stroke="#3b4f68" />
      </svg>
      <figcaption className="research-caption">
        {prepared.map((s) => (
          <span key={s.label} className="research-legend"><i style={{ background: s.color }} />{s.label}</span>
        ))}
        <span className="research-caption-note">
          display bins ≈ {binHours} h (peaks/troughs preserved per bin; gaps shown as empty space — no interpolation); {prepared[0]?.prep.nOriginal ?? 0} raw points
        </span>
      </figcaption>
    </figure>
  );
}

interface BarsProps {
  groups: { label: string; bars: { label: string; color: string; value: number }[] }[];
  unit: string;
  height?: number;
  highlightLabels?: string[];
}

export function GroupedBars({ groups, unit, height = 200, highlightLabels = [] }: BarsProps) {
  const values = groups.flatMap((g) => g.bars.map((b) => b.value));
  if (!values.length) return <div className="research-chart-empty">no data</div>;
  const vMax = Math.max(...values.map(Math.abs)) * 1.15 || 1;
  const W = 900; const H = height; const padB = 30; const zeroY = H - padB - (H * 0.18);
  const scale = (v: number) => (H - padB) - (v / vMax) * (H - padB - 12);
  const groupW = (W - 40) / groups.length;
  const barW = Math.min(26, (groupW - 14) / Math.max(1, groups[0].bars.length));
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`bar chart in ${unit}`} style={{ width: "100%", height: "auto" }}>
        <line x1={10} x2={W - 10} y1={zeroY} y2={zeroY} stroke="#3b4f68" />
        {groups.map((g, gi) => (
          <g key={g.label}>
            {g.bars.map((b, bi) => {
              const bx = 20 + gi * groupW + 7 + bi * (barW + 3);
              const by = b.value >= 0 ? scale(b.value) : zeroY;
              const bh = Math.abs(scale(b.value) - zeroY);
              const highlighted = highlightLabels.includes(b.label);
              return (
                <g key={bi}>
                  <rect x={bx} y={by} width={barW} height={Math.max(1, bh)} fill={b.color} stroke={highlighted ? "#ffffff" : "none"} strokeWidth={highlighted ? 1 : 0} />
                  {Math.abs(b.value) > 0 && (
                    <text x={bx + barW / 2} y={b.value >= 0 ? by - 3 : by + bh + 9} fontSize={8} fill={highlighted ? "#ff9b6a" : "#7d93ad"} textAnchor="middle">{b.value.toFixed(2)}</text>
                  )}
                </g>
              );
            })}
            <text x={20 + gi * groupW + groupW / 2} y={H - 10} fontSize={10} fill="#a9bdd6" textAnchor="middle">{g.label}</text>
          </g>
        ))}
      </svg>
      <figcaption className="research-caption">
        {groups[0]?.bars.map((b) => (
          <span key={b.label} className="research-legend"><i style={{ background: b.color }} />{b.label}</span>
        ))}
        <span className="research-caption-note">unit: {unit}</span>
      </figcaption>
    </figure>
  );
}

export function CiBars({ items, unit }: { items: { label: string; point: number; lo: number; hi: number; containsZero: boolean }[]; unit: string }) {
  const lo = Math.min(...items.map((i) => i.lo), 0) - 0.05;
  const hi = Math.max(...items.map((i) => i.hi)) + 0.05;
  const W = 900; const H = 46 + items.length * 30;
  const x = (v: number) => 150 + ((v - lo) / (hi - lo)) * (W - 170);
  return (
    <figure className="research-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`confidence intervals in ${unit}`} style={{ width: "100%", height: "auto" }}>
        <line x1={x(0)} x2={x(0)} y1={6} y2={H - 10} stroke="#3b4f68" />
        <text x={x(0)} y={H} fontSize={9} fill="#7d93ad" textAnchor="middle">0</text>
        {items.map((item, i) => {
          const cy = 30 + i * 30;
          return (
            <g key={item.label}>
              <text x={8} y={cy + 3} fontSize={10} fill="#c9d8ea">{item.label}</text>
              <line x1={x(item.lo)} x2={x(item.hi)} y1={cy} y2={cy} stroke={item.containsZero ? "#e6a23c" : "#2fbf9b"} strokeWidth={2} />
              <circle cx={x(item.point)} cy={cy} r={3} fill="#e8eef5" />
              <text x={x(item.hi) + 6} y={cy + 3} fontSize={8.5} fill={item.containsZero ? "#e6a23c" : "#2fbf9b"}>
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
