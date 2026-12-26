import type { ExpressionSpecification } from "maplibre-gl";
import type { MetricKey } from "../api/types";

export const metricProperty = (metric: MetricKey): string => metric === "adaptive_capacity_gap" ? "adaptive_capacity_score" : metric;

export const metricExpression = (metric: MetricKey): ExpressionSpecification => {
  if (metric === "adaptive_capacity_gap") return ["case", ["==", ["get", "adaptive_capacity_score"], null] as any, null, ["-", 1, ["get", "adaptive_capacity_score"]]] as any;
  return ["get", metricProperty(metric)] as ExpressionSpecification;
};

// V4.0 Climate Intelligence Edition: dark climate-tech palette. Low ends go
// to a deep cool blue instead of cream so the choropleth reads on the dark
// navy canvas; hot ends keep the established orange→red ramp. Excluded water
// keeps #8496aa (contract-anchored in mapStyles.test.ts).
// 竞赛版深色底图配色：低端改深冷蓝，高端保持橙→红热力梯度；排除水域色被测试锚定。
const withExcludedWater = (expression: ExpressionSpecification): ExpressionSpecification => [
  "case",
  ["==", ["get", "analysis_status"], "NON_URBAN_WATER"],
  "#8496aa",
  expression,
] as ExpressionSpecification;

export const fillColorExpression = (metric: MetricKey): ExpressionSpecification => {
  if (metric === "water_fraction_grid") return ["case", [">=", ["get", "water_fraction_grid"], 0.5], "#8496aa", "#1d4a3d"];
  if (metric === "green_fraction_land") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, "#16324f", 0.5, "#3f8a5f", 1, "#58d19a"]);
  if (metric === "population_total") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, "#16324f", 2000, "#4a5f95", 4000, "#9db4e8"]);
  if (metric === "lst_median_c") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 25, "#16324f", 38, "#f97316", 50, "#ffd9a0"]);
  if (metric === "risk_score") return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, "#16324f", 50, "#e0a13c", 70, "#ed8b3a", 85, "#d84a35", 100, "#901d24"]);
  return withExcludedWater(["interpolate", ["linear"], ["coalesce", metricExpression(metric), 0], 0, "#16324f", 0.5, "#f97316", 1, "#c51f25"]);
};

export const RISK_LAYER = "risk-grid-fill";
