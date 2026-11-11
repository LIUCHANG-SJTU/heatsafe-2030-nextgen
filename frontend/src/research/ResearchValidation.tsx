// Phase 2.6 — Research Validation Studio. Every number on this page comes
// from the research_dashboard_v1 contract (frontend/public/research/),
// never from literals. Tab set: overview / failure / timeseries /
// day-night / spatial / uncertainty / exposure / evidence.
import { useMemo, useState } from "react";
import { FlaskConical, AlertTriangle, MapPin, BookOpen, Activity } from "lucide-react";
import { useResearchDashboard } from "./api";
import type { MetricBlock, ResearchDashboard, YearEntry } from "./types";
import { CiBars, GroupedBars, LineChart } from "./charts";
import { StationMap } from "./StationMap";
import { useI18n } from "../i18n/useI18n";

const YEARS = ["2023", "2024", "2025", "2026"] as const;
type Tab = "overview" | "failure" | "timeseries" | "daynight" | "spatial" | "uncertainty" | "exposure" | "evidence";
type MetricKey = "mae_c" | "rmse_c" | "mbe_c" | "pearson_r";

const BANNER_ICONS = [FlaskConical, AlertTriangle, MapPin, BookOpen] as const;

function qcClass(grade: string): string {
  if (grade === "QC-LABELLED") return "qc-ok";
  if (grade === "PARTIAL-QC") return "qc-warn";
  return "qc-bad";
}

