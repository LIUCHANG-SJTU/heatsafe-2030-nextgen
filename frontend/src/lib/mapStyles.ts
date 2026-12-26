import type { ExpressionSpecification } from "maplibre-gl";
import type { MetricKey } from "../api/types";

export type MapTheme = "light" | "dark";

export const metricProperty = (metric: MetricKey): string => metric === "adaptive_capacity_gap" ? "adaptive_capacity_score" : metric;

export const metricExpression = (metric: MetricKey): ExpressionSpecification => {
  if (metric === "adaptive_capacity_gap") return ["case", ["==", ["get", "adaptive_capacity_score"], null] as any, null, ["-", 1, ["get", "adaptive_capacity_score"]]] as any;
  return ["get", metricProperty(metric)] as ExpressionSpecification;
};

// Dual-theme choropleth palettes. Scientific semantics (ramp order, stop
// domains, excluded-water #8496aa — anchored in mapStyles.test.ts) are
// identical in both themes; only the low-end neutral changes so the ramp
// reads on its basemap. 主题仅改变低端中性色，色阶顺序/域/排除水域色不变。
const LIGHT = { low: "#f5f1e6", popMid: "#6474a2", popHigh: "#18294c", greenMid: "#8dbb76", greenHigh: "#1c6b4b", brandLine: "#102039" };
const DARK = { low: "#16324f", popMid: "#4a5f95", popHigh: "#9db4e8", greenMid: "#3f8a5f", greenHigh: "#58d19a", brandLine: "#3fc6d8" };

const withExcludedWater = (expression: ExpressionSpecification): ExpressionSpecification => [
  "case",
  ["==", ["get", "analysis_status"], "NON_URBAN_WATER"],
  "#8496aa",
  expression,
] as ExpressionSpecification;

export const fillColorExpression = (metric: MetricKey, theme: MapTheme = "light"): ExpressionSpecification => {
  const p = theme === "dark" ? DARK : LIGHT;
  if (metric === "water_fraction_grid") return ["case", [">=", ["get", "water_fraction_grid"], 0.5], "#8496aa", theme === "dark" ? "#1d4a3d" : "#d7e5d8"];
  if (metric === "green_fraction_land") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 0.5, p.greenMid, 1, p.greenHigh]);
  if (metric === "population_total") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 2000, p.popMid, 4000, p.popHigh]);
  if (metric === "lst_median_c") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 25, p.low, 38, "#f97316", 50, theme === "dark" ? "#ffd9a0" : "#b91c1c"]);
  if (metric === "risk_score") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 50, theme === "dark" ? "#e0a13c" : "#f7c66c", 70, "#ed8b3a", 85, "#d84a35", 100, theme === "dark" ? "#901d24" : "#8f1d24"]);
  return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 0.5, "#f97316", 1, "#c51f25"]);
};

export const RISK_LAYER = "risk-grid-fill";
export const mapBasemapColor = (theme: MapTheme) => (theme === "dark" ? "#0d1a2e" : "#e7eee9");
export const mapSelectedColor = (theme: MapTheme) => (theme === "dark" ? "#3fc6d8" : "#102039");
export const mapGridOutlineColor = (theme: MapTheme) => (theme === "dark" ? "#0d1a2e" : "#ffffff");
