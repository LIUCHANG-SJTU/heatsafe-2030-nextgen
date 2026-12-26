// Policy Weight Simulator & Demographic Sensitivity Engine.
// Operates strictly on the real frozen H / E / V / A component scores and
// (when provided on grid features) real WorldPop age-structure shares:
//   older adults (65+), children (0–14), and working-age adults (15–64,
//   the exact arithmetic complement 1 − elderly_share − child_share).
// All outputs are clearly framed as interactive sensitivity exploration —
// the canonical baseline score (40 / 25 / 20 / 15) remains immutable.
import type { DemoGridCollection, DemoGridFeature } from "../api/types";

export type PersonaKey = "balanced" | "seniors" | "children" | "commuters" | "urban";

export interface RiskWeights {
  hazard: number;
  exposure: number;
  vulnerability: number;
  adaptive: number;
}

export interface AgeWeights {
  elderly: number;
  children: number;
  working: number;
}

export interface PersonaPreset {
  key: PersonaKey;
  weights: RiskWeights;
  ageWeights: AgeWeights;
}

export const BASELINE_WEIGHTS: RiskWeights = { hazard: 40, exposure: 25, vulnerability: 20, adaptive: 15 };
export const BASELINE_AGE_WEIGHTS: AgeWeights = { elderly: 70, children: 30, working: 0 };

export const PERSONA_PRESETS: PersonaPreset[] = [
  { key: "balanced", weights: BASELINE_WEIGHTS, ageWeights: BASELINE_AGE_WEIGHTS },
  { key: "seniors", weights: { hazard: 28, exposure: 18, vulnerability: 36, adaptive: 18 }, ageWeights: { elderly: 80, children: 15, working: 5 } },
  { key: "children", weights: { hazard: 28, exposure: 18, vulnerability: 36, adaptive: 18 }, ageWeights: { elderly: 15, children: 75, working: 10 } },
  { key: "commuters", weights: { hazard: 42, exposure: 34, vulnerability: 12, adaptive: 12 }, ageWeights: { elderly: 15, children: 15, working: 70 } },
  { key: "urban", weights: { hazard: 34, exposure: 16, vulnerability: 14, adaptive: 36 }, ageWeights: { elderly: 45, children: 25, working: 30 } },
];

export interface SimulatedRow {
  grid_id: string;
  baselineScore: number;
  simScore: number;
  baselineRank: number;
  simRank: number;
  rankShift: number; // positive = moved up in priority
  population: number;
  lst: number | null;
  green: number | null;
  primaryDriver: "hazard" | "exposure" | "vulnerability" | "adaptive_capacity_deficit";
}

export interface SimulationResult {
  weightsNormalized: RiskWeights;
  ageWeightsNormalized: AgeWeights;
  hasAgeShares: boolean;
  isBaseline: boolean;
  byGridId: Map<string, SimulatedRow>;
  top10: SimulatedRow[];
  spearmanRho: number;
  top10Overlap: number;
  maxShift: { grid_id: string; shift: number } | null;
  highRiskPopBaseline: number;
  highRiskPopSim: number;
  meanRiskSim: number;
  /** Re-weighted GeoJSON copy for live MapLibre painting without mutating source data. */
  mapCollection: DemoGridCollection;
}

function normalizeFour(w: RiskWeights): RiskWeights {
  const sum = w.hazard + w.exposure + w.vulnerability + w.adaptive;
  if (sum <= 0) return { hazard: 0.4, exposure: 0.25, vulnerability: 0.2, adaptive: 0.15 };
  return {
    hazard: w.hazard / sum,
    exposure: w.exposure / sum,
    vulnerability: w.vulnerability / sum,
    adaptive: w.adaptive / sum,
  };
}

function normalizeThree(a: AgeWeights): AgeWeights {
  const sum = a.elderly + a.children + a.working;
  if (sum <= 0) return { elderly: 0.7, children: 0.3, working: 0 };
  return { elderly: a.elderly / sum, children: a.children / sum, working: a.working / sum };
}

function quantile(sorted: number[], q: number): number {
  if (!sorted.length) return 0;
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  if (lo === hi) return sorted[lo];
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

function averageRanks(values: number[]): number[] {
  const indexed = values.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
  const ranks = new Array<number>(values.length);
  let i = 0;
  while (i < indexed.length) {
    let j = i;
    while (j + 1 < indexed.length && indexed[j + 1].v === indexed[i].v) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) ranks[indexed[k].i] = avg;
    i = j + 1;
  }
  return ranks;
}

function spearman(xs: number[], ys: number[]): number {
  const n = xs.length;
  if (n < 2) return 1;
  const rx = averageRanks(xs);
  const ry = averageRanks(ys);
  const mx = rx.reduce((s, v) => s + v, 0) / n;
  const my = ry.reduce((s, v) => s + v, 0) / n;
  let num = 0;
  let dx = 0;
  let dy = 0;
  for (let i = 0; i < n; i++) {
    const a = rx[i] - mx;
    const b = ry[i] - my;
    num += a * b;
    dx += a * a;
    dy += b * b;
  }
  return dx > 0 && dy > 0 ? num / Math.sqrt(dx * dy) : 1;
}

