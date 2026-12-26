import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { asOccupational, buildPlannerView, windowLabel } from "./plannerData";

// Frozen-artifact contract fixture mirroring the occupational section shape.
const occupational = {
  windows_bjt: { early: [6, 7, 8, 9], standard: [8, 9, 10, 11], afternoon: [13, 14, 15, 16], late: [15, 16, 17, 18] },
  years: {
    "2025": {
      early: { n_complete_days: 91, mean_c: 28.72, peak_c: 35.0, hours_ge32: 57, hours_ge35: 2 },
      standard: { n_complete_days: 91, mean_c: 30.49, peak_c: 37.0, hours_ge32: 166, hours_ge35: 32 },
      afternoon: { n_complete_days: 92, mean_c: 33.11, peak_c: 39.2, hours_ge32: 264, hours_ge35: 182 },
      late: { n_complete_days: 92, mean_c: 32.29, peak_c: 39.0, hours_ge32: 231, hours_ge35: 136 },
      contrast_early_vs_standard: { n_paired_days: 90, early_minus_standard_mean_c: -1.87, early_direction_consistent_days: 85 },
      contrast_afternoon_vs_standard: { n_paired_days: 91, afternoon_minus_standard_mean_c: 2.64, afternoon_direction_consistent_days: 81 },
      extreme_hot_days_station_ge35: 51,
    },
    "2024": {
      early: { mean_c: 28.49 }, standard: { mean_c: 30.25 }, afternoon: { mean_c: 33.2 }, late: { mean_c: 32.46 },
    },
  },
  restrictions: ["Research scenario only"],
  truth_source: "station observations (GHCNh)",
} as const;

describe("windowLabel", () => {
  it("formats frozen hour arrays as a BJT span", () => {
    expect(windowLabel([6, 7, 8, 9])).toBe("06:00–10:00");
    expect(windowLabel([13, 14, 15, 16])).toBe("13:00–17:00");
  });
  it("returns an empty label for absent or malformed hour arrays", () => {
    expect(windowLabel(undefined)).toBe("");
    expect(windowLabel([])).toBe("");
    expect(windowLabel([NaN])).toBe("");
  });
});

describe("asOccupational", () => {
  it("accepts a contract-shaped payload", () => {
    expect(asOccupational(occupational)?.truth_source).toBe("station observations (GHCNh)");
  });
  it("rejects payloads missing windows or years instead of rendering undefined", () => {
    expect(asOccupational(null)).toBeNull();
    expect(asOccupational({})).toBeNull();
    expect(asOccupational({ windows_bjt: { early: [6] }, years: {} })).toBeNull();
  });
});

describe("buildPlannerView", () => {
  const contract = asOccupational(occupational)!;

  it("returns the selected window's frozen statistics", () => {
    const view = buildPlannerView(contract, "2025", "afternoon");
    expect(view.stats?.mean_c).toBe(33.11);
    expect(view.stats?.peak_c).toBe(39.2);
    expect(view.stats?.hours_ge35).toBe(182);
    expect(view.windowLabel).toBe("13:00–17:00");
    expect(view.extremeDays).toBe(51);
    // honest denominator: 92 complete days × 4 h window length (V4.1 audit)
    expect(view.windowHourDenominator).toBe(368);
    expect(view.unavailable).toEqual([]);
  });

  it("compares early vs standard using the paired-day contrast", () => {
    const view = buildPlannerView(contract, "2025", "early");
    expect(view.comparison.paired).toBe(true);
    expect(view.comparison.nPairedDays).toBe(90);
    expect(view.comparison.directionConsistentDays).toBe(85);
    expect(view.comparison.deltaMeanC).toBeCloseTo(-1.77, 5); // 28.72 − 30.49
  });

  it("marks late-window comparison as unpaired (no frozen contrast)", () => {
    const view = buildPlannerView(contract, "2025", "late");
    expect(view.comparison.paired).toBe(false);
    expect(view.comparison.directionConsistentDays).toBeNull();
    expect(view.comparison.deltaMeanC).toBeCloseTo(1.8, 5); // 32.29 − 30.49
  });

  it("ranks windows by mean temperature ascending and finds the coolest alternative", () => {
    const view = buildPlannerView(contract, "2025", "afternoon");
    expect(view.ranking.map((row) => row.key)).toEqual(["early", "standard", "late", "afternoon"]);
    expect(view.coolerAlternative?.key).toBe("early");
    expect(view.coolerAlternative?.deltaMeanC).toBeCloseTo(-4.39, 5); // 28.72 − 33.11
  });

  it("selects early as the cooler alternative when the standard window is chosen", () => {
    const view = buildPlannerView(contract, "2025", "standard");
    expect(view.coolerAlternative?.key).toBe("early");
  });

  it("reports missing data honestly instead of inventing numbers", () => {
    const view = buildPlannerView(contract, "1999", "afternoon");
    expect(view.stats).toBeNull();
    expect(view.unavailable).toContain("year:1999");
    expect(view.ranking.every((row) => row.meanC == null)).toBe(true);
  });
});

describe("frozen artifact integration", () => {
  // Guard against contract drift: the planner must keep working against the
  // actual shipped research artifact, not only the inline fixture.
  it("builds a complete 2025 afternoon view from the real research_dashboard_v1_1.json", () => {
    const artifact = JSON.parse(readFileSync(resolve(__dirname, "../../public/research/research_dashboard_v1_1.json"), "utf8"));
    const contract = asOccupational(artifact.occupational);
    expect(contract).not.toBeNull();
    const view = buildPlannerView(contract!, "2025", "afternoon");
    expect(view.unavailable).toEqual([]);
    expect(view.stats?.mean_c).toBeGreaterThan(30);
    expect(view.ranking[0].key).toBe("early");
    expect(view.comparison.paired).toBe(true);
    expect(contract!.restrictions.length).toBeGreaterThan(0);
    expect(contract!.truth_source).toContain("station observations");
  });
});
