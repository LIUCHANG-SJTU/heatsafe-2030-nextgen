export const formatPopulation = (value: number | null | undefined) => value == null ? "—" : new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(value);
export const formatScore = (value: number | null | undefined) => value == null ? "—" : value.toFixed(1);
export const formatFraction = (value: number | null | undefined) => value == null ? "—" : value.toFixed(2);
export const formatPercent = (value: number | null | undefined) => value == null ? "—" : `${(value * 100).toFixed(1)}%`;
export const formatTemperature = (value: number | null | undefined) => value == null ? "—" : `${value.toFixed(1)}°C`;
export const driverLabel = (driver: string | null) => ({
  hazard: "热危险度主导 / Hazard",
  exposure: "人口暴露主导 / Exposure",
  vulnerability: "脆弱性主导 / Vulnerability",
  adaptive_capacity_deficit: "绿地缓冲不足 / Green Deficit",
}[driver || ""] || "—");
export const metricLabel = (metric: string) => ({
  risk_score: "Heat Risk",
  hazard_score: "Hazard",
  exposure_score: "Exposure",
  vulnerability_score: "Vulnerability",
  adaptive_capacity_gap: "Adaptive Gap",
  population_total: "Population",
  lst_median_c: "LST Median",
  green_fraction_land: "Green Fraction",
  water_fraction_grid: "Water Fraction",
}[metric] || metric);