export function isBaselineConfig(weights: RiskWeights, ageWeights: AgeWeights, hasAgeShares: boolean): boolean {
  const nw = normalizeFour(weights);
  const bw = normalizeFour(BASELINE_WEIGHTS);
  const macroSame =
    Math.abs(nw.hazard - bw.hazard) < 1e-4 &&
    Math.abs(nw.exposure - bw.exposure) < 1e-4 &&
    Math.abs(nw.vulnerability - bw.vulnerability) < 1e-4 &&
    Math.abs(nw.adaptive - bw.adaptive) < 1e-4;
  if (!hasAgeShares) return macroSame;
  const na = normalizeThree(ageWeights);
  const ba = normalizeThree(BASELINE_AGE_WEIGHTS);
  return (
    macroSame &&
    Math.abs(na.elderly - ba.elderly) < 1e-4 &&
    Math.abs(na.children - ba.children) < 1e-4 &&
    Math.abs(na.working - ba.working) < 1e-4
  );
}

export function simulateWeights(
  grids: DemoGridCollection,
  weights: RiskWeights,
  ageWeights: AgeWeights = BASELINE_AGE_WEIGHTS,
): SimulationResult {
  const land: DemoGridFeature[] = grids.features.filter(
    (f) =>
      f.properties.analysis_status === "ANALYZABLE_LAND" &&
      f.properties.hazard_score != null &&
      f.properties.exposure_score != null &&
      f.properties.vulnerability_score != null &&
      f.properties.adaptive_capacity_score != null &&
      f.properties.risk_score != null,
  );
  const nw = normalizeFour(weights);
  const na = normalizeThree(ageWeights);

  // Detect whether real per-grid age shares are available on the GeoJSON payload.
  const hasAgeShares =
    land.length > 0 &&
    land.every((f) => {
      const p = f.properties as unknown as Record<string, unknown>;
      return typeof p.elderly_share === "number" && typeof p.child_share === "number";
    });
  const baseline = isBaselineConfig(weights, ageWeights, hasAgeShares);

  // When age shares exist and user changes the demographic split, recompute
  // robust 5th–95th percentile normalized vulnerability (matching RISK_MODEL.md).
  let simVuln = new Map<string, number>();
  if (hasAgeShares && !baseline) {
    const ba = normalizeThree(BASELINE_AGE_WEIGHTS);
    const ageChanged =
      Math.abs(na.elderly - ba.elderly) > 1e-4 ||
      Math.abs(na.children - ba.children) > 1e-4 ||
      Math.abs(na.working - ba.working) > 1e-4;
    if (ageChanged) {
      const raws = land.map((f) => {
        const p = f.properties as unknown as Record<string, number>;
        const e = Math.max(0, p.elderly_share || 0);
        const c = Math.max(0, p.child_share || 0);
        const w = Math.max(0, 1 - e - c);
        return { id: f.properties.grid_id, raw: p.population_total > 0 ? na.elderly * e + na.children * c + na.working * w : 0 };
      });
      const sorted = raws.map((r) => r.raw).sort((a, b) => a - b);
      const p5 = quantile(sorted, 0.05);
      const p95 = quantile(sorted, 0.95);
      const span = p95 - p5;
      raws.forEach((r) => {
        simVuln.set(r.id, span <= 1e-12 ? 0.5 : Math.max(0, Math.min(1, (r.raw - p5) / span)));
      });
    }
  }

  // Baseline ordering
  const baseOrder = [...land].sort((a, b) => (b.properties.risk_score ?? 0) - (a.properties.risk_score ?? 0));
  const baseRankMap = new Map<string, number>();
  baseOrder.forEach((f, idx) => baseRankMap.set(f.properties.grid_id, idx + 1));

  // Simulated scores
  const rows: SimulatedRow[] = land.map((f) => {
    const p = f.properties;
    const h = p.hazard_score ?? 0;
    const e = p.exposure_score ?? 0;
    const v = simVuln.has(p.grid_id) ? simVuln.get(p.grid_id)! : (p.vulnerability_score ?? 0);
    const ag = 1 - (p.adaptive_capacity_score ?? 0);
    const ch = 100 * nw.hazard * h;
    const ce = 100 * nw.exposure * e;
    const cv = 100 * nw.vulnerability * v;
    const ca = 100 * nw.adaptive * ag;
    const simScore = baseline ? (p.risk_score ?? ch + ce + cv + ca) : ch + ce + cv + ca;
    const parts: Array<[SimulatedRow["primaryDriver"], number]> = [
      ["hazard", ch],
      ["exposure", ce],
      ["vulnerability", cv],
      ["adaptive_capacity_deficit", ca],
    ];
    parts.sort((a, b) => b[1] - a[1]);
    return {
      grid_id: p.grid_id,
      baselineScore: p.risk_score ?? 0,
      simScore,
      baselineRank: baseRankMap.get(p.grid_id) ?? 0,
      simRank: 0,
      rankShift: 0,
      population: p.population_total || 0,
      lst: p.lst_median_c,
      green: p.green_fraction_land,
      primaryDriver: parts[0][0],
    };
  });

  rows.sort((a, b) => b.simScore - a.simScore);
  const byGridId = new Map<string, SimulatedRow>();
  let maxShift: { grid_id: string; shift: number } | null = null;
  rows.forEach((r, idx) => {
    r.simRank = idx + 1;
    r.rankShift = r.baselineRank - r.simRank;
    byGridId.set(r.grid_id, r);
    if (!maxShift || Math.abs(r.rankShift) > Math.abs(maxShift.shift)) {
      maxShift = { grid_id: r.grid_id, shift: r.rankShift };
    }
  });

  const baseTop10 = new Set(baseOrder.slice(0, 10).map((f) => f.properties.grid_id));
  const top10 = rows.slice(0, 10);
  const top10Overlap = top10.filter((r) => baseTop10.has(r.grid_id)).length;
  const spearmanRho = spearman(
    rows.map((r) => r.baselineScore),
    rows.map((r) => r.simScore),
  );
  const highRiskPopBaseline = rows.filter((r) => r.baselineScore >= 70).reduce((s, r) => s + r.population, 0);
  const highRiskPopSim = rows.filter((r) => r.simScore >= 70).reduce((s, r) => s + r.population, 0);
  const meanRiskSim = rows.length ? rows.reduce((s, r) => s + r.simScore, 0) / rows.length : 0;

  // Build updated FeatureCollection so MapLibre reflects simulated scores cleanly
  const mapCollection: DemoGridCollection = baseline
    ? grids
    : {
        ...grids,
        features: grids.features.map((f) => {
          const sim = byGridId.get(f.properties.grid_id);
          if (!sim) return f;
          return {
            ...f,
            properties: {
              ...f.properties,
              risk_score: sim.simScore,
              primary_driver: sim.primaryDriver,
            },
          };
        }),
      };

  return {
    weightsNormalized: nw,
    ageWeightsNormalized: na,
    hasAgeShares,
    isBaseline: baseline,
    byGridId,
    top10,
    spearmanRho,
    top10Overlap,
    maxShift,
    highRiskPopBaseline,
    highRiskPopSim,
    meanRiskSim,
    mapCollection,
  };
}

