import type { ExpressionSpecification } from "maplibre-gl";
import type { MetricKey } from "../api/types";

export type MapTheme = "light" | "dark";

export const metricProperty = (metric: MetricKey): string =>
  metric === "adaptive_capacity_gap" ? "adaptive_capacity_score" : metric;

export const metricExpression = (metric: MetricKey): ExpressionSpecification => {
  if (metric === "adaptive_capacity_gap")
    return ["case", ["==", ["get", "adaptive_capacity_score"], null] as any, null, ["-", 1, ["get", "adaptive_capacity_score"]]] as any;
  return ["get", metricProperty(metric)] as ExpressionSpecification;
};

// Refined civic-atlas choropleth palettes preserving exact domain stops & excluded-water #8496aa.
const LIGHT = {
  low: "#ecf3f0",
  popMid: "#5b7d92",
  popHigh: "#143747",
  greenMid: "#74b18f",
  greenHigh: "#186346",
};
const DARK = {
  low: "#152b34",
  popMid: "#3c7c8d",
  popHigh: "#8fd7db",
  greenMid: "#2d7d60",
  greenHigh: "#5ad4a0",
};

const withExcludedWater = (expression: ExpressionSpecification): ExpressionSpecification => [
  "case",
  ["==", ["get", "analysis_status"], "NON_URBAN_WATER"],
  "#8496aa",
  expression,
] as ExpressionSpecification;

export const fillColorExpression = (metric: MetricKey, theme: MapTheme = "light"): ExpressionSpecification => {
  const p = theme === "dark" ? DARK : LIGHT;
  if (metric === "water_fraction_grid")
    return ["case", [">=", ["get", "water_fraction_grid"], 0.5], "#8496aa", theme === "dark" ? "#1d453f" : "#d5e5de"];
  if (metric === "green_fraction_land")
    return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 0.5, p.greenMid, 1, p.greenHigh]);
  if (metric === "population_total")
    return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 2000, p.popMid, 4000, p.popHigh]);
  if (metric === "lst_median_c")
    return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 25, p.low, 38, "#e68a3e", 50, theme === "dark" ? "#ffd7a6" : "#a8281c"]);
  if (metric === "risk_score")
    return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 50, theme === "dark" ? "#c9963e" : "#f0cb78", 70, "#e17d35", 85, "#c84a27", 100, theme === "dark" ? "#8e2022" : "#7e1d20"]);
  return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, p.low, 0.5, "#e17d35", 1, "#b42322"]);
};

export const RISK_LAYER = "risk-grid-fill";
export const mapBasemapColor = (theme: MapTheme) => (theme === "dark" ? "#0d1c23" : "#e3ece9");
export const mapSelectedColor = (theme: MapTheme) => (theme === "dark" ? "#4cc5c2" : "#0f2a2f");
export const mapGridOutlineColor = (theme: MapTheme) => (theme === "dark" ? "#0f2027" : "#f7faf9");
