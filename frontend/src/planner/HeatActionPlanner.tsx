// Heat Action Planner (V4.0 competition module).
// 高温行动规划器：让用户按场景/年份/作业时段组合，读取冻结科研制品中
// 的真实站点观测统计，输出时段对比、更凉备选时段与通用防护参考。
// 所有数字来自 occupational 段（站点实测，非再分析、非预报）。
import { useMemo, useState } from "react";
import { CalendarClock, CircleAlert, MessageCircleQuestion, ShieldAlert, ShieldCheck } from "lucide-react";
import { useResearchDashboard } from "../research/api";
import { useI18n } from "../i18n/useI18n";
import { asOccupational, buildPlannerView, WINDOW_ORDER, type OccupationalContract, type WindowKey } from "./plannerData";

const YEARS = ["2023", "2024", "2025", "2026"];
const SCENARIOS = ["construction", "delivery", "event", "exercise"] as const;
type Scenario = (typeof SCENARIOS)[number];

/** Scenario framing lines; guidance itself is universal and non-medical. */
const SCENARIO_KEY: Record<Scenario, string> = {
  construction: "planner.scenario.construction",
  delivery: "planner.scenario.delivery",
  event: "planner.scenario.event",
  exercise: "planner.scenario.exercise",
};

function StatTile({ label, value, warn }: { label: string; value: string; warn?: boolean }) {
  return <div className="planner-stat"><span>{label}</span><strong className={warn ? "warn" : ""}>{value}</strong></div>;
}

