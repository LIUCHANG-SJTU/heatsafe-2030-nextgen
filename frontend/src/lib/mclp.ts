// Exact Maximal Covering Location Problem (MCLP) for cooling-shelter placement.
// Compares naive GIS hotspot greedy selection against exact optimal coverage
// over real 250 m Hangzhou Xiaoshan grid cells.

export interface MclpCell {
  grid_id: string;
  row: number;
  col: number;
  demand: number; // e.g. risk-weighted elderly/vulnerable population
}

export interface MclpComparison {
  radiusCells: number;
  stationCount: number;
  totalDemand: number;
  greedySites: string[];
  greedyCovered: number;
  greedyPct: number;
  exactSites: string[];
  exactCovered: number;
  exactPct: number;
  gainDemand: number;
  gainPct: number;
  candidatesEvaluated: number;
}

function parseRowCol(gridId: string): [number, number] | null {
  const m = String(gridId).match(/R(\d+)-C(\d+)/i);
  if (!m) return null;
  return [Number(m[1]), Number(m[2])];
}

export function extractMclpCells(
  features: Array<{ grid_id: string; population_total?: number | null; risk_score?: number | null }>,
  simScores?: Map<string, number>,
): MclpCell[] {
  const out: MclpCell[] = [];
  for (const f of features) {
    const rc = parseRowCol(f.grid_id);
    if (!rc) continue;
    const pop = typeof f.population_total === "number" && Number.isFinite(f.population_total) ? Math.max(0, f.population_total) : 0;
    const score = simScores?.get(f.grid_id) ?? (typeof f.risk_score === "number" ? f.risk_score : 0);
    if (pop <= 0 || score <= 0) continue;
    out.push({
      grid_id: f.grid_id,
      row: rc[0],
      col: rc[1],
      demand: pop * (score / 100),
    });
  }
  return out;
}

/**
 * Solves k-facility MCLP over top candidate cells (radiusCells = 2 ≈ 500 m on 250 m grid).
 * Naive GIS baseline picks the top-k highest-demand cells directly (ignoring overlap!).
 */
export function compareCoolingPlacement(
  cells: MclpCell[],
  stationCount = 3,
  radiusCells = 2,
  candidatePool = 14,
): MclpComparison | null {
  if (!cells.length) return null;
  const k = Math.max(1, Math.min(4, Math.floor(stationCount)));
  const sorted = [...cells].sort((a, b) => b.demand - a.demand);
  const candidates = sorted.slice(0, Math.min(candidatePool, sorted.length));
  const totalDemand = cells.reduce((s, c) => s + c.demand, 0) || 1;
  const r2 = radiusCells * radiusCells;

  const covMasks: number[][] = candidates.map((cand) => {
    const hit: number[] = [];
    for (let i = 0; i < cells.length; i++) {
      const dr = cells[i].row - cand.row;
      const dc = cells[i].col - cand.col;
      if (dr * dr + dc * dc <= r2) hit.push(i);
    }
    return hit;
  });

  const evalSet = (idxs: number[]) => {
    const covered = new Set<number>();
    for (const ci of idxs) {
      for (const di of covMasks[ci]) covered.add(di);
    }
    let sum = 0;
    for (const di of covered) sum += cells[di].demand;
    return sum;
  };

  // Baseline: Naive GIS hotspot ranking picks top-k cells blindly (often adjacent/overlapping!)
  const greedyIdxs = Array.from({ length: Math.min(k, candidates.length) }, (_, i) => i);
  const greedyCovered = evalSet(greedyIdxs);

  // Exact combinatorial optimization over candidatePool choose k
  let bestCovered = greedyCovered;
  let bestIdxs = [...greedyIdxs];
  const cur: number[] = [];
  const choose = (start: number, left: number) => {
    if (left === 0) {
      const val = evalSet(cur);
      if (val > bestCovered + 1e-9) {
        bestCovered = val;
        bestIdxs = [...cur];
      }
      return;
    }
    for (let i = start; i <= candidates.length - left; i++) {
      cur.push(i);
      choose(i + 1, left - 1);
      cur.pop();
    }
  };
  choose(0, Math.min(k, candidates.length));

  const gPct = (greedyCovered / totalDemand) * 100;
  const ePct = (bestCovered / totalDemand) * 100;
  return {
    radiusCells,
    stationCount: k,
    totalDemand: Math.round(totalDemand),
    greedySites: greedyIdxs.map((i) => candidates[i].grid_id),
    greedyCovered: Math.round(greedyCovered),
    greedyPct: Number(gPct.toFixed(1)),
    exactSites: bestIdxs.map((i) => candidates[i].grid_id),
    exactCovered: Math.round(bestCovered),
    exactPct: Number(ePct.toFixed(1)),
    gainDemand: Math.round(bestCovered - greedyCovered),
    gainPct: Number((ePct - gPct).toFixed(1)),
    candidatesEvaluated: candidates.length,
  };
}
