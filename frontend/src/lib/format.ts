import type { Locale } from "../i18n/types";

export const formatPopulation = (value: number | null | undefined, locale: Locale = "zh-CN") =>
  value == null ? "—" : new Intl.NumberFormat(locale === "zh-CN" ? "zh-CN" : "en-US", { maximumFractionDigits: 0 }).format(value);

export const formatScore = (value: number | null | undefined) => (value == null ? "—" : value.toFixed(1));
export const formatFraction = (value: number | null | undefined) => (value == null ? "—" : value.toFixed(2));
export const formatPercent = (value: number | null | undefined) => (value == null ? "—" : `${(value * 100).toFixed(1)}%`);
export const formatTemperature = (value: number | null | undefined) => (value == null ? "—" : `${value.toFixed(1)}°C`);

/** Convert internal cell keys like "M4B-R-5EEC8B7710-G-R16-C13" into a clean coordinate code ("R16-C13"). */
export const displayGridCode = (gridId: string | null | undefined): string => {
  if (!gridId) return "—";
  const match = gridId.match(/R\d+-C\d+/i);
  return match ? match[0].toUpperCase() : gridId;
};

/** Translate internal quality grades to readable civic wording (never exposing raw codes). */
export const qualityGradeLabel = (grade: string | null | undefined, locale: Locale = "zh-CN"): string => {
  if (grade === "QC-LABELLED") return locale === "zh-CN" ? "已核验" : "Verified";
  if (grade === "PARTIAL-QC") return locale === "zh-CN" ? "部分核验" : "Partial review";
  if (grade === "QC-UNLABELLED") return locale === "zh-CN" ? "待人工核验" : "Pending review";
  return locale === "zh-CN" ? "核验中" : "Pending";
};

const DRIVER_LABELS: Record<Locale, Record<string, string>> = {
  "zh-CN": {
    hazard: "热危险度主导",
    exposure: "人口暴露主导",
    vulnerability: "脆弱人群主导",
    adaptive_capacity_deficit: "绿荫缺口主导",
  },
  en: {
    hazard: "Thermal hazard dominant",
    exposure: "Population exposure dominant",
    vulnerability: "Vulnerable groups dominant",
    adaptive_capacity_deficit: "Cooling gap dominant",
  },
};
export const driverLabel = (driver: string | null, locale: Locale = "zh-CN") => DRIVER_LABELS[locale][driver || ""] || "—";

const METRIC_LABELS: Record<Locale, Record<string, string>> = {
  "zh-CN": {
    risk_score: "综合热风险",
    hazard_score: "热危险度",
    exposure_score: "人口暴露",
    vulnerability_score: "人群脆弱性",
    adaptive_capacity_gap: "绿荫缺口",
    population_total: "常住人口",
    lst_median_c: "地表温度",
    green_fraction_land: "绿地覆盖",
    water_fraction_grid: "水体占比",
  },
  en: {
    risk_score: "Heat Risk",
    hazard_score: "Hazard",
    exposure_score: "Exposure",
    vulnerability_score: "Vulnerability",
    adaptive_capacity_gap: "Cooling Gap",
    population_total: "Population",
    lst_median_c: "Surface Temp",
    green_fraction_land: "Green Cover",
    water_fraction_grid: "Water Share",
  },
};
export const metricLabel = (metric: string, locale: Locale = "zh-CN") => METRIC_LABELS[locale][metric] || metric;

const EVIDENCE_METRIC_LABELS: Record<Locale, Record<string, string>> = {
  "zh-CN": {
    risk_score: "热风险",
    risk_scale_max: "风险量表上限",
    risk_percentile_within_aoi: "风险分位",
    risk_percentile_percent: "风险分位",
    population_total: "人口",
    lst_median_c: "地表温度中位数",
    green_fraction_land: "绿地覆盖率",
    water_fraction_grid: "水体占比",
    hazard_score: "热危险度",
    exposure_score: "人口暴露",
    vulnerability_score: "脆弱性",
    adaptive_capacity_score: "绿荫适应力",
    hazard_contribution_points: "热危险度贡献",
    exposure_contribution_points: "人口暴露贡献",
    vulnerability_contribution_points: "脆弱性贡献",
    adaptive_deficit_contribution_points: "绿荫缺口贡献",
    elderly_share: "银发群体占比",
    child_share: "儿童占比",
    analysis_status: "分析状态",
    recommendation_status: "建议属性",
  },
  en: {
    risk_score: "Heat Risk",
    risk_scale_max: "Risk Scale Maximum",
    risk_percentile_within_aoi: "Risk Percentile",
    risk_percentile_percent: "Risk Percentile",
    population_total: "Population",
    lst_median_c: "Median Surface Temp",
    green_fraction_land: "Green Cover",
    water_fraction_grid: "Water Share",
    hazard_score: "Hazard",
    exposure_score: "Exposure",
    vulnerability_score: "Vulnerability",
    adaptive_capacity_score: "Cooling Capacity",
    hazard_contribution_points: "Hazard Contribution",
    exposure_contribution_points: "Exposure Contribution",
    vulnerability_contribution_points: "Vulnerability Contribution",
    adaptive_deficit_contribution_points: "Cooling Gap Contribution",
    elderly_share: "Older-adult Share",
    child_share: "Child Share",
    analysis_status: "Analysis Status",
    recommendation_status: "Advisory Basis",
  },
};
export const evidenceMetricLabel = (metric: string, fallback: string, locale: Locale = "zh-CN") =>
  EVIDENCE_METRIC_LABELS[locale][metric] || fallback;

const SOURCE_COMPONENT_LABELS: Record<Locale, Record<string, string>> = {
  "zh-CN": {
    RISK_MODEL: "风险模型",
    WORLDPOP: "WorldPop 人口数据",
    LANDSAT: "Landsat 9 热红外",
    LANDSAT_9: "Landsat 9 热红外",
    SENTINEL2: "Sentinel-2 光学影像",
    SENTINEL_2: "Sentinel-2 光学影像",
    ERA5_LAND: "ERA5-Land 再分析",
    GHCN_STATION: "地面气象站实测",
    ACTION_ENGINE: "行动优先级引擎",
    DEMO_REPOSITORY: "HeatSafe 数据仓库",
    LIVE_WEATHER: "Open-Meteo 实时气象",
  },
  en: {
    RISK_MODEL: "Risk Model",
    WORLDPOP: "WorldPop Population Data",
    LANDSAT: "Landsat 9 Thermal",
    LANDSAT_9: "Landsat 9 Thermal",
    SENTINEL2: "Sentinel-2 Optical",
    SENTINEL_2: "Sentinel-2 Optical",
    ERA5_LAND: "ERA5-Land Reanalysis",
    GHCN_STATION: "Ground Station Records",
    ACTION_ENGINE: "Action Priority Engine",
    DEMO_REPOSITORY: "HeatSafe Data Repository",
    LIVE_WEATHER: "Open-Meteo Live Feed",
  },
};
export const sourceComponentLabel = (source: string, locale: Locale = "zh-CN") =>
  SOURCE_COMPONENT_LABELS[locale][source] || source;
