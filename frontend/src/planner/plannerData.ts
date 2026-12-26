// Heat Action Planner — deterministic computation over the FROZEN research
// artifact (research_dashboard_v1_1.json → occupational section).
// 高温行动规划器 — 全部计算只读冻结科研制品的 occupational 段；
// 没有实时数据、没有预报、没有 WBGT；缺数据时必须诚实显示不可用。
//
// Data provenance / 数据来源:
//   occupational.truth_source = "station observations (GHCNh); no reanalysis
//   values enter these statistics" — the numbers are HISTORICAL station
//   observations, so every output is labelled "Historical Case Study",
//   never a forecast for a future date.

/** Hour keys of the four study windows, Beijing time (frozen contract). */
export type WindowKey = "early" | "standard" | "afternoon" | "late";

export interface OccupationalWindowStats {
  n_complete_days?: number;
  mean_c?: number;
  peak_c?: number;
  hours_ge32?: number;
  hours_ge35?: number;
}

export interface OccupationalContrast {
  n_paired_days?: number;
  early_minus_standard_mean_c?: number;
  early_minus_standard_median_c?: number;
  early_direction_consistent_days?: number;
  afternoon_minus_standard_mean_c?: number;
  afternoon_minus_standard_median_c?: number;
  afternoon_direction_consistent_days?: number;
}

export interface OccupationalYearBlock {
  [windowKey: string]: OccupationalWindowStats | OccupationalContrast | unknown;
  contrast_early_vs_standard?: OccupationalContrast;
  contrast_afternoon_vs_standard?: OccupationalContrast;
  extreme_hot_days_station_ge35?: number;
}

export interface OccupationalContract {
  windows_bjt: Record<WindowKey, number[]>;
  years: Record<string, OccupationalYearBlock>;
  restrictions: string[];
  truth_source: string;
}

export interface PlannerWindowRow {
  key: WindowKey;
  hours: number[];
  label: string;
  meanC: number | null;
  selected: boolean;
}

export interface PlannerComparison {
  baselineKey: WindowKey;
  /** Δ = selected − baseline window mean (°C). Negative = cooler than baseline. */
  deltaMeanC: number | null;
  /** Paired-day contrast exists only for early/afternoon vs standard. */
  paired: boolean;
  nPairedDays: number | null;
  directionConsistentDays: number | null;
}

export interface PlannerView {
  year: string;
  windowKey: WindowKey;
  windowLabel: string;
  stats: OccupationalWindowStats | null;
  comparison: PlannerComparison;
  ranking: PlannerWindowRow[];
  /** First ranked window that is cooler than the selected one, if any. */
  coolerAlternative: { key: WindowKey; label: string; deltaMeanC: number } | null;
  extremeDays: number | null;
  /** Complete days × window length — the honest denominator for the ≥32/≥35
      hour counts (V4.1 scientific-audit requirement). 完整日×窗口长度，
      超阈值小时数的诚实分母。 */
  windowHourDenominator: number | null;
  unavailable: string[];
}

export const WINDOW_ORDER: WindowKey[] = ["early", "standard", "afternoon", "late"];

const WINDOW_KEYS: WindowKey[] = WINDOW_ORDER;

function isWindowKey(value: unknown): value is WindowKey {
  return typeof value === "string" && (WINDOW_KEYS as string[]).includes(value);
}

/** Minimal structural guard — the artifact is contract-checked upstream,
    but the planner must fail honestly rather than render undefined. */
export function asOccupational(payload: unknown): OccupationalContract | null {
  if (!payload || typeof payload !== "object") return null;
  const record = payload as Record<string, unknown>;
  const windows = record.windows_bjt;
  const years = record.years;
  if (!windows || !years || typeof windows !== "object" || typeof years !== "object") return null;
  if (!WINDOW_KEYS.every((key) => Array.isArray((windows as Record<string, unknown>)[key]))) return null;
  return {
    windows_bjt: windows as OccupationalContract["windows_bjt"],
    years: years as OccupationalContract["years"],
    restrictions: Array.isArray(record.restrictions) ? (record.restrictions as string[]) : [],
    truth_source: typeof record.truth_source === "string" ? record.truth_source : "",
  };
}

