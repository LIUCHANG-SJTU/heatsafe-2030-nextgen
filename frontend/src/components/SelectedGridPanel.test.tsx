import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { DemoGridDetail } from "../api/types";
import { SelectedGridPanel } from "./SelectedGridPanel";

const waterGrid = { grid_id: "M4B-R-5EEC8B7710-G-R00-C08", analysis_status: "NON_URBAN_WATER", analysis_reasons: ["WATER_EXCLUDED"], ranking_eligible: false, source_mode: "REAL", population_total: 22, population_age_0_14: 2, population_age_65_plus: 3, elderly_share: .1, child_share: .1, vulnerability_share_raw: .1, lst_median_c: 35, landsat_quality_flag: "HIGH", ndvi_median_land: null, green_fraction_land: null, green_fraction_grid_legacy: null, water_fraction_grid: .8, sentinel_valid_fraction: 1, sentinel_quality_flag: "HIGH", spatial_heat_score: null, temporal_severity_score: .5, hazard_score: null, exposure_score: null, vulnerability_score: null, adaptive_capacity_score: null, risk_score: null, risk_percentile_within_aoi: null, H: null, E: null, V: null, A: null, hazard_contribution_points: null, exposure_contribution_points: null, vulnerability_contribution_points: null, adaptive_deficit_contribution_points: null, primary_driver: null, temporal_context_id: "era5", source_ids: [], row: 0, column: 0, geometry: {}, methods: {}, quality: {}, provenance: {}, temporal_context: null } as DemoGridDetail;

describe("SelectedGridPanel", () => {
  it("renders water risk as N/A rather than zero", () => {
    render(<SelectedGridPanel grid={waterGrid} />);
    expect(screen.getByText("N/A")).toBeInTheDocument();
    expect(screen.getByText(/水域占比/)).toBeInTheDocument();
  });
});
