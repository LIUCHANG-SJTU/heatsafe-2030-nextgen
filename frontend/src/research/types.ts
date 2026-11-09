// Phase 2.6 — Research Validation Studio data contract.
// Mirrors scripts/phase26/build_research_dashboard.py output.

export interface ResearchMeta {
  research_version: string;
  method_version: string;
  git_head: string;
  sources: Record<string, { source_path?: string; source_role?: string; sha256: string; role?: string; verification_status: string; evidence_refs?: string[] }>;
  revisions: { phase: string; note: string }[];
  known_issues: { id: string; disclosure: string; status: string }[];
}

export interface MetricBlock {
  n_hours?: number;
  n_days?: number;
  mae_c?: number;
  rmse_c?: number;
  mbe_c?: number;
  pearson_r?: number | null;
  day_mae_bjt?: number;
  night_mae_bjt?: number;
  day_mae_utc_BUG?: number;
  night_mae_utc_BUG?: number;
  hours_mislabelled_by_utc_split?: number;
  day_hours_bjt?: number;
  night_hours_bjt?: number;
  th32?: { tp: number; fp: number; tn: number; fn: number; recall: number | null; precision?: number | null };
  th35?: { tp: number; fp: number; tn: number; fn: number; recall: number | null; precision?: number | null };
}

export interface BootstrapBlock {
  estimand: string;
  point_hour_weighted_c: number;
  boot_mean_c: number;
  ci95_c: [number, number];
  block_days: number;
  n_local_dates: number;
  n_resamples: number;
  seed: number;
  contains_zero: boolean;
}

export interface YearEntry {
  role: string;
  role_label: string;
  sample_count: number;
  local_dates: number;
  timeseries: { t: number; s: number; e: number }[];
  daily_mae: { date: string; mae_raw: number; mae_cal: number; n: number }[];
  qc_grade: string;
  bias_mean_c: number;
  metrics?: Record<string, unknown>;
  chosen_model?: string;
  bootstrap?: Record<string, BootstrapBlock>;
  exposure_variants?: Record<string, unknown>;
  failure?: NegativeTransfer;
  note?: string;
}

export interface NegativeTransfer {
  label: string;
  train_bias_2023_c: number;
  actual_bias_2024_c: number;
  overcorrection_c: number;
  mae_A: number;
  mae_B: number;
  delta_c: number;
  days_total: number;
  days_calibration_worse: number;
  days_calibration_better: number;
  monthly: { month: number; n_hours: number; mae_A: number; mae_B: number; delta_B_minus_A: number }[];
  practical_threshold_note: string;
}

export interface SpatialInfo {
  station: { id: string; name: string; lat: number; lon: number };
  era5_grid: { lat: number; lon: number; product: string };
  distance_km: number;
  aoi: { south: number; north: number; west: number; east: number; grid_polys_read: number; source: string };
  limitation_flags: string[];
}

export interface ResearchDashboard {
  meta: ResearchMeta;
  spatial: SpatialInfo;
  calibration: { bias_train_2023_c: number; applied_as: string };
  years: Record<string, YearEntry>;
  day_night: {
    definition: string;
    authoritative_version: string;
    phase25_utc_bug: string;
    years: Record<string, { A: MetricBlock; B: MetricBlock }>;
  };
  uncertainty: {
    blocks: Record<string, BootstrapBlock>;
    train_resample_scored_on_2025?: {
      bias_point_c?: number;
      bias_ci95_c: number[];
      advantage_point_c?: number;
      advantage_ci95_c: number[];
      n_resamples?: number;
      note?: string;
    };
    caveat: string;
    method_limit: string;
  };
  occupational: {
    windows_bjt: Record<string, number[]>;
    years: Record<string, Record<string, unknown>>;
    restrictions: string[];
    truth_source: string;
  };
  evidence: { id: string; desc: string; source: string; note?: string }[];
}

const QC_GRADES = new Set(["QC-LABELLED", "PARTIAL-QC", "QC-UNLABELLED", "UNKNOWN"]);
const ROLES = new Set(["training", "model_selection_validation", "retrospective_test", "retrospective_test_partial_window_previously_used"]);
const SHA_RE = /^[0-9a-f]{64}$/;