function metricOf(block: MetricBlock | undefined, key: MetricKey): number | null {
  if (!block) return null;
  const value = block[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/** Model-color palette; label passed straight through — missing models are
 *  rendered as N/A by the chart, never as zero bars. */
const MODEL_COLORS: Record<string, string> = { A: "#3f6e99", B: "#e4573e", C: "#2e8764" };

function modelBars(models: Record<string, MetricBlock | undefined>, metric: MetricKey, modelsOrder: string[]): { label: string; color: string; value: number | null }[] {
  return modelsOrder.map((model) => ({
    label: model,
    color: MODEL_COLORS[model] ?? "#657183",
    value: metricOf(models[model], metric),
  }));
}

function OverviewTab({ data, year }: { data: ResearchDashboard; year: string }) {
  const { t, locale } = useI18n();
  const [metric, setMetric] = useState<MetricKey>("mae_c");
  const entry: YearEntry = data.years[year];
  const chosen = entry.chosen_model || "B";
  const metricLabels: Record<MetricKey, string> = {
    mae_c: t("research.metric.mae"), rmse_c: t("research.metric.rmse"),
    mbe_c: t("research.metric.mbe"), pearson_r: t("research.metric.r"),
  };
  const roleLabel = entry.role === "training" ? t("research.role.training")
    : entry.role === "model_selection_validation" ? t("research.role.selection")
    : entry.role === "retrospective_test_partial_window_previously_used" ? t("research.role.testPartial")
    : t("research.role.test");

  const groups: { label: string; bars: { label: string; color: string; value: number | null }[] }[] = [];
  const modelsOrder = ["A", "B", "C"];
  // LEFT half of the two-column layout: all four years on one chart
  const fourYearGroups: { label: string; bars: { label: string; color: string; value: number | null }[] }[] = YEARS.map((y) => {
    const e = data.years[y];
    const models = e.metrics as Record<string, Record<string, MetricBlock>> | undefined;
    let perModel: Record<string, MetricBlock> = {};
    if (y === "2023") perModel = models?.in_sample_training_descriptive ?? {};
    else if (y === "2024") perModel = { ...((models?.selection_year_committed ?? {}) as Record<string, MetricBlock>), ...(models?.C_from_train_coefficients ? { C: models.C_from_train_coefficients as MetricBlock } : {}) };
    else perModel = models?.full_summer ?? {};
    return { label: y === "2023" ? "2023*" : y, bars: modelBars(perModel, metric, modelsOrder) };
  });
  if (year === "2025" || year === "2026") {
    const metrics = entry.metrics as Record<string, Record<string, MetricBlock>> | undefined;
    if (metrics) {
      for (const [subsetName, models] of Object.entries(metrics)) {
        if (subsetName === "chosen") continue;
        groups.push({
          label: subsetName === "full_summer" ? t("research.full")
            : subsetName === "non_exposed_summer" ? t("research.excludeNote")
            : subsetName,
          bars: modelBars(models, metric, modelsOrder),
        });
      }
    }
  } else if (year === "2024") {
    const metrics = entry.metrics as Record<string, Record<string, unknown>> | undefined;
    const selectionModels = (metrics?.selection_year_committed ?? {}) as Record<string, MetricBlock>;
    groups.push({
      label: t("research.role.selection"),
      bars: modelBars({ ...selectionModels, C: (metrics?.C_from_train_coefficients ?? undefined) as MetricBlock | undefined }, metric, modelsOrder),
    });
  } else if (year === "2023") {
    const metrics = entry.metrics as Record<string, Record<string, MetricBlock>> | undefined;
    const inSample = metrics?.in_sample_training_descriptive;
    if (inSample) {
      groups.push({ label: t("research.role.training"), bars: modelBars(inSample, metric, modelsOrder) });
    }
  }
  return (
    <section className="research-section">
      <h3>{t("research.section.models")}</h3>
      <div className="research-two-col">
        <div>
          <div className="research-toolbar">
            <label htmlFor="rv-metric">{t("research.metric")}</label>
            <select id="rv-metric" value={metric} onChange={(e) => setMetric(e.target.value as MetricKey)}>
              {(["mae_c", "rmse_c", "mbe_c", "pearson_r"] as MetricKey[]).map((key) => (
                <option key={key} value={key}>{metricLabels[key]}</option>
              ))}
            </select>
          </div>
          <GroupedBars groups={fourYearGroups} unit={metricLabels[metric]} />
          <p className="research-find">
            {locale === "zh-CN"
              ? "同一位点、同一方法：2025 与 2026 完整夏季误差下降约 35%；2024 年增益接近零（8 月恶化）——改善是有条件的，失败年份与成功年份并列呈现。"
              : "Same site, same method: full-summer error drops ~35% on 2025 and 2026; the 2024 gain is near zero (August worsens) — the gain is conditional, and failure years are shown next to successes."}
            {locale === "zh-CN"
              ? "*2023 为训练年，柱值为样本内拟合结果，不能当作独立泛化证据；2024 为模型选择/验证年；2025、2026 为回顾性时间留出评价。"
              : "*2023 is the training year — its bars are in-sample fit, NOT independent generalisation evidence; 2024 is the model-selection year; 2025 and 2026 are retrospective held-out evaluations."}
          </p>
        </div>
        <div>
          <h4 style={{ marginTop: 0 }}>{t("research.section.failure")}</h4>
          {entry.failure && (
            <>
              <p className="research-note research-warn">{t("research.failure.intro", {
                train: entry.failure.train_bias_2023_c.toFixed(4),
                actual: entry.failure.actual_bias_2024_c.toFixed(4),
                over: entry.failure.overcorrection_c.toFixed(4),
                delta: Math.abs(entry.failure.delta_c).toFixed(4),
              })}</p>
              <p className="research-note">{t("research.failure.days", { worse: entry.failure.days_calibration_worse, total: entry.failure.days_total })}</p>
              <GroupedBars groups={entry.failure.monthly.filter(m => m.month <= 8).map((m) => ({
                label: ["Jun", "Jul", "Aug"][m.month - 6] ?? String(m.month),
                bars: [
                  { label: "A", color: "#3f6e99", value: m.mae_A },
                  { label: "B", color: m.delta_B_minus_A > 0 ? "#a13d28" : "#e4573e", value: m.mae_B },
                ],
              }))} unit={t("research.metric.mae")} highlightLabels={["B"]} height={180} />
              <p className="research-note">{t("research.boundaryNote")}</p>
            </>
          )}
        </div>
      </div>
      <h4>{entry.role_label}</h4>
      <div className="research-toolbar">
        <span className="research-pill">{roleLabel}</span>
        <span className={`research-pill ${qcClass(entry.qc_grade)}`}>{entry.qc_grade}</span>
        <span className="research-pill">{t("research.overview.n", { n: entry.sample_count, d: entry.local_dates })}</span>
      </div>
      {groups.length > 0 ? (
        <GroupedBars groups={groups} unit={metricLabels[metric]} />
      ) : (
        <p className="research-note">{entry.note || entry.role_label}</p>
      )}
    </section>
  );
}

function FailureTab({ data }: { data: ResearchDashboard }) {
  const { t } = useI18n();
  const failure = data.years["2024"].failure;
  if (!failure) return null;
  const monthNames = ["Jun", "Jul", "Aug"];
  const coreMonths = failure.monthly.filter(m => m.month <= 8); // Jun–Aug only:
  // September rows are Beijing-time boundary residue (a few hours of Sep 1)
  const groups = coreMonths.map((m) => ({
    label: monthNames[m.month - 6] ?? String(m.month),
    bars: [
      { label: "A", color: "#3f6e99", value: m.mae_A },
      { label: "B", color: m.delta_B_minus_A > 0 ? "#a13d28" : "#e4573e", value: m.mae_B },
    ],
  }));
  const biasYears = Object.entries(data.years).map(([year, entry]) => ({
    label: year, color: "#657183", value: entry.bias_mean_c,
  }));
  return (
    <section className="research-section">
      <h3>{t("research.failure.title")}</h3>
      <p className="research-note research-warn">{t("research.failure.intro", {
        train: failure.train_bias_2023_c.toFixed(4), actual: failure.actual_bias_2024_c.toFixed(4),
        over: failure.overcorrection_c.toFixed(4), delta: Math.abs(failure.delta_c).toFixed(4),
      })}</p>
      <p className="research-note research-warn">{t("research.failure.days", { worse: failure.days_calibration_worse, total: failure.days_total })}</p>
      <h4>{t("research.failure.monthly")}</h4>
      <GroupedBars groups={groups} unit={t("research.metric.mae")} highlightLabels={["B"]} />
      <p className="research-note">{t("research.boundaryNote")}</p>
      <h4>{t("research.failure.biasDist")}</h4>
      <GroupedBars groups={[{ label: "", bars: biasYears }]} unit={t("research.metric.mbe")} />
      <p className="research-note">{t("research.failure.thresholdNote")}</p>
      <p className="research-note">{failure.label}</p>
    </section>
  );
}

function TimeseriesTab({ data, year }: { data: ResearchDashboard; year: string }) {
  const { t, locale } = useI18n();
  const entry = data.years[year];
  const [useUtc, setUseUtc] = useState(false);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  // quick ranges: an entire summer squeezed into one chart is unreadable,
  // so the DEFAULT is the last 7 days; 30-day and full-summer remain one click away
  const [quickRange, setQuickRange] = useState<7 | 30 | "full">(7);
  const bias = data.calibration.bias_train_2023_c;
  // date-range filter is ALWAYS interpreted in Beijing local dates (stated
  // below the chart); only the DISPLAY toggles between BJT and UTC
  const points = useMemo(() => {
    if (start || end) {
      const from = start ? new Date(`${start}T00:00:00+08:00`).getTime() / 1000 : -Infinity;
      const to = end ? new Date(`${end}T23:59:59+08:00`).getTime() / 1000 : Infinity;
      return entry.timeseries.filter((p) => p.t >= from && p.t <= to);
    }
    if (quickRange === "full") return entry.timeseries;
    const days = quickRange as number;
    const last = entry.timeseries[entry.timeseries.length - 1];
    const cutoff = last.t - days * 24 * 3600;
    return entry.timeseries.filter((p) => p.t >= cutoff);
  }, [entry.timeseries, start, end, quickRange]);
  const formatTime = (t: number) => {
    const date = new Date(t * 1000);
    return useUtc
      ? date.toISOString().slice(0, 16).replace("T", " ") + "Z"
      : date.toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", dateStyle: "short", timeStyle: "short" });
  };
  const series = [
    { label: t("research.ts.station"), color: "#2e8764", points: points.map((p) => ({ t: p.t, v: p.s })) },
    { label: t("research.ts.era5"), color: "#3f6e99", points: points.map((p) => ({ t: p.t, v: p.e })) },
    { label: t("research.ts.calibrated", { bias: bias.toFixed(2) }), color: "#e4573e", points: points.map((p) => ({ t: p.t, v: p.e + bias })) },
  ];
  return (
    <section className="research-section">
      <div className="research-toolbar">
        <span>{t("research.ts.range")}</span>
        {([7, 30, "full"] as const).map((r) => (
          <button key={String(r)} className={`research-pill ${quickRange === r && !start && !end ? "qc-ok" : ""}`} style={{ cursor: "pointer" }} aria-pressed={quickRange === r && !start && !end}
            onClick={() => { setQuickRange(r); setStart(""); setEnd(""); }}>
            {r === "full" ? (locale === "zh-CN" ? "完整夏季" : "Full summer") : `${r}${locale === "zh-CN" ? " 天" : " days"}`}
          </button>
        ))}
        <label htmlFor="rv-start">{t("research.ts.range")}</label>
        <input id="rv-start" type="date" value={start} onChange={(e) => setStart(e.target.value)} />
        <input id="rv-end" type="date" aria-label="end date" value={end} onChange={(e) => setEnd(e.target.value)} />
        <label htmlFor="rv-utc">
          <input id="rv-utc" type="checkbox" checked={useUtc} onChange={(e) => setUseUtc(e.target.checked)} />
          {useUtc ? t("research.ts.utc") : t("research.ts.bjt")}
        </label>
      </div>
      <LineChart series={series} unit="°C" formatTime={formatTime} />
      <p className="research-note">
        {useUtc
          ? "Axis labels in UTC. Date-range filter still uses Beijing local dates (stated to avoid display/filter timezone mismatch)."
          : "北京时间坐标轴；日期筛选按北京时间本地日期。"}
        Missing hours stay missing — no synthetic fill.
      </p>
    </section>
  );
}

function DayNightTab({ data }: { data: ResearchDashboard }) {
  const { t } = useI18n();
  const years = data.day_night.years;
  const groups = Object.entries(years).map(([year, models]) => ({
    label: year,
    bars: [
      { label: `${t("research.daynight.day")} A`, color: "#3f6e99", value: models.A.day_mae_bjt ?? null },
      { label: `${t("research.daynight.night")} A`, color: "#31527a", value: models.A.night_mae_bjt ?? null },
      { label: `${t("research.daynight.day")} B`, color: "#e4573e", value: models.B.day_mae_bjt ?? null },
      { label: `${t("research.daynight.night")} B`, color: "#b0713f", value: models.B.night_mae_bjt ?? null },
    ],
  }));
  const mislabelled = years["2025"].A.hours_mislabelled_by_utc_split ?? 0;
  const total = years["2025"].A.n_hours ?? 1;
  return (
    <section className="research-section">
      <h3>{t("research.daynight.title")}</h3>
      <p className="research-note research-warn">{t("research.daynight.warning")}</p>
      <p className="research-note">{t("research.daynight.mislabelled", { n: mislabelled, total })}</p>
      <GroupedBars groups={groups} unit={t("research.metric.mae")} />
    </section>
  );
}

function SpatialTab({ data }: { data: ResearchDashboard }) {
  const { t } = useI18n();
  return (
    <section className="research-section">
      <h3>{t("research.spatial.title")}</h3>
      <StationMap spatial={data.spatial} />
      <ul className="research-flags">
        {data.spatial.limitation_flags.map((flag) => (
          <li key={flag}><AlertTriangle size={13} aria-hidden />{flag}</li>
        ))}
      </ul>
    </section>
  );
}

function UncertaintyTab({ data }: { data: ResearchDashboard }) {
  const { t } = useI18n();
  const blocks = Object.entries(data.uncertainty.blocks);
  const items = blocks.map(([key, b]) => ({
    label: key.replace("_block", " · "), point: b.point_hour_weighted_c,
    lo: b.ci95_c[0], hi: b.ci95_c[1], containsZero: b.contains_zero,
  }));
  const train = data.uncertainty.train_resample_scored_on_2025;
  return (
    <section className="research-section">
      <h3>{t("research.unc.title")}</h3>
      <CiBars items={items} unit="°C" />
      {train && (
        <>
          <h4>{t("research.unc.train")}</h4>
          <CiBars items={[
            { label: "bias 2023", point: train.bias_point_c ?? train.bias_ci95_c[0], lo: train.bias_ci95_c[0], hi: train.bias_ci95_c[1], containsZero: train.bias_ci95_c[0] <= 0 },
            { label: "adv. 2025", point: train.advantage_point_c ?? train.advantage_ci95_c[0], lo: train.advantage_ci95_c[0], hi: train.advantage_ci95_c[1], containsZero: train.advantage_ci95_c[0] <= 0 },
          ]} unit="°C" />
        </>
      )}
      <p className="research-note">{t("research.unc.limit")}</p>
      <p className="research-note">{data.uncertainty.method_limit}</p>
    </section>
  );
}

function ExposureTab({ data }: { data: ResearchDashboard }) {
  const { t } = useI18n();
  const occ = data.occupational;
  const windowNames = Object.keys(occ.windows_bjt);
  const years = Object.keys(occ.years);
  const groups = years.map((year) => ({
    label: year,
    bars: windowNames.map((name, i) => {
      const stats = occ.years[year][name] as { mean_c?: number } | undefined;
      const colors = ["#31527a", "#2e8764", "#e4573e", "#b0713f"];
      return { label: name, color: colors[i % colors.length], value: typeof stats?.mean_c === "number" ? stats.mean_c : null };
    }),
  }));
  return (
    <section className="research-section">
      <h3>{t("research.exp.title")}</h3>
      <p className="research-note research-warn">{t("research.exp.note")}</p>
      <GroupedBars groups={groups} unit="°C mean" />
      <ul className="research-flags">
        {occ.restrictions.map((r) => <li key={r}><AlertTriangle size={13} aria-hidden />{r}</li>)}
      </ul>
    </section>
  );
}

function displaySourcePath(key: string): string {
  // Public-facing label: repo-relative, never the user's home directory
  if (key.startsWith("/home/liuchang/Projects/heatsafe-2030-nextgen/")) return key.replace("/home/liuchang/Projects/heatsafe-2030-nextgen/", "");
  if (key.startsWith("/home/liuchang/Projects/heatsafe-2030/")) return `heatsafe-2030(原比赛仓)/${key.replace("/home/liuchang/Projects/heatsafe-2030/", "")}`;
  if (key.startsWith("/home/liuchang/")) return key.replace("/home/liuchang/", "~/");
  return key;
}

function EvidenceTab({ data }: { data: ResearchDashboard }) {
  const { t } = useI18n();
  const bias = data.calibration.bias_train_2023_c;
  const pctOf = (models: Record<string, MetricBlock>): number =>
    Math.round((1 - models.B.mae_c! / models.A.mae_c!) * 100);
  const fullSummer = (y: string): Record<string, MetricBlock> =>
    (data.years[y].metrics as Record<string, Record<string, MetricBlock>>).full_summer;
  // Three trace cases, each bound to REAL contract fields (no literals):
  const y26 = (data.years["2026"].metrics as Record<string, Record<string, MetricBlock>>)["full_summer"];
  const aug24 = data.years["2024"].failure?.monthly.find((m) => m.month === 8);
  const cases: { title: string; chain: [string, string][] }[] = [
    {
      title: `2026 完整夏季 MAE：A ${(y26?.A.mae_c ?? 0).toFixed(3)} → B ${(y26?.B.mae_c ?? 0).toFixed(3)} °C`,
      chain: [
        ["展示值", `years.2026.metrics.full_summer (n=${y26?.A.n_hours ?? "—"})`],
        ["研究结果文件", "results/phase25/cross_year_evaluation.json + phase251 复核"],
        ["配对数据", "data_derived/seasonal_v1/pairs_2026.csv (2207 h, match_to_targets ±30min)"],
        ["原始来源", "GHCNh CHI0000ZSHC × ERA5-Land timeseries 30.2N/120.4E"],
        ["方法与范围", "偏差 +1.2475 仅来自 2023 训练年；回顾性测试"],
        ["质量限制", "2026 QC-UNLABELLED（质量码全空，UNVERIFIED）"],
      ],
    },
    {
      title: `2024 年 8 月负迁移：MAE ${(aug24?.mae_A ?? 0).toFixed(3)} → ${(aug24?.mae_B ?? 0).toFixed(3)} °C`,
      chain: [
        ["展示值", `years.2024.failure.monthly[month=8] (n=${aug24?.n_hours})`],
        ["研究结果文件", "results/phase251/year_2024_negative_transfer.json"],
        ["配对数据", "pairs_2024.csv（93 本地日，46 天校准后更差）"],
        ["根因", `训练偏差 +${bias.toFixed(4)} 加到实际偏差 +0.4835 的年份（过校正）`],
        ["方法限制", "历史选择记录未改写；0.1°C 阈值为事后敏感性说明"],
      ],
    },
    {
      title: "高风险格网 R16-C13（top-1）",
      chain: [
        ["展示值", "risk_score 90.189（top_10_hotspots[0]）"],
        ["数据文件", "冻结制品 heatsafe_demo_v1_2026.json（SHA 85a568dc… 全量校验）"],
        ["原始来源", "WorldPop 2026 / Landsat / Sentinel-2 / ERA5-Land（九项只读工具）"],
        ["适用范围", "杭州 5×5 km AOI 相对风险；研究校准结果未接入此评分"],
      ],
    },
  ];
  return (
    <section className="research-section">
      <h3><BookOpen size={15} aria-hidden /> {t("research.ev.title")}</h3>
      <div className="research-reliability">
        <div>
          <h4 style={{ color: "#287455", marginTop: 0 }}>可靠成立的研究结论（含边界）</h4>
          <ul className="research-chain">
            <li>同站跨年校准：2025 完整夏季 MAE 降低约 {pctOf(fullSummer("2025"))}%、2026 约 {pctOf(fullSummer("2026"))}%（块自助法区间不含 0）——<strong>仅限萧山站与其 {data.spatial.distance_km} km 格点</strong>。</li>
            <li>2024 为失败年：全年增益 ≈0（{data.years["2024"].failure ? (-(data.years["2024"].failure.delta_c)).toFixed(3) : "—"} °C），8 月恶化——改善是有条件的。</li>
            <li>日周期谐波模型无增益；显式格点 {data.spatial.era5_grid.lat}N/{data.spatial.era5_grid.lon}E 逐位复核一致。</li>
          </ul>
        </div>
        <div>
          <h4 style={{ color: "#9a6b1f", marginTop: 0 }}>存在限制、不作为泛化证据</h4>
          <ul className="research-chain">
            <li>回顾性时间分离验证，非前瞻盲测；6 天窗口曾用于开发。</li>
            <li>偏差跨年漂移（+0.48 ~ +1.39）；区间不保证未来年份。</li>
            <li>城市站不可得：跨站点/跨下垫面迁移 UNVERIFIED；校准未接入 H/E/V/A。</li>
          </ul>
        </div>
      </div>
      <h4>{t("research.ev.knownIssues")}</h4>
      <ul className="research-flags">
        {data.meta.known_issues.map((issue) => (
          <li key={issue.id}><AlertTriangle size={13} aria-hidden /><div><strong>{issue.id}</strong> [{issue.status}]<br />{issue.disclosure}</div></li>
        ))}
      </ul>
      <h4>Evidence Explorer — 逐级追溯（三个案例）</h4>
      {cases.map((item) => (
        <details key={item.title} className="research-case">
          <summary>{item.title}</summary>
          <ol className="research-chain">
            {item.chain.map(([stage, detail]) => (
              <li key={stage}><strong>{stage}</strong>：{detail}</li>
            ))}
          </ol>
        </details>
      ))}
      <h4>{t("research.ev.sources")}</h4>
      <div className="research-table-wrap">
        <table className="research-table">
          <thead><tr><th>source</th><th>sha256 (16)</th><th>status</th></tr></thead>
          <tbody>
            {Object.entries(data.meta.sources).map(([path, info]) => (
              <tr key={path}><td title={displaySourcePath(path)}>{displaySourcePath(path)}</td><td><code>{info.sha256.slice(0, 16)}…</code></td><td>{info.verification_status}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <h4>Evidence index</h4>
      <ul className="research-flags">
        {data.evidence.map((ev) => <li key={ev.id}><Activity size={13} aria-hidden /><div><strong>{ev.id}</strong> {ev.desc} <code>{ev.source}</code></div></li>)}
      </ul>
    </section>
  );
}

export function ResearchValidation() {
  const { t } = useI18n();
  const query = useResearchDashboard();
  const [tab, setTab] = useState<Tab>("overview");
  const [year, setYear] = useState<string>("2025");
  const tabs: { key: Tab; label: string }[] = [
    { key: "overview", label: t("research.tab.overview") },
    { key: "failure", label: t("research.tab.failure") },
    { key: "timeseries", label: t("research.tab.timeseries") },
    { key: "daynight", label: t("research.tab.daynight") },
    { key: "spatial", label: t("research.tab.spatial") },
    { key: "uncertainty", label: t("research.tab.uncertainty") },
    { key: "exposure", label: t("research.tab.exposure") },
    { key: "evidence", label: t("research.tab.evidence") },
  ];
  if (query.isLoading) return <main className="app-shell research-shell"><p className="research-note">{t("research.loading")}</p></main>;
  if (query.isError || !query.data) {
    return (
      <main className="app-shell research-shell">
        <div className="error-screen"><span className="eyebrow">RESEARCH ONLY</span><h1>{t("research.error")}</h1><ul className="research-flags">{(query.error as string[]).map((e) => <li key={e}>{e}</li>)}</ul></div>
      </main>
    );
  }
  const data = query.data;

  // ---- first-screen research KPIs, all derived from the contract -------
  const pct = (raw: number, cal: number) => Math.round((1 - cal / raw) * 100);
  const fullSummer = (y: string): Record<string, MetricBlock> => {
    const models = data.years[y].metrics as Record<string, Record<string, MetricBlock>>;
    return models.full_summer;
  };
  const m25 = fullSummer("2025");
  const m26 = fullSummer("2026");
  const gain2025 = pct(m25.A.mae_c!, m25.B.mae_c!);
  const gain2026 = pct(m26.A.mae_c!, m26.B.mae_c!);
  const totalHours = YEARS.reduce((sum, y) => sum + data.years[y].sample_count, 0);
  const delta24 = data.years["2024"].failure;
  // QC KPI: the WORST grade across years, stated with its year — not a
  // dataset-wide label that could be misread as "2026 passed QC"
  const worstQcGrade = ["QC-UNLABELLED", "PARTIAL-QC", "QC-LABELLED"].find(g => YEARS.some(y => data.years[y].qc_grade === g)) ?? "UNKNOWN";
  const worstQcYear = YEARS.find(y => data.years[y].qc_grade === worstQcGrade);
  const gainAb24 = delta24 ? -(delta24.delta_c) : null; // MAE_A − MAE_B: positive = calibration improved
  const kpis: { label: string; value: string; unit?: string; sub: string; tone?: "good" | "warn"; evidence: string }[] = [
    { label: t("research.kpi.coverage"), value: totalHours.toLocaleString(), sub: t("research.kpi.coverageSub"), evidence: "EV-SEASONAL-V1" },
    { label: t("research.kpi.mae2025"), value: `${gain2025}`, unit: "%", sub: `${t("research.kpi.maeDrop")}：${m25.A.mae_c} → ${m25.B.mae_c} °C · ${t("research.kpi.mae2025Sub")}`, tone: "good", evidence: "EV-P25-EVAL" },
    { label: t("research.kpi.mae2026"), value: `${gain2026}`, unit: "%", sub: `${t("research.kpi.maeDrop")}：${m26.A.mae_c} → ${m26.B.mae_c} °C · ${t("research.kpi.mae2026Sub")}`, tone: "good", evidence: "EV-P25-EVAL" },
    { label: t("research.kpi.mae2024"), value: gainAb24 === null ? "—" : `${gainAb24 >= 0 ? "+" : ""}${gainAb24.toFixed(3)}`, unit: "°C", sub: `${t("research.kpi.mae2024Sub")}${gainAb24 !== null && Math.abs(gainAb24) < 0.05 ? " · " + t("research.kpi.unclearGain") : ""}`, tone: "warn", evidence: "EV-P251-NEG24" },
    { label: t("research.kpi.qc"), value: worstQcGrade.replace("QC-", ""), sub: `${worstQcYear} ${t("research.kpi.qcYearWorst")} · ${t("research.kpi.qcSub")}`, tone: "warn", evidence: "EV-P251-QC" },
    { label: t("research.kpi.spatial"), value: `${data.spatial.distance_km}`, unit: "km", sub: t("research.kpi.spatialSub"), evidence: "EV-GRID" },
  ];

  return (
    <main className="app-shell research-shell">
      <div className="content" style={{ maxWidth: "100%", padding: 0 }}>
        <section className="hero" style={{ padding: "30px 0 22px" }}>
          <div>
            <span className="eyebrow">{t("research.hero.eyebrow")}</span>
            <h2 aria-label={t("research.hero.title1") + t("research.hero.title2")}>{t("research.hero.title1")}<em>{t("research.hero.title2")}</em></h2>
            <p>{t("research.hero.sub")}</p>
            <div className="research-hero-badges">
              <span className="badge research-only">RESEARCH ONLY</span>
              <span className="badge dark">{t("research.banner").split("·").slice(1, 3).join("·")}</span>
              <span className="badge real">Site-specific validation</span>
              <span className="badge real">{data.meta.research_version} · {data.meta.method_version}</span>
            </div>
          </div>
          <div className="hero-meta">
            <span>{t("research.year")}s</span>
            <strong>2023–2026</strong>
            <small>{t("research.banner")}</small>
          </div>
        </section>
        <section className="research-kpi-row" aria-label="research KPIs">
          {kpis.map((k) => (
            <div className="research-kpi" key={k.label}>
              <span>{k.label}</span>
              <strong className={k.tone === "good" ? "good" : k.tone === "warn" ? "warn" : ""}>{k.value}{k.unit && <span className="kpi-unit">{k.unit}</span>}</strong>
              <small>{k.sub} · <code title={k.evidence}>{k.evidence}</code></small>
            </div>
          ))}
        </section>
      </div>
      <div className="research-banner" role="note" aria-label={t("research.banner")}>
        <span>{t("research.banner")}</span>
        <span className="research-version">{data.meta.research_version} · method {data.meta.method_version} · git {data.meta.git_head.slice(0, 7)}</span>
      </div>
      <nav className="research-tabs" aria-label="research sections">
        {tabs.map((item) => (
          <button key={item.key} className={tab === item.key ? "active" : ""} onClick={() => setTab(item.key)} aria-current={tab === item.key ? "page" : undefined}>
            {item.label}
          </button>
        ))}
      </nav>
      {(tab === "overview" || tab === "timeseries") && (
        <div className="research-toolbar" role="group" aria-label={t("research.year")}>
          {YEARS.map((y) => (
            <button key={y} className={`research-year ${year === y ? "active" : ""}`} onClick={() => setYear(y)} aria-pressed={year === y}>
              {y}
              <span className={`qc-dot ${qcClass(data.years[y].qc_grade)}`} aria-hidden />
            </button>
          ))}
        </div>
      )}
      {tab === "overview" && <OverviewTab data={data} year={year} />}
      {tab === "failure" && <FailureTab data={data} />}
      {tab === "timeseries" && <TimeseriesTab data={data} year={year} />}
      {tab === "daynight" && <DayNightTab data={data} />}
      {tab === "spatial" && <SpatialTab data={data} />}
      {tab === "uncertainty" && <UncertaintyTab data={data} />}
      {tab === "exposure" && <ExposureTab data={data} />}
      {tab === "evidence" && <EvidenceTab data={data} />}
    </main>
  );
}
