// Phase 2.6 — research studio component + contract tests.
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { I18nProvider } from "../i18n/I18nProvider";
import { ResearchValidation } from "./ResearchValidation";
import { validateDashboard, type ResearchDashboard } from "./types";

vi.mock("./StationMap", () => ({ StationMap: () => <div data-testid="station-map" /> }));

const fixed = new Date("2025-08-01T00:00:00Z").getTime();

function sampleData(): ResearchDashboard {
  const mk = (n = 2200) => Array.from({ length: n }, (_, i) => ({ t: fixed + i * 3600, s: 30 + (i % 5) * 0.1, e: 29 + (i % 5) * 0.1 }));
  const daily = Array.from({ length: 90 }, (_, i) => ({ date: `2025-06-${String((i % 30) + 1).padStart(2, "0")}`, mae_raw: 1.6, mae_cal: 1.1, n: 24 }));
  const metrics = {
    full_summer: { A: { n_hours: 2203, mae_c: 1.657, rmse_c: 1.95, mbe_c: 1.38, pearson_r: 0.94, day_mae_bjt: 1.66, night_mae_bjt: 1.65, hours_mislabelled_by_utc_split: 1467 }, B: { n_hours: 2203, mae_c: 1.071, rmse_c: 1.38, mbe_c: 0.14, pearson_r: 0.94, day_mae_bjt: 1.09, night_mae_bjt: 1.05, hours_mislabelled_by_utc_split: 1467 }, chosen: "B" },
    non_exposed_summer: { A: { mae_c: 1.667 }, B: { mae_c: 1.082 }, chosen: "B" },
  };
  return {
    meta: { research_version: "research_dashboard_v1.1", method_version: "phase251", git_head: "022a3d6", sources: { "a.json": { sha256: "f".repeat(64), verification_status: "VERIFIED" }, "research/occupational_heat/data_derived/seasonal_v1/pairs_2023.csv": { sha256: "a".repeat(64), verification_status: "VERIFIED" }, "research/occupational_heat/data_derived/seasonal_v1/pairs_2024.csv": { sha256: "b".repeat(64), verification_status: "VERIFIED" }, "research/occupational_heat/data_derived/seasonal_v1/pairs_2025.csv": { sha256: "c".repeat(64), verification_status: "VERIFIED" }, "research/occupational_heat/data_derived/seasonal_v1/pairs_2026.csv": { sha256: "d".repeat(64), verification_status: "VERIFIED" } }, revisions: [], known_issues: [{ id: "seasonal_v1_manifest_mismatch", disclosure: "disclosed", status: "open" }] },
    spatial: { station: { id: "GHCNh CHI0000ZSHC", name: "XIAOSHAN", lat: 30.228333, lon: 120.431667 }, era5_grid: { lat: 30.2, lon: 120.4, product: "ERA5-Land" }, distance_km: 4.38, aoi: { south: 30.2, north: 30.3, west: 120.1, east: 120.2, grid_polys_read: 400, source: "frozen" }, limitation_flags: ["SITE_SPECIFIC"] },
    calibration: { bias_train_2023_c: 1.2475, applied_as: "era5_c + bias" },
    years: {
      "2023": { role: "training", role_label: "Training (2023)", sample_count: 2203, local_dates: 93, timeseries: mk(2203), daily_mae: daily, qc_grade: "QC-LABELLED", bias_mean_c: 1.25 },
      "2024": { role: "model_selection_validation", role_label: "Selection (2024)", sample_count: 2200, local_dates: 93, timeseries: mk(2200), daily_mae: daily, qc_grade: "QC-LABELLED", bias_mean_c: 0.48, metrics: { selection_year_committed: { A: { mae_c: 1.350 }, B: { mae_c: 1.346 }, C: { mae_c: 1.354 } }, C_from_train_coefficients: { mae_c: 1.352 }, chosen: "B" }, chosen_model: "B", failure: { label: "POST-HOC", train_bias_2023_c: 1.2475, actual_bias_2024_c: 0.4835, overcorrection_c: 0.764, mae_A: 1.3505, mae_B: 1.3458, delta_c: -0.0047, days_total: 93, days_calibration_worse: 46, days_calibration_better: 47, monthly: [{ month: 8, n_hours: 738, mae_A: 1.219, mae_B: 1.71, delta_B_minus_A: 0.49 }], practical_threshold_note: "post-hoc" } },
      "2025": { role: "retrospective_test", role_label: "Retrospective Test (2025)", sample_count: 2203, local_dates: 93, timeseries: mk(2203), daily_mae: daily, qc_grade: "PARTIAL-QC", bias_mean_c: 1.39, metrics, chosen_model: "B", bootstrap: { "2025_block1d": { estimand: "", point_hour_weighted_c: 0.586, boot_mean_c: 0.58, ci95_c: [0.46, 0.71], block_days: 1, n_local_dates: 93, n_resamples: 1000, seed: 1, contains_zero: false } }, exposure_variants: { full_summer: metrics.full_summer, non_exposed_summer: metrics.non_exposed_summer } },
      "2026": { role: "retrospective_test_partial_window_previously_used", role_label: "Retrospective Test (2026)", sample_count: 2207, local_dates: 93, timeseries: mk(2207), daily_mae: daily, qc_grade: "QC-UNLABELLED", bias_mean_c: 1.38, metrics, chosen_model: "B", bootstrap: {}, exposure_variants: {} },
    },
    day_night: { definition: "", authoritative_version: "phase251", phase25_utc_bug: "withdrawn", years: { "2025": { A: metrics.full_summer.A, B: metrics.full_summer.B }, "2026": { A: metrics.full_summer.A, B: metrics.full_summer.B } } },
    uncertainty: { blocks: { "2025_block1d": { estimand: "", point_hour_weighted_c: 0.586, boot_mean_c: 0.58, ci95_c: [0.46, 0.71], block_days: 1, n_local_dates: 93, n_resamples: 1000, seed: 1, contains_zero: false } }, train_resample_scored_on_2025: { bias_ci95_c: [1.08, 1.41], advantage_ci95_c: [0.55, 0.61] }, caveat: "", method_limit: "conditional" },
    occupational: { windows_bjt: { early: [6, 7, 8, 9] }, years: { "2025": { early: { mean_c: 28.7 } } }, restrictions: ["research scenario only"], truth_source: "station" },
    evidence: [{ id: "EV-1", desc: "test", source: "x.json" }],
  };
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <I18nProvider><QueryClientProvider client={client}><ResearchValidation /></QueryClientProvider></I18nProvider>,
  );
}