/** Runtime contract validation — the page must refuse to render data that
 *  does not declare itself properly. Phase 2.6.1: strict field-level checks
 *  (timestamp order, sample counts, finite values, hash formats, roles,
 *  QC grades, AOI sanity). Schema validation does NOT independently prove
 *  data authenticity — that is the generator's verified-baseline job. */
export function validateDashboard(data: unknown): { ok: true; data: ResearchDashboard } | { ok: false; errors: string[] } {
  const errors: string[] = [];
  const d = data as ResearchDashboard;
  if (!d || typeof d !== "object") return { ok: false, errors: ["payload is not an object"] };
  const sections = ["meta", "spatial", "calibration", "years", "day_night", "uncertainty", "occupational", "evidence"] as const;
  for (const key of sections) {
    if ((d as unknown as Record<string, unknown>)[key] == null) errors.push(`missing section: ${key}`);
  }
  if (d.meta?.research_version !== "research_dashboard_v1.1") errors.push(`unexpected research_version: ${String(d.meta?.research_version)}`);
  if (d.meta?.method_version !== "phase251") errors.push(`unexpected method_version (must be phase251): ${String(d.meta?.method_version)}`);
  if (!d.meta?.known_issues?.length) errors.push("known_issues must be disclosed");
  if (d.meta?.sources) {
    for (const [path, info] of Object.entries(d.meta.sources)) {
      if (!SHA_RE.test(info.sha256)) errors.push(`source ${path} sha256 malformed`);
      if (!info.verification_status) errors.push(`source ${path} missing verification_status`);
    }
    const pairs = Object.keys(d.meta.sources).filter((k) => /pairs_20\d\d\.csv$/.test(k));
    if (pairs.length !== 4) errors.push(`evidence chain must include 4 pairs CSVs, found ${pairs.length}`);
  } else {
    errors.push("meta.sources missing");
  }
  const evidenceIds = new Set((d.evidence ?? []).map((e) => e.id));
  if (evidenceIds.size === 0) errors.push("evidence index empty");
  if (d.years) {
    for (const year of ["2023", "2024", "2025", "2026"]) {
      const entry = d.years[year];
      if (!entry) { errors.push(`missing year ${year}`); continue; }
      if (!entry.role_label || !entry.sample_count || !entry.timeseries) errors.push(`year ${year} missing core fields`);
      if (!ROLES.has(entry.role)) errors.push(`year ${year} invalid role: ${entry.role}`);
      if (!QC_GRADES.has(entry.qc_grade)) errors.push(`year ${year} invalid qc_grade: ${entry.qc_grade}`);
      const ts = entry.timeseries ?? [];
      if (ts.length < 2000) errors.push(`year ${year} sample too small: ${ts.length}`);
      if (entry.sample_count !== ts.length) errors.push(`year ${year} sample_count ${entry.sample_count} != timeseries ${ts.length}`);
      for (let i = 1; i < ts.length; i++) {
        if (!(ts[i].t > ts[i - 1].t)) { errors.push(`year ${year} timestamps not strictly increasing at ${i}`); break; }
      }
      for (let i = 0; i < ts.length; i += 250) {
        const p = ts[i];
        if (!Number.isFinite(p.s) || !Number.isFinite(p.e) || p.s < -30 || p.s > 55 || p.e < -30 || p.e > 55) {
          errors.push(`year ${year} non-finite/out-of-range temperature at ${i}`); break;
        }
      }
      // training year must not be marked as a test role (role confusion guard)
      if (year === "2023" && entry.role !== "training") errors.push("2023 must be the training role");
      if ((year === "2025" || year === "2026") && entry.role === "training") errors.push(`${year} must not be the training role`);
    }
  }
  const aoi = d.spatial?.aoi;
  if (aoi) {
    if ((aoi.grid_polys_read ?? 0) < 300) errors.push("AOI derived from too few grid polygons");
    if (!(aoi.south < aoi.north && aoi.west < aoi.east)) errors.push("AOI bounds inverted");
    if (aoi.south < -90 || aoi.north > 90 || aoi.west < -180 || aoi.east > 180) errors.push("AOI bounds out of geographic range");
  }
  if (!d.day_night?.years?.["2025"]?.A?.day_mae_bjt) errors.push("Beijing-time day/night metrics missing (phase251 required)");
  if (errors.length) return { ok: false, errors };
  return { ok: true, data: d };
}
