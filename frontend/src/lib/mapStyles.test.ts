import { describe, expect, it } from "vitest";
import { fillColorExpression, metricProperty } from "./mapStyles";

describe("map semantics", () => {
  it("maps adaptive gap without inventing a backend field", () => expect(metricProperty("adaptive_capacity_gap")).toBe("adaptive_capacity_score"));
  it("uses muted water style", () => expect(JSON.stringify(fillColorExpression("water_fraction_grid"))).toContain("#8496aa"));
  it("has a null-safe risk expression", () => expect(JSON.stringify(fillColorExpression("risk_score"))).toContain("NON_URBAN_WATER"));
});
