import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { DemoGridCollection } from "../api/types";
import {
  BASELINE_AGE_WEIGHTS,
  BASELINE_WEIGHTS,
  PERSONA_PRESETS,
  computeStructureStats,
  simulateWeights,
} from "./weightSim";

const GRIDS = JSON.parse(
  readFileSync(resolve(__dirname, "../../fixtures/hangzhou/grids.geojson"), "utf8"),
) as DemoGridCollection;

describe("Policy Weight Simulator (real 400-grid Hangzhou fixture)", () => {
  it("preserves exact baseline scores and rho = 1.0 under balanced weights", () => {
    const res = simulateWeights(GRIDS, BASELINE_WEIGHTS, BASELINE_AGE_WEIGHTS);
    expect(res.isBaseline).toBe(true);
    expect(res.hasAgeShares).toBe(true);
    expect(res.spearmanRho).toBeCloseTo(1, 6);
    expect(res.top10Overlap).toBe(10);
    expect(res.top10).toHaveLength(10);
  });

  it("shifts rankings sensibly when focusing on seniors vs commuters vs urban canopy", () => {
    const seniors = PERSONA_PRESETS.find((p) => p.key === "seniors")!;
    const commuters = PERSONA_PRESETS.find((p) => p.key === "commuters")!;
    const urban = PERSONA_PRESETS.find((p) => p.key === "urban")!;

    const simSeniors = simulateWeights(GRIDS, seniors.weights, seniors.ageWeights);
    const simCommuters = simulateWeights(GRIDS, commuters.weights, commuters.ageWeights);
    const simUrban = simulateWeights(GRIDS, urban.weights, urban.ageWeights);

    expect(simSeniors.isBaseline).toBe(false);
    expect(simSeniors.spearmanRho).toBeLessThan(1);
    expect(simSeniors.spearmanRho).toBeGreaterThan(0);
    expect(simCommuters.top10Overlap).toBeLessThanOrEqual(10);
    expect(simUrban.top10[0].simScore).toBeGreaterThan(0);
    expect(simSeniors.weightsNormalized.vulnerability).toBeCloseTo(0.36, 4);
    expect(simUrban.weightsNormalized.adaptive).toBeCloseTo(0.36, 4);
  });

  it("computes real green-cover vs surface-temperature cooling stats across all 315 land cells", () => {
    const stats = computeStructureStats(GRIDS);
    expect(stats).not.toBeNull();
    expect(stats!.points).toHaveLength(315);
    expect(stats!.pearsonR).toBeLessThan(0); // more green → cooler surface temperature
    expect(stats!.slopePer10PctGreen).toBeLessThan(0);
    const lowTier = stats!.tiers.find((t) => t.key === "low")!;
    const highTier = stats!.tiers.find((t) => t.key === "high")!;
    expect(lowTier.meanLst).toBeGreaterThan(highTier.meanLst);
  });
});
