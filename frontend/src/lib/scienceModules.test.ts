import { describe, expect, it } from "vitest";
import { compareCoolingPlacement, extractMclpCells } from "./mclp";
import { getActiveSolarTerm } from "./solarTerms";
import { compareSunVsShade } from "./thermalPhysics";

describe("24 Solar Terms astronomical marker", () => {
  it("maps peak summer date near Major Heat (Dashu, 120°)", () => {
    const term = getActiveSolarTerm(new Date("2026-07-24T04:00:00Z"));
    expect(term.zh).toBe("大暑");
    expect(term.heatSeason).toBe(true);
    expect(term.longitudeDeg).toBeGreaterThanOrEqual(119);
    expect(term.longitudeDeg).toBeLessThanOrEqual(125);
  });

  it("maps winter solstice accurately", () => {
    const term = getActiveSolarTerm(new Date("2026-12-27T04:00:00Z"));
    expect(term.zh).toBe("冬至");
    expect(term.heatSeason).toBe(false);
  });
});

describe("Radiation-aware WBGT & Tmrt physics proxy", () => {
  it("drops Tmrt substantially and lowers WBGT under shaded corridor at 35°C", () => {
    const cmp = compareSunVsShade(35, 60, 5.4, 850);
    expect(cmp.deltaTmrtC).toBeLessThan(-10);
    expect(cmp.shade.wbgtShadeC).toBeLessThan(cmp.sun.wbgtSunC);
    expect(cmp.hydrationLph).toBeGreaterThanOrEqual(0.5);
  });

  it("reflects critical heat stress even in shade during 39°C heatwave", () => {
    const cmp = compareSunVsShade(39, 55, 5.4, 850);
    expect(cmp.sun.wbgtSunC).toBeGreaterThan(32);
    expect(cmp.riskTier === "extreme" || cmp.riskTier === "critical").toBe(true);
  });
});

describe("MCLP cooling shelter optimization", () => {
  it("beats or ties naive GIS greedy on overlapping hotspot clusters", () => {
    const cells = extractMclpCells([
      { grid_id: "R10-C10", population_total: 1000, risk_score: 90 },
      { grid_id: "R10-C11", population_total: 980, risk_score: 89 },
      { grid_id: "R10-C12", population_total: 950, risk_score: 87 },
      { grid_id: "R20-C20", population_total: 800, risk_score: 80 },
      { grid_id: "R20-C21", population_total: 750, risk_score: 78 },
    ]);
    const res = compareCoolingPlacement(cells, 2, 2, 5)!;
    expect(res.exactCovered).toBeGreaterThan(res.greedyCovered);
    expect(res.gainDemand).toBeGreaterThan(0);
  });
});
