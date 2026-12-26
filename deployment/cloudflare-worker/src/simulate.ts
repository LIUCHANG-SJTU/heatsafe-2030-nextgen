import type { Grid } from "./contracts";

export interface SimulateInput {
  hazard?: number;
  exposure?: number;
  vulnerability?: number;
  adaptive?: number;
  elderly?: number;
  children?: number;
  working?: number;
  limit?: number;
}

const finiteNonNeg = (v: unknown, fallback: number): number =>
  typeof v === "number" && Number.isFinite(v) && v >= 0 ? v : fallback;

function quantile(sorted: number[], q: number): number {
  if (!sorted.length) return 0;
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return lo === hi ? sorted[lo] : sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

function avgRanks(values: number[]): number[] {
  const idx = values.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
  const ranks = new Array<number>(values.length);
  let i = 0;
  while (i < idx.length) {
    let j = i;
    while (j + 1 < idx.length && idx[j + 1].v === idx[i].v) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) ranks[idx[k].i] = avg;
    i = j + 1;
  }
  return ranks;
}

function spearman(xs: number[], ys: number[]): number {
  const n = xs.length;
  if (n < 2) return 1;
  const rx = avgRanks(xs);
  const ry = avgRanks(ys);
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

export function simulatePolicyWeights(grids: Grid[], raw: SimulateInput) {
  const land = grids.filter(
    (g) =>
      g.analysis_status === "ANALYZABLE_LAND" &&
      typeof g.hazard_score === "number" &&
      typeof g.exposure_score === "number" &&
      typeof g.vulnerability_score === "number" &&
      typeof g.adaptive_capacity_score === "number" &&
      typeof g.risk_score === "number",
  );

  const wH = finiteNonNeg(raw.hazard, 40);
  const wE = finiteNonNeg(raw.exposure, 25);
  const wV = finiteNonNeg(raw.vulnerability, 20);
  const wA = finiteNonNeg(raw.adaptive, 15);
  const wSum = wH + wE + wV + wA;
  if (wSum <= 0) throw new Error("Weights must sum to a positive value.");
  const nh = wH / wSum;
  const ne = wE / wSum;
  const nv = wV / wSum;
  const na = wA / wSum;

  const aE = finiteNonNeg(raw.elderly, 70);
  const aC = finiteNonNeg(raw.children, 30);
  const aW = finiteNonNeg(raw.working, 0);
  const aSum = aE + aC + aW || 1;
  const neAge = aE / aSum;
  const ncAge = aC / aSum;
  const nwAge = aW / aSum;

  const ageChanged =
    Math.abs(neAge - 0.7) > 1e-4 || Math.abs(ncAge - 0.3) > 1e-4 || Math.abs(nwAge - 0) > 1e-4;
  const simVuln = new Map<string, number>();
  if (ageChanged) {
    const raws = land.map((g) => {
      const e = Math.max(0, Number(g.elderly_share || 0));
      const c = Math.max(0, Number(g.child_share || 0));
      const w = Math.max(0, 1 - e - c);
      return {
        id: String(g.grid_id),
        raw: Number(g.population_total || 0) > 0 ? neAge * e + ncAge * c + nwAge * w : 0,
      };
    });
    const sorted = raws.map((r) => r.raw).sort((a, b) => a - b);
    const p5 = quantile(sorted, 0.05);
    const p95 = quantile(sorted, 0.95);
    const span = p95 - p5;
    for (const r of raws) {
      simVuln.set(r.id, span <= 1e-12 ? 0.5 : Math.max(0, Math.min(1, (r.raw - p5) / span)));
    }
  }

  const baseOrder = [...land].sort((a, b) => Number(b.risk_score) - Number(a.risk_score));
  const baseRank = new Map<string, number>();
  baseOrder.forEach((g, i) => baseRank.set(String(g.grid_id), i + 1));
  const baseTop10 = new Set(baseOrder.slice(0, 10).map((g) => String(g.grid_id)));

  const scored = land.map((g) => {
    const id = String(g.grid_id);
    const v = simVuln.has(id) ? simVuln.get(id)! : Number(g.vulnerability_score);
    const ag = 1 - Number(g.adaptive_capacity_score);
    const simScore = 100 * (nh * Number(g.hazard_score) + ne * Number(g.exposure_score) + nv * v + na * ag);
    return {
      grid_id: id,
      baseline_score: Number(g.risk_score),
      simulated_score: Number(simScore.toFixed(3)),
      baseline_rank: baseRank.get(id) ?? 0,
      simulated_rank: 0,
      rank_shift: 0,
      population_total: Number(g.population_total || 0),
      lst_median_c: g.lst_median_c ?? null,
      green_fraction_land: g.green_fraction_land ?? null,
      elderly_share: g.elderly_share ?? null,
      child_share: g.child_share ?? null,
    };
  });

  scored.sort((a, b) => b.simulated_score - a.simulated_score);
  scored.forEach((row, i) => {
    row.simulated_rank = i + 1;
    row.rank_shift = row.baseline_rank - row.simulated_rank;
  });

  const limit = Math.max(1, Math.min(50, Math.floor(finiteNonNeg(raw.limit, 10))));
  const top10Overlap = scored.slice(0, 10).filter((r) => baseTop10.has(r.grid_id)).length;
  const highRiskPopBaseline = scored.filter((r) => r.baseline_score >= 70).reduce((s, r) => s + r.population_total, 0);
  const highRiskPopSim = scored.filter((r) => r.simulated_score >= 70).reduce((s, r) => s + r.population_total, 0);

  return {
    scope: "RELATIVE_SENSITIVITY_SIMULATION",
    canonical_baseline_frozen: true,
    weights_normalized: {
      hazard: Number(nh.toFixed(4)),
      exposure: Number(ne.toFixed(4)),
      vulnerability: Number(nv.toFixed(4)),
      adaptive: Number(na.toFixed(4)),
    },
    demographic_split_normalized: {
      elderly_65_plus: Number(neAge.toFixed(4)),
      children_0_14: Number(ncAge.toFixed(4)),
      working_age_15_64_proxy: Number(nwAge.toFixed(4)),
    },
    metrics: {
      analyzed_land_cells: scored.length,
      spearman_rho: Number(
        spearman(
          scored.map((r) => r.baseline_score),
          scored.map((r) => r.simulated_score),
        ).toFixed(4),
      ),
      top10_overlap: top10Overlap,
      high_risk_population_baseline: Math.round(highRiskPopBaseline),
      high_risk_population_simulated: Math.round(highRiskPopSim),
      high_risk_population_delta: Math.round(highRiskPopSim - highRiskPopBaseline),
    },
    top_cells: scored.slice(0, limit),
    caveat:
      "Sensitivity simulation over frozen component scores. Working-age share (15–64) uses residential WorldPop complement rather than daytime commuter inflow.",
  };
}
