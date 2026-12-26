// Heat Action Planner (V4.0 competition module).
// 高温行动规划器：让用户按场景/年份/作业时段组合，读取冻结科研制品中
// 的真实站点观测统计，输出时段对比、更凉备选时段与通用防护参考。
// 所有数字来自 occupational 段（站点实测，非再分析、非预报）。
import { useMemo, useState } from "react";
import { CalendarClock, CircleAlert, Download, MessageCircleQuestion, ShieldAlert, ShieldCheck } from "lucide-react";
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
  const { t, locale } = useI18n();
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
    // Structured hand-off: the drawer sends the question WITH the planner
    // context (year/window/scenario) so the agent answers from the frozen
    // contract instead of string-guessing. 结构化上下文，避免仅凭文本猜意图。
    const question = t("planner.agentQuestion", { window: view.windowLabel, year: view.year });
    window.dispatchEvent(new CustomEvent("heatsafe:agent-question", { detail: { question, planner: { year: view.year, window: windowKey, scenario } } }));
  };

  // Export Heat Action Brief — a self-contained printable HTML report built
  // ONLY from the frozen numbers currently displayed. No new computation, no
  // invented values; the same honest boundaries travel with the document.
  // 导出决策简报：仅使用当前已展示的冻结数字生成自包含 HTML，边界声明随文件走。
  const exportBrief = () => {
    const s = stats!;
    const esc = (v: unknown) => String(v ?? "—").replace(/&/g, "&amp;").replace(/</g, "&lt;");
    const isEn = locale === "en";
    const windowNames = { early: isEn ? "Early morning" : "清晨", standard: isEn ? "Standard" : "常规上午", afternoon: isEn ? "Afternoon" : "午后", late: isEn ? "Late afternoon" : "傍晚" } as const;
    const generatedAt = new Date().toISOString().replace("T", " ").slice(0, 16) + " UTC";
    const rows = view.ranking.map((row) => `<tr><td>${esc(windowNames[row.key])}</td><td>${esc(row.label)}</td><td><b>${row.meanC != null ? row.meanC.toFixed(1) + "°C" : "—"}</b></td><td>${row.selected ? (isEn ? "selected" : "当前所选") : ""}</td></tr>`).join("");
    const html = `<!doctype html><html lang="${isEn ? "en" : "zh-CN"}"><head><meta charset="utf-8"><title>HeatSafe Heat Action Brief — ${view.year} ${esc(view.windowLabel)}</title>
<style>body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;max-width:820px;margin:32px auto;padding:0 24px;color:#101828;background:#fff}h1{font-size:22px;margin:0 0 2px}h2{font-size:15px;margin:22px 0 8px;border-bottom:2px solid #e4e7ec;padding-bottom:6px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #d0d5dd;padding:7px 10px;text-align:left}.flag{display:inline-block;background:#fef0c7;color:#93370d;border:1px solid #f6c56b;padding:3px 10px;font-size:12px;font-weight:700;border-radius:3px}.meta{color:#667085;font-size:12px}.warn{background:#fef3f2;border-left:4px solid #e45858;padding:10px 14px;font-size:12.5px;line-height:1.6}.src{color:#475467;font-size:12px;line-height:1.6}code{background:#f2f4f7;padding:1px 5px;font-size:11px}</style></head><body>
<h1>HeatSafe 2030 · Heat Action Brief</h1>
<div class="meta">${isEn ? "Historical Heat Decision Support — generated" : "历史高温决策支持 —— 生成时间"}: ${generatedAt}</div>
<p><span class="flag">${isEn ? "HISTORICAL CASE STUDY · NOT A FORECAST" : "历史案例研究 · 非预报"}</span></p>
<h2>${isEn ? "1. Parameters" : "1. 参数"}</h2>
<table><tr><th>${isEn ? "Summer year" : "夏季年份"}</th><td>${esc(view.year)}</td></tr><tr><th>${isEn ? "Work window (Beijing time)" : "作业时段（北京时间）"}</th><td>${esc(windowNames[view.windowKey])} · ${esc(view.windowLabel)}</td></tr><tr><th>${isEn ? "Work scenario" : "作业场景"}</th><td>${esc(t(`${SCENARIO_KEY[scenario]}` as Parameters<typeof t>[0]))}</td></tr></table>
<h2>${isEn ? "2. Observed statistics of the selected window" : "2. 所选时段实测统计"}</h2>
<table><tr><th>${isEn ? "Metric" : "指标"}</th><th>${isEn ? "Value" : "数值"}</th></tr>
<tr><td>${isEn ? "Mean air temperature" : "平均气温"}</td><td><b>${s.mean_c!.toFixed(1)}°C</b></td></tr>
<tr><td>${isEn ? "Observed peak" : "观测峰值"}</td><td>${s.peak_c != null ? s.peak_c.toFixed(1) + "°C" : "—"}</td></tr>
<tr><td>${isEn ? "Hours ≥32°C (of window-hours)" : "≥32°C 小时数（占时段小时分母）"}</td><td>${s.hours_ge32 ?? "—"} / ${view.windowHourDenominator ?? "?"} h</td></tr>
<tr><td>${isEn ? "Hours ≥35°C" : "≥35°C 小时数"}</td><td>${s.hours_ge35 ?? "—"}</td></tr>
<tr><td>${isEn ? "Complete-day sample" : "完整日样本"}</td><td>${s.n_complete_days ?? "—"}</td></tr>
<tr><td>${isEn ? "Station days ≥35°C in the summer" : "该年站点 ≥35°C 极端日"}</td><td>${view.extremeDays ?? "—"}</td></tr></table>
<h2>${isEn ? "3. All four historical windows ranked by mean temperature" : "3. 四个历史时段按平均气温排序"}</h2>
<table><tr><th>${isEn ? "Window" : "时段"}</th><th>${isEn ? "Hours (BJT)" : "小时（北京时）"}</th><th>${isEn ? "Mean" : "均值"}</th><th></th></tr>${rows}</table>
<h2>${isEn ? "4. Comparison against the baseline window" : "4. 与基准时段对比"}</h2>
<p style="font-size:13px;line-height:1.7">${esc(isEn
      ? `Window-mean difference vs the ${view.comparison.baselineKey} window: ${view.comparison.deltaMeanC != null ? (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2) + "°C" : "—"}. ${view.comparison.paired ? `Day-paired contrast: ${view.comparison.directionConsistentDays}/${view.comparison.nPairedDays} days agreed in direction.` : "No day-paired contrast exists for this window (window-mean difference only)."} ${view.coolerAlternative ? `Historically coolest alternative: ${windowNames[view.coolerAlternative.key]} (${view.coolerAlternative.deltaMeanC.toFixed(2)}°C cooler on means).` : ""}`
      : `与${view.comparison.baselineKey === "early" ? "清晨" : "常规上午"}时段的窗口均值差：${view.comparison.deltaMeanC != null ? (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2) + "°C" : "—"}。${view.comparison.paired ? `逐日配对对照：${view.comparison.nPairedDays} 天中 ${view.comparison.directionConsistentDays} 天方向一致。` : "该时段无逐日配对对照（仅窗口均值直接比较）。"}${view.coolerAlternative ? `历史上最凉的备选时段：${windowNames[view.coolerAlternative.key]}（均值低 ${Math.abs(view.coolerAlternative.deltaMeanC).toFixed(2)}°C）。` : ""}`)}</p>
<h2>${isEn ? "5. Data boundaries (travel with this document)" : "5. 数据边界（随本文件携带）"}</h2>
<div class="warn">${esc(isEn
      ? "This brief is a HISTORICAL CASE STUDY built from frozen station observations. It is not a forecast for any future date. It contains no WBGT or any occupational heat-stress index, no humidity or radiation inputs, and no worker-level exposure data. Station-specific (Xiaoshan) — not transferable to other urban areas. A historically cooler window does not establish safe working conditions. For today's decisions, use official real-time weather and occupational-health guidance."
      : "本简报是基于冻结站点观测的历史案例研究，不构成对未来任何日期的预报。其中不含 WBGT 或任何职业热应激指数，没有湿度、辐射输入，也没有个体作业数据。站点专项统计（萧山），不可外推至其他城区。历史上更凉的时段不等于已证明安全。当日决策请以官方实时天气与职业卫生指导为准。" )}</div>
<h2>${isEn ? "6. Provenance" : "6. 数据来源"}</h2>
<p class="src">${isEn ? "Statistics source" : "统计来源"}: ${esc(occupational.truth_source)}<br/>
${isEn ? "Artifact" : "制品"}: <code>research_dashboard_v1_1.json</code> · ${esc(String(occupational.restrictions[0] || ""))}<br/>
${isEn ? "Disclosed restrictions" : "已披露限制"}: ${esc(occupational.restrictions.join(" · "))}</p>
<p class="meta">HeatSafe 2030 | Urban Climate Intelligence — Detect. Explain. Protect.</p>
</body></html>`;
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const url2 = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url2;
    link.download = `heatsafe-heat-action-brief-${view.year}-${windowKey}.html`;
    link.click();
    URL.revokeObjectURL(url2);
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
        <small className="planner-scenario-note">{t("planner.scenarioNote")}</small>
      </div>
    </div>

    {!complete || view.unavailable.length > 0 ? <div className="planner-state planner-state-error" role="status"><CircleAlert size={16} />{t("planner.dataUnavailable")}</div> : <>
      <div className="planner-grid">
        <div className="planner-card">
          <div className="planner-card-head"><span className="eyebrow">{t("planner.selectedWindow")}</span><strong>{view.windowLabel} · {view.year}</strong></div>
          <div className="planner-stats">
            <StatTile label={t("planner.stat.mean")} value={`${stats!.mean_c!.toFixed(1)}°C`} />
            <StatTile label={t("planner.stat.peak")} value={`${stats!.peak_c != null ? stats!.peak_c.toFixed(1) : "—"}°C`} />
            <StatTile label={t("planner.stat.ge32")} value={stats!.hours_ge32 != null ? `${stats!.hours_ge32} / ${view.windowHourDenominator ?? "?"} h${stats!.hours_ge32 != null && view.windowHourDenominator ? ` (${((stats!.hours_ge32 / view.windowHourDenominator) * 100).toFixed(0)}%)` : ""}` : "—"} warn={(stats!.hours_ge32 ?? 0) > 150} />
            <StatTile label={t("planner.stat.ge35")} value={stats!.hours_ge35 != null ? String(stats!.hours_ge35) : "—"} warn={(stats!.hours_ge35 ?? 0) > 0} />
            <StatTile label={t("planner.stat.days")} value={stats!.n_complete_days != null ? String(stats!.n_complete_days) : "—"} />
          </div>
          <p className="planner-denominator-note">{t("planner.denominatorNote", { days: stats!.n_complete_days ?? "—", hours: view.ranking.find((r) => r.key === windowKey)?.hours.length ?? "—", total: view.windowHourDenominator ?? "—" })}</p>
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
            {occupational.restrictions.map((restriction, index) => {
              // Frozen contract strings are English; render the UI-language
              // equivalent via fixed-index i18n keys, keep originals in the
              // provenance line below. 冻结契约原文英文，界面按语言渲染。
              const localized = t(`planner.restriction.${index}` as Parameters<typeof t>[0]);
              return <li key={index}>{typeof localized === "string" && !localized.startsWith("planner.restriction.") ? localized : restriction}</li>;
            })}
            <li>{t("planner.limitForecast")}</li>
            <li>{t("planner.limitSite")}</li>
          </ul>
          {occupational.truth_source && <p className="planner-provenance">{t("planner.truthSource", { source: occupational.truth_source })}</p>}
          <div className="planner-actions-row">
            <button className="planner-ask" type="button" onClick={askAgent}><MessageCircleQuestion size={15} />{t("planner.askAgent")}</button>
            <button className="planner-export" type="button" onClick={exportBrief} disabled={!complete}><Download size={15} />{t("planner.export")}</button>
          </div>
        </div>
      </div>
    </>}
  </section>;
}
