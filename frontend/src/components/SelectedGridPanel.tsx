import type { ReactNode } from "react";
import { ArrowDown } from "lucide-react";
import type { DemoGridDetail, GridActionPlan } from "../api/types";
import {
  displayGridCode,
  driverLabel,
  formatFraction,
  formatPercent,
  formatPopulation,
  formatScore,
  formatTemperature,
} from "../lib/format";
import { ContributionBars } from "./ContributionBars";
import { ActionPlanPanel } from "./ActionPlanPanel";
import { useI18n } from "../i18n/useI18n";

const Metric = ({ label, value }: { label: string; value: ReactNode }) => (
  <div className="raw-metric">
    <span>{label}</span>
    <strong>{value}</strong>
  </div>
);

function RiskGauge({ score, water }: { score: number | null; water: boolean }) {
  const clamped = water || score == null ? 0 : Math.max(0, Math.min(100, score));
  const r = 34;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);
  const stroke = water
    ? "var(--water)"
    : clamped >= 80
      ? "var(--heat-strong)"
      : clamped >= 65
        ? "var(--heat)"
        : clamped >= 45
          ? "var(--warn)"
          : "var(--green)";
  return (
    <div className="risk-gauge" aria-hidden="true">
      <svg viewBox="0 0 84 84" width="76" height="76">
        <circle cx="42" cy="42" r={r} fill="none" stroke="var(--soft2)" strokeWidth="7" />
        <circle
          cx="42"
          cy="42"
          r={r}
          fill="none"
          stroke={stroke}
          strokeWidth="7"
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          transform="rotate(-90 42 42)"
          className="risk-gauge-arc"
        />
      </svg>
      <span>{water ? "—" : formatScore(score)}</span>
    </div>
  );
}

export function SelectedGridPanel({
  grid,
  loading,
  actionPlan,
  actionLoading,
  actionError,
  simScore,
}: {
  grid: DemoGridDetail | null;
  loading?: boolean;
  actionPlan?: GridActionPlan | null;
  actionLoading?: boolean;
  actionError?: string | null;
  simScore?: number | null;
}) {
  const { locale, t } = useI18n();
  const isZh = locale === "zh-CN";
  if (loading)
    return (
      <aside className="panel selected-panel">
        <div className="skeleton large" />
        <div className="skeleton" />
        <div className="skeleton" />
      </aside>
    );
  if (!grid)
    return (
      <aside className="panel selected-panel empty">
        <h2>{t("grid.selectTitle")}</h2>
        <p>{t("grid.selectHelp")}</p>
      </aside>
    );

  const water = grid.analysis_status === "NON_URBAN_WATER";
  const showActionShortcut = !water && Boolean(actionPlan || actionLoading || actionError);
  const workingShare = Math.max(0, 1 - (grid.elderly_share || 0) - (grid.child_share || 0));
  const goToActions = () => {
    const actionSection = document.getElementById("action-plan");
    actionSection?.scrollIntoView({ behavior: "smooth", block: "start" });
    actionSection?.focus({ preventScroll: true });
  };

  return (
    <aside className="panel selected-panel" aria-live="polite">
      <div className="panel-kicker">
        <h2 className="grid-id" title={grid.grid_id}>
          {isZh ? `街区 ${displayGridCode(grid.grid_id)}` : `Cell ${displayGridCode(grid.grid_id)}`}
        </h2>
        <span className={`status-label ${water ? "water" : "land"}`}>
          {water ? t("grid.excludedWater") : t("grid.analyzableLand")}
        </span>
      </div>

      <div className="selected-risk">
        <RiskGauge score={grid.risk_score} water={water} />
        <div className="selected-risk-meta">
          <div className="percentile">
            <span>{t("grid.percentile")}</span>
            <strong>{water ? "N/A" : formatPercent(grid.risk_percentile_within_aoi)}</strong>
          </div>
          <div>
            <span>{t("grid.primaryDriver")}</span>
            <strong className="driver-inline">{driverLabel(grid.primary_driver, locale)}</strong>
          </div>
          {!water && simScore != null && grid.risk_score != null && Math.abs(simScore - grid.risk_score) >= 0.05 && (
            <div className="sim-delta-inline">
              {isZh ? "推演分" : "Simulated"} {simScore.toFixed(1)} (
              {simScore >= grid.risk_score ? "+" : "−"}
              {Math.abs(simScore - grid.risk_score).toFixed(1)})
            </div>
          )}
        </div>
      </div>

      {showActionShortcut && (
        <button className="action-jump" type="button" onClick={goToActions}>
          {t("actions.viewPriority")}
          <ArrowDown size={15} aria-hidden="true" />
        </button>
      )}

      <div className="section-heading compact">
        <span>{t("grid.context")}</span>
      </div>
      <div className="raw-grid context-grid">
        <Metric label={t("grid.population")} value={formatPopulation(grid.population_total, locale)} />
        <Metric label={t("grid.lst")} value={formatTemperature(grid.lst_median_c)} />
        <Metric label={t("grid.green")} value={formatPercent(grid.green_fraction_land)} />
        <Metric label={t("grid.elderly")} value={formatPercent(grid.elderly_share)} />
        <Metric label={t("grid.children")} value={formatPercent(grid.child_share)} />
        <Metric label={t("grid.working")} value={formatPercent(workingShare)} />
      </div>

      {!water && (
        <>
          <div className="section-heading">
            <span>{t("grid.decomposition")}</span>
            <small>{t("grid.points")}</small>
          </div>
          <ContributionBars
            values={[
              { label: t("grid.hazard"), value: grid.hazard_contribution_points, color: "var(--heat)" },
              { label: t("grid.exposure"), value: grid.exposure_contribution_points, color: "var(--warn)" },
              { label: t("grid.vulnerability"), value: grid.vulnerability_contribution_points, color: "var(--iris)" },
              { label: t("grid.adaptiveDeficit"), value: grid.adaptive_deficit_contribution_points, color: "var(--green)" },
            ]}
          />
        </>
      )}

      {!water && <ActionPlanPanel plan={actionPlan || null} loading={actionLoading} error={actionError} />}
      {water && <div className="water-note">{t("grid.waterNote")}</div>}

      <details className="technical-details">
        <summary>{t("grid.technicalDetails")}</summary>
        <div className="quality-grid">
          <Metric label={t("grid.ndvi")} value={formatFraction(grid.ndvi_median_land)} />
          <Metric label={t("grid.water")} value={formatPercent(grid.water_fraction_grid)} />
          <Metric
            label={t("grid.landsatQuality")}
            value={grid.landsat_quality_flag === "HIGH" ? t("grid.qualityHigh") : grid.landsat_quality_flag}
          />
          <Metric label={t("grid.landsatValid")} value={formatPercent(grid.lst_valid_fraction)} />
          <Metric
            label={t("grid.sentinelQuality")}
            value={grid.sentinel_quality_flag === "HIGH" ? t("grid.qualityHigh") : grid.sentinel_quality_flag}
          />
          <Metric label={t("grid.sentinelValid")} value={formatPercent(grid.sentinel_valid_fraction)} />
          <Metric
            label={t("grid.analysisReasons")}
            value={
              grid.analysis_reasons.length
                ? grid.analysis_reasons
                    .map((reason) => (reason === "WATER_EXCLUDED" ? t("grid.waterExcludedReason") : reason))
                    .join(", ")
                : "—"
            }
          />
        </div>
      </details>
    </aside>
  );
}
