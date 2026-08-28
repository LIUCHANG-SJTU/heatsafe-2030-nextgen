import type { ReactNode } from "react";
import type { DemoGridDetail } from "../api/types";
import { driverLabel, formatFraction, formatPercent, formatPopulation, formatScore, formatTemperature } from "../lib/format";
import { ContributionBars } from "./ContributionBars";

const Metric = ({ label, value }: { label: string; value: ReactNode }) => <div className="raw-metric"><span>{label}</span><strong>{value}</strong></div>;

export function SelectedGridPanel({ grid, loading }: { grid: DemoGridDetail | null; loading?: boolean }) {
  if (loading) return <aside className="panel selected-panel"><div className="skeleton large" /><div className="skeleton" /><div className="skeleton" /></aside>;
  if (!grid) return <aside className="panel selected-panel empty"><span className="eyebrow">Selected Grid</span><h2>选择一个格网查看详情</h2><p>Click a 250 m cell on the map to inspect its real API record.</p></aside>;
  const water = grid.analysis_status === "NON_URBAN_WATER";
  return <aside className="panel selected-panel" aria-live="polite">
    <div className="panel-kicker"><span className="eyebrow">Selected Grid</span><span className={`status-pill ${water ? "water" : "land"}`}>{grid.analysis_status.replaceAll("_", " ")}</span></div>
    <h2 className="grid-id">{grid.grid_id}</h2>
    <div className="selected-risk"><div><span>Relative Risk</span><strong>{water ? "N/A" : formatScore(grid.risk_score)}</strong></div><div className="percentile"><span>Risk Percentile</span><strong>{formatPercent(grid.risk_percentile_within_aoi)}</strong></div></div>
    <div className="driver"><span>Primary Driver</span><strong>{driverLabel(grid.primary_driver)}</strong></div>
    <div className="raw-grid"><Metric label="Population" value={formatPopulation(grid.population_total)} /><Metric label="LST Median" value={formatTemperature(grid.lst_median_c)} /><Metric label="Green Fraction" value={formatPercent(grid.green_fraction_land)} /><Metric label="NDVI Median" value={formatFraction(grid.ndvi_median_land)} /><Metric label="Water Fraction" value={formatPercent(grid.water_fraction_grid)} /><Metric label="Children 0–14" value={formatPercent(grid.child_share)} /><Metric label="Older adults 65+" value={formatPercent(grid.elderly_share)} /></div>
    {!water && <><div className="section-heading"><span>Risk Decomposition</span><small>100 points</small></div><ContributionBars values={[{ label: "Hazard", value: grid.hazard_contribution_points, color: "#e0523f" }, { label: "Exposure", value: grid.exposure_contribution_points, color: "#d8902f" }, { label: "Vulnerability", value: grid.vulnerability_contribution_points, color: "#8666a7" }, { label: "Adaptive Capacity Deficit", value: grid.adaptive_deficit_contribution_points, color: "#2e8764" }]} /></>}
    {water && <div className="water-note">该格网水域占比 ≥ 50%，不参与城市热风险排名。<br /><span>Water / excluded from urban heat-risk ranking.</span></div>}
    <div className="quality-grid"><Metric label="Landsat Quality" value={grid.landsat_quality_flag} /><Metric label="Landsat Valid" value={formatPercent(grid.lst_valid_fraction)} /><Metric label="Sentinel Quality" value={grid.sentinel_quality_flag} /><Metric label="Sentinel Valid" value={formatPercent(grid.sentinel_valid_fraction)} /><Metric label="Analysis Reasons" value={grid.analysis_reasons.length ? grid.analysis_reasons.join(", ") : "—"} /></div>
  </aside>;
}
