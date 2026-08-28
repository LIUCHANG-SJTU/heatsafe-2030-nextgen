import type { FeatureCollection, Polygon } from "geojson";

export type MetricKey =
  | "risk_score"
  | "hazard_score"
  | "exposure_score"
  | "vulnerability_score"
  | "adaptive_capacity_gap"
  | "population_total"
  | "lst_median_c"
  | "green_fraction_land"
  | "water_fraction_grid";

export type Driver = "hazard" | "exposure" | "vulnerability" | "adaptive_capacity_deficit" | null;

export interface DemoSummary {
  demo_id: string;
  api_version: string;
  demo_revision: string;
  qa_contract_version: string;
  data_mode: "REAL" | "MIXED" | "FIXTURE";
  model_status: string;
  risk_scope: string;
  event: Record<string, unknown>;
  aoi: Record<string, any>;
  temporal_context: Record<string, any>;
  methods: Record<string, string>;
  weights: Record<string, number>;
  quality_summary: Record<string, any>;
  summary: {
    total_grid_count: number;
    analyzable_land_grid_count: number;
    water_excluded_grid_count: number;
    total_population_est: number;
    water_excluded_population_fraction: number;
    temporal_severity_score?: number;
    top_10_hotspots: Array<{ grid_id: string; risk_score: number; population_total: number }>;
    [key: string]: any;
  };
}

export interface DemoGridProperties {
  grid_id: string;
  analysis_status: string;
  analysis_reasons: string[];
  ranking_eligible: boolean;
  landsat_quality_flag: string;
  sentinel_quality_flag: string;
  lst_valid_fraction?: number | null;
  sentinel_valid_fraction?: number | null;
  risk_score: number | null;
  risk_percentile_within_aoi: number | null;
  hazard_score: number | null;
  exposure_score: number | null;
  vulnerability_score: number | null;
  adaptive_capacity_score: number | null;
  population_total: number;
  lst_median_c: number | null;
  green_fraction_land: number | null;
  water_fraction_grid: number;
  primary_driver: Driver;
  H: number | null;
  E: number | null;
  V: number | null;
  A: number | null;
}

export type DemoGridFeature = GeoJSON.Feature<Polygon, DemoGridProperties>;
export type DemoGridCollection = FeatureCollection<Polygon, DemoGridProperties>;

export interface DemoGridDetail extends DemoGridProperties {
  row: number;
  column: number;
  geometry: Record<string, any>;
  source_mode: string;
  population_age_0_14: number;
  population_age_65_plus: number;
  elderly_share: number;
  child_share: number;
  vulnerability_share_raw: number;
  ndvi_median_land: number | null;
  green_fraction_grid_legacy: number | null;
  sentinel_valid_fraction: number;
  lst_valid_fraction?: number | null;
  spatial_heat_score: number | null;
  temporal_severity_score: number;
  temporal_context_id: string;
  source_ids: string[];
  hazard_contribution_points: number | null;
  exposure_contribution_points: number | null;
  vulnerability_contribution_points: number | null;
  adaptive_deficit_contribution_points: number | null;
  methods: Record<string, string>;
  quality: Record<string, unknown>;
  provenance: Record<string, unknown>;
  temporal_context: Record<string, unknown> | null;
}
