import { describe, expect, it } from "vitest";
import { driverLabel, formatPercent, formatPopulation, formatScore } from "./format";

describe("format helpers", () => {
  it("formats real values and nulls", () => {
    expect(formatPopulation(244915.6)).toBe("244,916");
    expect(formatScore(89.199)).toBe("89.2");
    expect(formatPercent(0.1822)).toBe("18.2%");
    expect(formatPopulation(null)).toBe("—");
  });
  it("maps only supported drivers", () => {
    expect(driverLabel("hazard")).toContain("Hazard");
    expect(driverLabel("Composite")).toBe("—");
  });
});
