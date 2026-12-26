import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { DemoGridCollection } from "../api/types";
import { PERSONA_PRESETS, simulateWeights } from "./weightSim";
import { simulatePolicyWeights } from "../../../deployment/cloudflare-worker/src/simulate";

const GEOJSON = JSON.parse(
  readFileSync(resolve(__dirname, "../../fixtures/hangzhou/grids.geojson"), "utf8"),
) as DemoGridCollection;

const WORKER_GRIDS = GEOJSON.features.map((f) => ({ ...f.properties }));

describe("Frontend ↔ Worker Policy Engine Parity", () => {
  it.each(PERSONA_PRESETS.map((p) => [p.key, p]))(
    "matches ranking, Spearman rho, overlap, and high-risk population for persona '%s'",
    (_name, preset) => {
      const client = simulateWeights(GEOJSON, preset.weights, preset.ageWeights);
      const server = simulatePolicyWeights(WORKER_GRIDS, {
        ...preset.weights,
        ...preset.ageWeights,
        limit: 10,
      });

      expect(server.metrics.analyzed_land_cells).toBe(315);
      expect(server.metrics.spearman_rho).toBeCloseTo(client.spearmanRho, 3);
      expect(server.metrics.top10_overlap).toBe(client.top10Overlap);
      expect(server.metrics.high_risk_population_baseline).toBe(Math.round(client.highRiskPopBaseline));
      expect(server.metrics.high_risk_population_simulated).toBe(Math.round(client.highRiskPopSim));
      expect(server.top_cells.map((c) => c.grid_id)).toEqual(client.top10.map((c) => c.grid_id));
      for (let i = 0; i < 10; i++) {
        expect(server.top_cells[i].simulated_score).toBeCloseTo(client.top10[i].simScore, 2);
      }
    },
  );

  it("rejects zero-sum weights explicitly on the Worker engine", () => {
    expect(() =>
      simulatePolicyWeights(WORKER_GRIDS, { hazard: 0, exposure: 0, vulnerability: 0, adaptive: 0 }),
    ).toThrow(/positive/i);
  });
});