/** Real OLS regression & Pearson r for LST vs Green Fraction across analyzable land cells. */
export interface StructureStats {
  points: Array<{
    grid_id: string;
    green: number;
    lst: number;
    risk: number;
    population: number;
  }>;
  slopePer10PctGreen: number;
  intercept: number;
  pearsonR: number;
  tiers: Array<{
    key: "low" | "mid" | "high";
    count: number;
    meanLst: number;
    meanRisk: number;
    population: number;
  }>;
}

export function computeStructureStats(grids: DemoGridCollection): StructureStats | null {
  const pts = grids.features
    .filter(
      (f) =>
        f.properties.analysis_status === "ANALYZABLE_LAND" &&
        typeof f.properties.green_fraction_land === "number" &&
        typeof f.properties.lst_median_c === "number" &&
        typeof f.properties.risk_score === "number",
    )
    .map((f) => ({
      grid_id: f.properties.grid_id,
      green: f.properties.green_fraction_land as number,
      lst: f.properties.lst_median_c as number,
      risk: f.properties.risk_score as number,
      population: f.properties.population_total || 0,
    }));
  if (pts.length < 3) return null;
  const mx = pts.reduce((s, p) => s + p.green, 0) / pts.length;
  const my = pts.reduce((s, p) => s + p.lst, 0) / pts.length;
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  for (const p of pts) {
    const dx = p.green - mx;
    const dy = p.lst - my;
    sxy += dx * dy;
    sxx += dx * dx;
    syy += dy * dy;
  }
  const slope = sxx > 0 ? sxy / sxx : 0;
  const intercept = my - slope * mx;
  const pearsonR = sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : 0;

  const group = (key: "low" | "mid" | "high", pred: (g: number) => boolean) => {
    const list = pts.filter((p) => pred(p.green));
    return {
      key,
      count: list.length,
      meanLst: list.length ? list.reduce((s, p) => s + p.lst, 0) / list.length : 0,
      meanRisk: list.length ? list.reduce((s, p) => s + p.risk, 0) / list.length : 0,
      population: list.reduce((s, p) => s + p.population, 0),
    };
  };

  return {
    points: pts,
    slopePer10PctGreen: slope * 0.1,
    intercept,
    pearsonR,
    tiers: [
      group("low", (g) => g < 0.2),
      group("mid", (g) => g >= 0.2 && g < 0.5),
      group("high", (g) => g >= 0.5),
    ],
  };
}