/** "06:00–10:00" from frozen hour arrays [6,7,8,9]. Returns "" when absent. */
export function windowLabel(hours: number[] | undefined): string {
  if (!Array.isArray(hours) || hours.length === 0 || hours.some((h) => !Number.isFinite(h))) return "";
  const first = Math.min(...hours);
  const last = Math.max(...hours) + 1;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(first)}:00–${pad(last)}:00`;
}

function numeric(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/** Build the full planner view for one (year, window) pair.
    Missing pieces surface in `unavailable` instead of being invented. */
export function buildPlannerView(
  occupational: OccupationalContract,
  year: string,
  windowKey: WindowKey,
): PlannerView {
  const unavailable: string[] = [];
  const yearBlock: OccupationalYearBlock | undefined = occupational.years[year];
  if (!yearBlock) unavailable.push(`year:${year}`);

  const hours = occupational.windows_bjt[windowKey];
  const label = windowLabel(hours);
  if (!label) unavailable.push(`window:${windowKey}`);

  const rawStats = yearBlock?.[windowKey];
  const stats = rawStats && typeof rawStats === "object" ? (rawStats as OccupationalWindowStats) : null;
  if (!stats || numeric(stats.mean_c) == null) unavailable.push(`stats:${year}:${windowKey}`);

  // Baseline comparison — paired-day contrasts exist only for early/afternoon
  // vs standard; late gets a direct mean difference labelled as unpaired.
  const baselineKey: WindowKey = windowKey === "standard" ? "early" : "standard";
  const baselineStats = yearBlock?.[baselineKey];
  const baselineMean = baselineStats && typeof baselineStats === "object"
    ? numeric((baselineStats as OccupationalWindowStats).mean_c)
    : null;
  const selectedMean = stats ? numeric(stats.mean_c) : null;
  let deltaMeanC: number | null = null;
  if (selectedMean != null && baselineMean != null) deltaMeanC = Number((selectedMean - baselineMean).toFixed(2));

  let paired = false;
  let nPairedDays: number | null = null;
  let directionConsistentDays: number | null = null;
  if (windowKey === "early" || windowKey === "afternoon") {
    const contrastKey = windowKey === "early" ? "contrast_early_vs_standard" : "contrast_afternoon_vs_standard";
    const contrast = yearBlock?.[contrastKey] as OccupationalContrast | undefined;
    if (contrast && typeof contrast === "object") {
      const consistentField = windowKey === "early" ? "early_direction_consistent_days" : "afternoon_direction_consistent_days";
      nPairedDays = numeric(contrast.n_paired_days);
      directionConsistentDays = numeric(contrast[consistentField] as unknown);
      paired = nPairedDays != null;
    }
  }

  const ranking: PlannerWindowRow[] = WINDOW_KEYS
    .map((key) => {
      const block = yearBlock?.[key];
      const mean = block && typeof block === "object" ? numeric((block as OccupationalWindowStats).mean_c) : null;
      return { key, hours: occupational.windows_bjt[key] || [], label: windowLabel(occupational.windows_bjt[key]), meanC: mean, selected: key === windowKey };
    })
    .sort((a, b) => {
      if (a.meanC == null && b.meanC == null) return 0;
      if (a.meanC == null) return 1;
      if (b.meanC == null) return -1;
      return a.meanC - b.meanC;
    });

  const cooler = ranking.find((row) => !row.selected && row.meanC != null && selectedMean != null && row.meanC < selectedMean);
  const coolerAlternative = cooler && selectedMean != null
    ? { key: cooler.key, label: cooler.label, deltaMeanC: Number((cooler.meanC as number - selectedMean).toFixed(2)) }
    : null;

  const nDays = stats && numeric(stats.n_complete_days) != null ? (stats.n_complete_days as number) : null;
  const winLen = Array.isArray(hours) ? hours.length : 0;
  const windowHourDenominator = nDays != null && winLen > 0 ? nDays * winLen : null;

  return {
    year,
    windowKey,
    windowLabel: label,
    stats: stats && numeric(stats.mean_c) != null ? stats : null,
    comparison: { baselineKey, deltaMeanC, paired, nPairedDays, directionConsistentDays },
    ranking,
    coolerAlternative,
    extremeDays: numeric(yearBlock?.extreme_hot_days_station_ge35 as unknown),
    windowHourDenominator,
    unavailable,
  };
}
