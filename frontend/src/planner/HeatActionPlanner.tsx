import { useMemo, useState } from "react";
import { CalendarClock, CircleAlert, Download, MessageCircleQuestion, ShieldAlert, ShieldCheck } from "lucide-react";
import { useResearchDashboard } from "../research/api";
import { useI18n } from "../i18n/useI18n";
import { asOccupational, buildPlannerView, WINDOW_ORDER, type OccupationalContract, type WindowKey } from "./plannerData";

const YEARS = ["2023", "2024", "2025", "2026"];
const SCENARIOS = ["construction", "delivery", "commute", "event", "exercise"] as const;
type Scenario = (typeof SCENARIOS)[number];

const SCENARIO_KEY: Record<Scenario, string> = {
  construction: "planner.scenario.construction",
  delivery: "planner.scenario.delivery",
  commute: "planner.scenario.commute",
  event: "planner.scenario.event",
  exercise: "planner.scenario.exercise",
};

function StatTile({ label, value, warn }: { label: string; value: string; warn?: boolean }) {
  return (
    <div className="planner-stat">
      <span>{label}</span>
      <strong className={warn ? "warn" : ""}>{value}</strong>
    </div>
  );
}

function WindowThermalChart({
  rows,
  windowNames,
}: {
  rows: Array<{ key: WindowKey; label: string; meanC: number | null; selected: boolean }>;
  windowNames: Record<WindowKey, string>;
}) {
  const ordered = WINDOW_ORDER.map((k) => rows.find((r) => r.key === k)).filter(
    (r): r is NonNullable<typeof r> => Boolean(r),
  );
  const vals = ordered.map((r) => r.meanC).filter((v): v is number => typeof v === "number");
  if (!vals.length) return null;
  const minT = 24;
  const maxT = Math.max(36, Math.ceil(Math.max(...vals) + 1.5));
  const W = 560;
  const H = 196;
  const padL = 44;
  const padR = 16;
  const padT = 18;
  const padB = 42;
  const slotW = (W - padL - padR) / ordered.length;
  const barW = Math.min(68, slotW * 0.56);
  const y = (t: number) => padT + (1 - (t - minT) / (maxT - minT)) * (H - padT - padB);

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="planner-chart-svg" role="img" aria-label="Work window mean temperatures">
      {[28, 32, 35].map((ref) =>
        ref >= minT && ref <= maxT ? (
          <g key={ref}>
            <line
              x1={padL}
              x2={W - padR}
              y1={y(ref)}
              y2={y(ref)}
              stroke={ref === 35 ? "var(--heat-strong)" : ref === 32 ? "var(--warn)" : "var(--line)"}
              strokeWidth={ref === 28 ? 1 : 1.1}
              strokeDasharray={ref === 28 ? undefined : "4 4"}
              opacity={ref === 28 ? 0.9 : 0.75}
            />
            <text
              x={padL - 7}
              y={y(ref) + 4}
              textAnchor="end"
              fontSize="11"
              fill={ref === 35 ? "var(--heat-strong)" : ref === 32 ? "var(--warn)" : "var(--muted)"}
            >
              {ref}°
            </text>
          </g>
        ) : null,
      )}
      {ordered.map((row, idx) => {
        const cx = padL + idx * slotW + slotW / 2;
        if (row.meanC == null) {
          return (
            <text key={row.key} x={cx} y={H - 22} textAnchor="middle" fontSize="11" fill="var(--muted-dim)">
              —
            </text>
          );
        }
        const top = y(row.meanC);
        const barH = Math.max(4, H - padB - top);
        const fill =
          row.meanC >= 33
            ? "var(--heat)"
            : row.meanC >= 31
              ? "var(--warn)"
              : row.meanC >= 29
                ? "var(--brand)"
                : "var(--green)";
        return (
          <g key={row.key}>
            <rect
              x={cx - barW / 2}
              y={top}
              width={barW}
              height={barH}
              rx="6"
              fill={fill}
              fillOpacity={row.selected ? 1 : 0.62}
              stroke={row.selected ? "var(--ink)" : "none"}
              strokeWidth={row.selected ? 2 : 0}
            />
            <text x={cx} y={top - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="var(--ink)">
              {row.meanC.toFixed(1)}°
            </text>
            <text x={cx} y={H - 22} textAnchor="middle" fontSize="12" fontWeight={row.selected ? "700" : "500"} fill="var(--ink)">
              {windowNames[row.key]}
            </text>
            <text x={cx} y={H - 6} textAnchor="middle" fontSize="10" fill="var(--muted-dim)">
              {row.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function HeatActionPlanner() {
  const { t, locale } = useI18n();
  const dashboard = useResearchDashboard();
  const [year, setYear] = useState("2025");
  const [windowKey, setWindowKey] = useState<WindowKey>("afternoon");
  const [scenario, setScenario] = useState<Scenario>("construction");

  const result = useMemo(() => {
    const payload = dashboard.data;
    if (!payload) return null;
    const occupational: OccupationalContract | null = asOccupational(
      (payload as unknown as Record<string, unknown>).occupational,
    );
    if (!occupational) return { error: "contract" as const };
    return { view: buildPlannerView(occupational, year, windowKey), occupational };
  }, [dashboard.data, year, windowKey]);

  if (dashboard.isLoading) {
    return (
      <section id="planner" className="planner-section">
        <div className="planner-state">
          <span className="action-state-dot" />
          {t("research.loading")}
        </div>
      </section>
    );
  }
  if (dashboard.isError || !result || "error" in result) {
    return (
      <section id="planner" className="planner-section">
        <div className="planner-state planner-state-error">
          <CircleAlert size={16} />
          {t("planner.unavailable")}
        </div>
      </section>
    );
  }

  const { view, occupational } = result;
  const stats = view.stats;
  const complete = stats != null && view.comparison.deltaMeanC != null;
  const isEn = locale === "en";
  const windowNames: Record<WindowKey, string> = {
    early: isEn ? "Early morning" : "清晨",
    standard: isEn ? "Standard" : "常规上午",
    afternoon: isEn ? "Afternoon" : "午后",
    late: isEn ? "Late afternoon" : "傍晚",
  };

  const askAgent = () => {
    const question = t("planner.agentQuestion", { window: view.windowLabel, year: view.year });
    window.dispatchEvent(
      new CustomEvent("heatsafe:agent-question", {
        detail: { question, planner: { year: view.year, window: windowKey, scenario } },
      }),
    );
  };

  const exportBrief = () => {
    const s = stats!;
    const esc = (v: unknown) => String(v ?? "—").replace(/&/g, "&amp;").replace(/</g, "&lt;");
    const generatedAt = new Date().toISOString().replace("T", " ").slice(0, 16) + " UTC";
    const rows = view.ranking
      .map(
        (row) =>
          `<tr><td>${esc(windowNames[row.key])}</td><td>${esc(row.label)}</td><td><b>${
            row.meanC != null ? row.meanC.toFixed(1) + "°C" : "—"
          }</b></td><td>${row.selected ? (isEn ? "Selected" : "当前所选") : ""}</td></tr>`,
      )
      .join("");
    const html = `<!doctype html><html lang="${isEn ? "en" : "zh-CN"}"><head><meta charset="utf-8"><title>HeatSafe 2030 · ${
      isEn ? "Heat Action Brief" : "高温行动简报"
    } (${view.year})</title>
<style>body{font-family:'PingFang SC','Microsoft YaHei UI',system-ui,sans-serif;max-width:820px;margin:36px auto;padding:0 28px;color:#0f2a2f;background:#f7faf9}h1{font-family:'STKaiti','KaiTi','Noto Serif SC',serif;font-size:28px;margin:0 0 6px;color:#0f2a2f}h2{font-size:15px;margin:26px 0 10px;border-bottom:1px solid #d5e0dd;padding-bottom:6px;color:#0f6a6e}.card{background:#fff;border:1px solid #dce5e2;border-radius:10px;padding:24px 28px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #dce5e2;padding:9px 12px;text-align:left}th{background:#f2f6f5}.flag{display:inline-block;background:#fdf1e7;color:#9b4a16;border:1px solid #f0cba8;padding:4px 12px;font-size:12px;font-weight:600;border-radius:999px;margin:8px 0 16px}.meta{color:#4a6368;font-size:12px}.warn{background:#fdf3ef;border-left:3px solid #c84a27;padding:12px 16px;font-size:12.5px;line-height:1.7;border-radius:0 6px 6px 0}.src{color:#4a6368;font-size:12px;line-height:1.7}</style></head><body><div class="card">
<h1>HeatSafe 2030 · ${isEn ? "Heat Action Brief" : "城市高温行动简报"}</h1>
<div class="meta">${isEn ? "Historical Heat Decision Support · generated" : "历史高温决策支持档案 · 生成时间"} ${generatedAt}</div>
<div class="flag">${isEn ? "Historical Case Study · Not a Forecast" : "历史实测案例 · 非未来预报"}</div>
<h2>${isEn ? "Scenario Parameters" : "分析参数"}</h2>
<table><tr><th>${isEn ? "Summer year" : "夏季年份"}</th><td>${esc(view.year)}</td></tr><tr><th>${
      isEn ? "Work window (Beijing time)" : "作业时段（北京时间）"
    }</th><td>${esc(windowNames[view.windowKey])} · ${esc(view.windowLabel)}</td></tr><tr><th>${
      isEn ? "Activity scenario" : "应用场景"
    }</th><td>${esc(t(`${SCENARIO_KEY[scenario]}` as Parameters<typeof t>[0]))}</td></tr></table>
<h2>${isEn ? "Observed Window Statistics" : "所选时段实测统计"}</h2>
<table><tr><th>${isEn ? "Metric" : "指标"}</th><th>${isEn ? "Value" : "数值"}</th></tr>
<tr><td>${isEn ? "Mean air temperature" : "平均气温"}</td><td><b>${s.mean_c!.toFixed(1)}°C</b></td></tr>
<tr><td>${isEn ? "Observed peak" : "观测峰值"}</td><td>${s.peak_c != null ? s.peak_c.toFixed(1) + "°C" : "—"}</td></tr>
<tr><td>${isEn ? "Hours ≥32°C (of window-hours)" : "≥32°C 小时数（占时段小时分母）"}</td><td>${s.hours_ge32 ?? "—"} / ${
      view.windowHourDenominator ?? "?"
    } h</td></tr>
<tr><td>${isEn ? "Hours ≥35°C" : "≥35°C 小时数"}</td><td>${s.hours_ge35 ?? "—"}</td></tr>
<tr><td>${isEn ? "Complete-day sample" : "完整日样本"}</td><td>${s.n_complete_days ?? "—"}</td></tr>
<tr><td>${isEn ? "Station days ≥35°C in the summer" : "该年站点 ≥35°C 极端日"}</td><td>${view.extremeDays ?? "—"}</td></tr></table>
<h2>${isEn ? "Four Windows Ranked by Mean Temperature" : "四个时段按平均气温排序"}</h2>
<table><tr><th>${isEn ? "Window" : "时段"}</th><th>${isEn ? "Hours (BJT)" : "小时（北京时）"}</th><th>${
      isEn ? "Mean" : "均值"
    }</th><th></th></tr>${rows}</table>
<h2>${isEn ? "Comparison Against Baseline Window" : "与基准时段对比"}</h2>
<p style="font-size:13px;line-height:1.7">${esc(
      isEn
        ? `Window-mean difference vs ${view.comparison.baselineKey}: ${
            view.comparison.deltaMeanC != null
              ? (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2) + "°C"
              : "—"
          }. ${
            view.comparison.paired
              ? `Day-paired contrast: ${view.comparison.directionConsistentDays}/${view.comparison.nPairedDays} days agreed in direction.`
              : "Direct window-mean comparison only (no day-paired contrast)."
          } ${
            view.coolerAlternative
              ? `Historically coolest alternative: ${windowNames[view.coolerAlternative.key]} (${view.coolerAlternative.deltaMeanC.toFixed(2)}°C cooler on means).`
              : ""
          }`
        : `与${view.comparison.baselineKey === "early" ? "清晨" : "常规上午"}时段的窗口均值差：${
            view.comparison.deltaMeanC != null
              ? (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2) + "°C"
              : "—"
          }。${
            view.comparison.paired
              ? `逐日配对对照：${view.comparison.nPairedDays} 天中 ${view.comparison.directionConsistentDays} 天方向一致。`
              : "该时段无逐日配对对照（仅窗口均值比较）。"
          }${
            view.coolerAlternative
              ? `历史上最凉备选时段：${windowNames[view.coolerAlternative.key]}（均值低 ${Math.abs(
                  view.coolerAlternative.deltaMeanC,
                ).toFixed(2)}°C）。`
              : ""
          }`,
    )}</p>
<h2>${isEn ? "Data Boundaries" : "数据边界声明"}</h2>
<div class="warn">${esc(
      isEn
        ? "This brief is a historical case study derived from frozen ground-station observations. It is not a forecast for any future date. It contains no WBGT or occupational heat-stress index, no humidity or radiation inputs, and no worker-level exposure data. Statistics are site-specific (Xiaoshan) and not transferable across districts. A historically cooler window does not guarantee safe working conditions. For live decisions, consult official real-time weather and occupational-health guidance."
        : "本简报是基于地面气象站历史观测的案例研究，不构成对未来任何日期的预报。不含 WBGT 或职业热应激指数，无湿度与辐射输入，亦无个体暴露数据。统计仅代表萧山观测站点，不可外推至其他城区。历史上更凉的时段不等于已证明作业安全。当日行动请以官方实时气象与职业卫生指导为准。",
    )}</div>
<h2>${isEn ? "Provenance" : "数据来源"}</h2>
<p class="src">${isEn ? "Statistics source" : "统计来源"}: ${esc(occupational.truth_source)}<br/>
${isEn ? "Disclosed restrictions" : "已披露限制"}: ${esc(occupational.restrictions.join(" · "))}</p>
<p class="meta">HeatSafe 2030 · Urban Heat Resilience Intelligence</p>
</div></body></html>`;
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const url2 = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url2;
    link.download = `heatsafe-action-brief-${view.year}-${windowKey}.html`;
    link.click();
    URL.revokeObjectURL(url2);
  };

  return (
    <section id="planner" className="planner-section">
      <div className="section-title">
        <div>
          <h2>{t("planner.title")}</h2>
          <p className="section-sub">{t("planner.intro")}</p>
        </div>
        <span className="planner-flag">{t("planner.historicalFlag")}</span>
      </div>

      <div className="planner-controls">
        <div className="planner-control" role="group" aria-label={t("planner.year")}>
          <span className="planner-control-label">
            <CalendarClock size={14} aria-hidden="true" />
            {t("planner.year")}
          </span>
          <div className="planner-pills">
            {YEARS.map((y) => (
              <button key={y} type="button" aria-pressed={year === y} className={year === y ? "active" : ""} onClick={() => setYear(y)}>
                {y}
              </button>
            ))}
          </div>
        </div>
        <div className="planner-control" role="group" aria-label={t("planner.window")}>
          <span className="planner-control-label">{t("planner.window")}</span>
          <div className="planner-pills">
            {WINDOW_ORDER.map((key) => (
              <button
                key={key}
                type="button"
                aria-pressed={windowKey === key}
                className={windowKey === key ? "active" : ""}
                onClick={() => setWindowKey(key)}
              >
                {t(`planner.window.${key}` as Parameters<typeof t>[0])}
              </button>
            ))}
          </div>
        </div>
        <div className="planner-control" aria-label={t("planner.scenario")}>
          <span className="planner-control-label">{t("planner.scenario")}</span>
          <select value={scenario} onChange={(event) => setScenario(event.target.value as Scenario)}>
            {SCENARIOS.map((s) => (
              <option key={s} value={s}>
                {t(SCENARIO_KEY[s] as Parameters<typeof t>[0])}
              </option>
            ))}
          </select>
          <small className="planner-scenario-note">{t("planner.scenarioNote")}</small>
        </div>
      </div>

      {!complete || view.unavailable.length > 0 ? (
        <div className="planner-state planner-state-error" role="status">
          <CircleAlert size={16} />
          {t("planner.dataUnavailable")}
        </div>
      ) : (
        <>
          <div className="planner-grid">
            <div className="planner-card">
              <div className="planner-card-head">
                <h3>{t("planner.selectedWindow")}</h3>
                <strong>
                  {view.windowLabel} · {view.year}
                </strong>
              </div>
              <div className="planner-stats">
                <StatTile label={t("planner.stat.mean")} value={`${stats!.mean_c!.toFixed(1)}°C`} />
                <StatTile label={t("planner.stat.peak")} value={`${stats!.peak_c != null ? stats!.peak_c.toFixed(1) : "—"}°C`} />
                <StatTile
                  label={t("planner.stat.ge32")}
                  value={
                    stats!.hours_ge32 != null
                      ? `${stats!.hours_ge32} / ${view.windowHourDenominator ?? "?"} h${
                          view.windowHourDenominator
                            ? ` (${((stats!.hours_ge32 / view.windowHourDenominator) * 100).toFixed(0)}%)`
                            : ""
                        }`
                      : "—"
                  }
                  warn={(stats!.hours_ge32 ?? 0) > 150}
                />
                <StatTile
                  label={t("planner.stat.ge35")}
                  value={stats!.hours_ge35 != null ? String(stats!.hours_ge35) : "—"}
                  warn={(stats!.hours_ge35 ?? 0) > 0}
                />
                <StatTile label={t("planner.stat.days")} value={stats!.n_complete_days != null ? String(stats!.n_complete_days) : "—"} />
                <StatTile
                  label={t("planner.stat.extremeDays")}
                  value={view.extremeDays != null ? (isEn ? `${view.extremeDays} d` : `${view.extremeDays} 天`) : "—"}
                  warn={(view.extremeDays ?? 0) >= 35}
                />
              </div>
              <p className="planner-denominator-note">
                {t("planner.denominatorNote", {
                  days: stats!.n_complete_days ?? "—",
                  hours: view.ranking.find((r) => r.key === windowKey)?.hours.length ?? "—",
                  total: view.windowHourDenominator ?? "—",
                })}
              </p>
              <div className="planner-compare">
                {view.comparison.paired && view.comparison.deltaMeanC != null ? (
                  <p>
                    {t("planner.comparePaired", {
                      delta: (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2),
                      baseline: t(`planner.window.${view.comparison.baselineKey}` as Parameters<typeof t>[0]),
                      consistent: view.comparison.directionConsistentDays ?? "—",
                      total: view.comparison.nPairedDays ?? "—",
                    })}
                  </p>
                ) : (
                  <p>
                    {t("planner.compareDirect", {
                      delta:
                        view.comparison.deltaMeanC != null
                          ? (view.comparison.deltaMeanC > 0 ? "+" : "") + view.comparison.deltaMeanC.toFixed(2)
                          : "—",
                      baseline: t(`planner.window.${view.comparison.baselineKey}` as Parameters<typeof t>[0]),
                    })}
                  </p>
                )}
                {view.extremeDays != null && <p className="planner-extreme">{t("planner.extremeDays", { value: view.extremeDays })}</p>}
                {view.coolerAlternative && (
                  <p className="planner-cooler">
                    {t("planner.coolerAlt", {
                      window: windowNames[view.coolerAlternative.key] || view.coolerAlternative.label,
                      delta: view.coolerAlternative.deltaMeanC.toFixed(2),
                    })}
                  </p>
                )}
              </div>
            </div>

            <div className="planner-card">
              <div className="planner-card-head">
                <h3>{t("planner.rankingTitle")}</h3>
              </div>
              <WindowThermalChart rows={view.ranking} windowNames={windowNames} />
              <div className="planner-ranking">
                {view.ranking.map((row) => {
                  const max = Math.max(...view.ranking.map((r) => r.meanC ?? 0).filter((n) => Number.isFinite(n)), 1);
                  const width = row.meanC == null ? 0 : Math.max(4, ((row.meanC - 24) / Math.max(max - 24, 1)) * 100);
                  return (
                    <div key={row.key} className={`planner-rank-row ${row.selected ? "selected" : ""}`}>
                      <span className="planner-rank-label">
                        {t(`planner.window.${row.key}` as Parameters<typeof t>[0])} <small>{row.label}</small>
                      </span>
                      <span className="planner-rank-bar">
                        <i style={{ width: `${Math.min(width, 100)}%` }} />
                      </span>
                      <strong>{row.meanC != null ? `${row.meanC.toFixed(1)}°C` : t("planner.dataNA")}</strong>
                    </div>
                  );
                })}
              </div>
              <p className="planner-rank-note">{t("planner.rankingNote")}</p>
            </div>
          </div>

          <div className="planner-notes">
            <div className="planner-note planner-note-guidance">
              <h3>
                <ShieldCheck size={16} aria-hidden="true" />
                {t("planner.guidanceTitle")}
              </h3>
              <p className="planner-scenario-line">{t(`${SCENARIO_KEY[scenario]}Line` as Parameters<typeof t>[0])}</p>
              <ul>
                {(["g1", "g2", "g3", "g4", "g5"] as const).map((g) => (
                  <li key={g}>{t(`planner.guidance.${g}` as Parameters<typeof t>[0])}</li>
                ))}
              </ul>
              <p className="planner-note-foot">{t("planner.guidanceFoot")}</p>
            </div>
            <div className="planner-note planner-note-limits">
              <h3>
                <ShieldAlert size={16} aria-hidden="true" />
                {t("planner.limitTitle")}
              </h3>
              <ul>
                {occupational.restrictions.map((restriction, index) => {
                  const localized = t(`planner.restriction.${index}` as Parameters<typeof t>[0]);
                  return (
                    <li key={index}>
                      {typeof localized === "string" && !localized.startsWith("planner.restriction.") ? localized : restriction}
                    </li>
                  );
                })}
                <li>{t("planner.limitForecast")}</li>
                <li>{t("planner.limitSite")}</li>
              </ul>
              {occupational.truth_source && (
                <p className="planner-provenance">{t("planner.truthSource", { source: occupational.truth_source })}</p>
              )}
              <div className="planner-actions-row">
                <button className="planner-ask" type="button" onClick={askAgent}>
                  <MessageCircleQuestion size={16} aria-hidden="true" />
                  {t("planner.askAgent")}
                </button>
                <button className="planner-export" type="button" onClick={exportBrief} disabled={!complete}>
                  <Download size={16} aria-hidden="true" />
                  {t("planner.export")}
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