export function HeatActionPlanner() {
  const { t } = useI18n();
  const dashboard = useResearchDashboard();
  const [year, setYear] = useState("2025");
  const [windowKey, setWindowKey] = useState<WindowKey>("afternoon");
  const [scenario, setScenario] = useState<Scenario>("construction");

  // Single pass: validate the occupational section, then build the view.
  const result = useMemo(() => {
    const payload = dashboard.data;
    if (!payload) return null;
    const occupational: OccupationalContract | null = asOccupational((payload as unknown as Record<string, unknown>).occupational);
    if (!occupational) return { error: "contract" as const };
    return { view: buildPlannerView(occupational, year, windowKey), occupational };
  }, [dashboard.data, year, windowKey]);

  if (dashboard.isLoading) {
    return <section id="planner" className="planner-section"><div className="planner-state"><span className="action-state-dot" />{t("research.loading")}</div></section>;
  }
  if (dashboard.isError || !result || "error" in result) {
    return <section id="planner" className="planner-section"><div className="planner-state planner-state-error"><CircleAlert size={16} />{t("planner.unavailable")}</div></section>;
  }

  const { view, occupational } = result;
  const stats = view.stats;
  const complete = stats != null && view.comparison.deltaMeanC != null;

  const askAgent = () => {
    const question = t("planner.agentQuestion", { window: view.windowLabel, year: view.year });
    window.dispatchEvent(new CustomEvent("heatsafe:agent-question", { detail: question }));
  };

  return <section id="planner" className="planner-section">
    <div className="section-title"><div><span className="eyebrow">{t("planner.eyebrow")}</span><h2>{t("planner.title")}</h2></div><span className="planner-flag">{t("planner.historicalFlag")}</span></div>
    <p className="planner-intro">{t("planner.intro")}</p>

    <div className="planner-controls">
      <div className="planner-control" role="group" aria-label={t("planner.year")}>
        <span className="planner-control-label"><CalendarClock size={13} />{t("planner.year")}</span>
        <div className="planner-pills">{YEARS.map((y) => <button key={y} aria-pressed={year === y} className={year === y ? "active" : ""} onClick={() => setYear(y)}>{y}</button>)}</div>
      </div>
      <div className="planner-control" role="group" aria-label={t("planner.window")}>
        <span className="planner-control-label">{t("planner.window")}</span>
        <div className="planner-pills">{WINDOW_ORDER.map((key) => <button key={key} aria-pressed={windowKey === key} className={windowKey === key ? "active" : ""} onClick={() => setWindowKey(key)}>{t(`planner.window.${key}` as Parameters<typeof t>[0])}</button>)}</div>
      </div>
      <div className="planner-control" aria-label={t("planner.scenario")}>
        <span className="planner-control-label">{t("planner.scenario")}</span>
        <select value={scenario} onChange={(event) => setScenario(event.target.value as Scenario)}>
          {SCENARIOS.map((s) => <option key={s} value={s}>{t(SCENARIO_KEY[s] as Parameters<typeof t>[0])}</option>)}
        </select>
      </div>
    </div>

    {!complete || view.unavailable.length > 0 ? <div className="planner-state planner-state-error" role="status"><CircleAlert size={16} />{t("planner.dataUnavailable")}</div> : <>
      <div className="planner-grid">
        <div className="planner-card">
          <div className="planner-card-head"><span className="eyebrow">{t("planner.selectedWindow")}</span><strong>{view.windowLabel} · {view.year}</strong></div>
          <div className="planner-stats">
            <StatTile label={t("planner.stat.mean")} value={`${stats!.mean_c!.toFixed(1)}°C`} />
            <StatTile label={t("planner.stat.peak")} value={`${stats!.peak_c != null ? stats!.peak_c.toFixed(1) : "—"}°C`} />
            <StatTile label={t("planner.stat.ge32")} value={stats!.hours_ge32 != null ? String(stats!.hours_ge32) : "—"} warn={(stats!.hours_ge32 ?? 0) > 150} />
            <StatTile label={t("planner.stat.ge35")} value={stats!.hours_ge35 != null ? String(stats!.hours_ge35) : "—"} warn={(stats!.hours_ge35 ?? 0) > 0} />
            <StatTile label={t("planner.stat.days")} value={stats!.n_complete_days != null ? String(stats!.n_complete_days) : "—"} />
          </div>
          <div className="planner-compare">
            {view.comparison.paired && view.comparison.deltaMeanC != null
              ? <p>{t("planner.comparePaired", {
                delta: (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2),
                baseline: t(`planner.window.${view.comparison.baselineKey}` as Parameters<typeof t>[0]),
                consistent: view.comparison.directionConsistentDays ?? "—",
                total: view.comparison.nPairedDays ?? "—",
              })}</p>
              : <p>{t("planner.compareDirect", {
                delta: (view.comparison.deltaMeanC != null ? (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2) : "—"),
                baseline: t(`planner.window.${view.comparison.baselineKey}` as Parameters<typeof t>[0]),
              })}</p>}
            {view.extremeDays != null && <p className="planner-extreme">{t("planner.extremeDays", { value: view.extremeDays })}</p>}
            {view.coolerAlternative && <p className="planner-cooler">{t("planner.coolerAlt", { window: view.coolerAlternative.label, delta: view.coolerAlternative.deltaMeanC.toFixed(2) })}</p>}
          </div>
        </div>
        <div className="planner-card">
          <div className="planner-card-head"><span className="eyebrow">{t("planner.rankingTitle")}</span></div>
          <div className="planner-ranking">{view.ranking.map((row) => {
            const max = Math.max(...view.ranking.map((r) => r.meanC ?? 0).filter((n) => Number.isFinite(n)), 1);
            const width = row.meanC == null ? 0 : Math.max(4, ((row.meanC - 24) / Math.max(max - 24, 1)) * 100);
            return <div key={row.key} className={`planner-rank-row ${row.selected ? "selected" : ""}`}>
              <span className="planner-rank-label">{t(`planner.window.${row.key}` as Parameters<typeof t>[0])} <small>{row.label}</small></span>
              <span className="planner-rank-bar"><i style={{ width: `${Math.min(width, 100)}%` }} /></span>
              <strong>{row.meanC != null ? `${row.meanC.toFixed(1)}°C` : t("planner.dataNA")}</strong>
            </div>;
          })}</div>
          <p className="planner-rank-note">{t("planner.rankingNote")}</p>
        </div>
      </div>

      <div className="planner-notes">
        <div className="planner-note planner-note-guidance">
          <h3><ShieldCheck size={15} />{t("planner.guidanceTitle")}</h3>
          <p className="planner-scenario-line">{t(`${SCENARIO_KEY[scenario]}Line` as Parameters<typeof t>[0])}</p>
          <ul>{(["g1", "g2", "g3", "g4", "g5"] as const).map((g) => <li key={g}>{t(`planner.guidance.${g}` as Parameters<typeof t>[0])}</li>)}</ul>
          <p className="planner-note-foot">{t("planner.guidanceFoot")}</p>
        </div>
        <div className="planner-note planner-note-limits">
          <h3><ShieldAlert size={15} />{t("planner.limitTitle")}</h3>
          <ul>
            {occupational.restrictions.map((restriction, index) => <li key={index}>{restriction}</li>)}
            <li>{t("planner.limitForecast")}</li>
            <li>{t("planner.limitSite")}</li>
          </ul>
          {occupational.truth_source && <p className="planner-provenance">{t("planner.truthSource", { source: occupational.truth_source })}</p>}
          <button className="planner-ask" type="button" onClick={askAgent}><MessageCircleQuestion size={15} />{t("planner.askAgent")}</button>
        </div>
      </div>
    </>}
  </section>;
}