describe("validateDashboard", () => {
  it("accepts a conforming payload", () => {
    const result = validateDashboard(sampleData());
    expect(result.ok).toBe(true);
  });
  it("rejects wrong method_version", () => {
    const data = sampleData() as unknown as Record<string, unknown>;
    data.meta = { ...(data.meta as object), method_version: "phase25" };
    const result = validateDashboard(data);
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.errors.join(" ")).toMatch(/method_version/);
  });
  it("rejects payloads without disclosed known issues", () => {
    const data = sampleData();
    (data.meta.known_issues as unknown[]) = [];
    const result = validateDashboard(data);
    expect(result.ok).toBe(false);
  });
  it("rejects undersampled years", () => {
    const data = sampleData();
    data.years["2025"].timeseries = data.years["2025"].timeseries.slice(0, 10);
    const result = validateDashboard(data);
    expect(result.ok).toBe(false);
  });
  it("rejects Beijing-time day/night missing (phase25 requirement)", () => {
    const data = sampleData();
    delete (data.day_night.years["2025"].A as { day_mae_bjt?: number }).day_mae_bjt;
    const result = validateDashboard(data);
    expect(result.ok).toBe(false);
  });
});

describe("ResearchValidation page", () => {
  afterEach(() => cleanup());
  beforeEach(() => {
    localStorage.setItem("heatsafe-locale", "zh-CN");
    vi.stubGlobal("fetch", vi.fn(async () => ({
      ok: true,
      json: async () => sampleData(),
    }) as unknown as Response));
  });

  it("renders banner, year switcher and overview bars", async () => {
    renderPage();
    await screen.findByRole("note"); // research banner renders (hero badges also say RESEARCH ONLY)
    await waitFor(() => expect(screen.getByRole("button", { name: /^2023/ })).toBeInTheDocument());
    const maeTexts = await screen.findAllByText(/1\.657|1\.66/);
    expect(maeTexts.length).toBeGreaterThan(0); // A MAE visible (KPI + chart)
  });

  it("switching year to 2026 shows unlabelled quality pill", async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /^2026/ }).length).toBeGreaterThan(0));
    await user.click(screen.getAllByRole("button", { name: /^2026/ })[0]);
    await waitFor(() => expect(document.querySelector(".research-pill.qc-bad")).toBeTruthy());
    expect(document.querySelector(".research-pill.qc-bad")!.textContent).toBe("待人工核验");
  });

  it("failure tab shows August worsening and 46/93 days", async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /失败案例|Failure Case/ })).toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: /失败案例|Failure Case/ }));
    expect(await screen.findByText(/2024 UTC 夏季窗口的 93 个本地日中，46 天/)).toBeInTheDocument();
    expect(screen.getByText(/1\.71/)).toBeInTheDocument();
  });

  it("evidence tab discloses the known manifest mismatch", async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /证据核验|Provenance/ })).toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: /证据核验|Provenance/ }));
    expect(await screen.findByText(/历史校验清单版本差异|Historical manifest version note/)).toBeInTheDocument();
  });

  it("renders contract failure screen on invalid payload", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, json: async () => ({}) }) as unknown as Response));
    renderPage();
    expect(await screen.findByText(/完整性校验未通过|integrity check failed/i)).toBeInTheDocument();
  });
});
