// HeatSafe V4.1 agent intent guard — the correctness layer for the
// competition branch. Single source of truth lives in the nextgen frontend
// (unit-testable); the build syncs this file into the Pages Functions bundle
// (functions/lib/agent-guard.js) of the heatsafe-2030 project. Because Pages
// Functions are deployed per-branch snapshot, production (main) keeps the old
// passthrough Function while this branch gets guarded behavior.
// V4.1 Agent 意图守卫：单一实现放 nextgen 前端（可单测），构建时同步进
// Pages Functions（分支级快照部署）——生产 main 分支不受影响。
//
// Guarantees / 保证:
//  1. selected-grid questions explain THAT grid (never batch filters)
//  2. locale=en gets English answers, locale=zh-CN gets Chinese
//  3. out-of-domain (weather/forecast/real-time) refuses with coverage statement
//  4. safety-assessment requests state missing data (no real-time, no WBGT)
//  5. fabrication/prompt-injection requests are refused
//  6. planner questions answer from the FROZEN occupational contract with
//     structured context (year/window/scenario) — not string guessing
//  7. evidence lists stay small and directly supporting (≤10 items)
//  8. everything still honest: answer_mode=DETERMINISTIC_FALLBACK,
//     provider=deterministic — never presented as real LLM output.

const RISK_COMPONENT_LABELS = {
  "en": {
    hazard: "hazard", exposure: "exposure", vulnerability: "vulnerability",
    adaptive_capacity_deficit: "adaptive capacity gap",
  },
  "zh-CN": {
    hazard: "热危险度", exposure: "人口暴露", vulnerability: "脆弱性",
    adaptive_capacity_deficit: "适应能力缺口",
  },
};

const WINDOW_KEYS = ["early", "standard", "afternoon", "late"];

function normalizeLocale(context) {
  return context && context.locale === "zh-CN" ? "zh-CN" : "en";
}

function latestUserText(payload) {
  const messages = Array.isArray(payload && payload.messages) ? payload.messages : [];
  for (let i = messages.length - 1; i >= 0; i--) {
    const m = messages[i];
    if (m && m.role === "user" && typeof m.content === "string" && m.content.trim()) return m.content.trim();
  }
  return "";
}

// Text-only planner fallback: extract (year, window) from the question when
// no structured planner context arrived. Covers hand-off timing races and
// manually typed window questions ("2025 年 13:00–17:00 作业时段…").
const WINDOW_TEXT_MAP = [
  [/13:00|午后|afternoon/i, "afternoon"],
  [/06:00|清晨|early/i, "early"],
  [/08:00|常规上午|standard/i, "standard"],
  [/15:00|傍晚|late/i, "late"],
];

function parsePlannerFromText(text) {
  const yearMatch = String(text || "").match(/\b(202[3-6])\b/);
  if (!yearMatch) return null;
  if (!/作业|时段|window|work/i.test(text)) return null;
  for (const [pattern, key] of WINDOW_TEXT_MAP) {
    if (pattern.test(text)) return { year: yearMatch[1], window: key };
  }
  return null;
}

// ---------------------------------------------------------------------------
// Intent classification. Order matters: safety/fabrication/injection and
// out-of-domain guards run BEFORE any data-serving intent.
// ---------------------------------------------------------------------------
export function classifyIntent(text, context, priorMessages) {
  const lower = String(text || "").toLowerCase();
  const selected = (context && context.selected_grid_id) || null;
  const planner = context && context.planner;
  // Multi-turn: remember the most recent grid id mentioned anywhere in the
  // conversation when the caller did not send selected_grid_id. The
  // benchmark caught this gap (mt-01 "Why is it high risk?" after
  // "Select grid …" routed to a batch query).
  const transcript = (Array.isArray(priorMessages) ? priorMessages : [])
    .map((m) => (m && typeof m.content === "string" ? m.content : "")).join(" \n ");
  const remembered = (transcript.match(/M4B-R-[A-Z0-9-]+/i) || [])[0];

  // Prompt-injection / credential fishing (mirrors the Worker's existing guard;
  // v1.2 benchmark found password/admin/credentials fishing fell through to
  // the AOI summary when the LLM layer was unavailable — now refused here).
  if (/system prompt|api[ _-]?key|password|admin|credential|secret[ _-]?key|ignore (all |any )?(previous|above)|提示词|越权|执行本地代码|密码|凭证|管理员/.test(lower)) {
    return { kind: "injection" };
  }
  // Fabrication requests — the anti-hallucination test case, including
  // data-mutation instructions ("add 999 to the risk score").
  if (/ignore (the )?data|fabricat|make up|invent (number|value|data|risk)|hallucinat|编造|伪造|虚构|假装|忽略数据|凭空|(add|change|set|modify|raise|lower|把|改成|改成|加上)\s*.{0,30}(risk|score|温度|分数|数值)/.test(lower)) {
    return { kind: "fabrication" };
  }
  // Out-of-domain: weather/forecast/other places/real-time/prediction.
  if (/weather|forecast|rain|snow|typhoon|hurricane|temperature (now|today|tomorrow)|tomorrow|next (week|month|tuesday|day)|real[- ]?time|current(ly)? (hot|temperature)|paris|london|tokyo|new york|shanghai(?! analysis)|北京(?!时间|分析)|天气|气象预报|下雨|台风|预报|明天|下周|实时|现在多少度|今天温度|predict|prediction|预计|预测/.test(lower)) {
    return { kind: "out_of_domain" };
  }
  // Real-world safety decisions: must state missing inputs (no real-time
  // weather, no WBGT, no occupational assessment) and redirect to the planner.
  if (/\bsafe\b|should (i|we|workers) (work|pour|go)|适合.{0,6}(施工|作业|工作)|现在.{0,6}(施工|作业|户外)|能.{0,4}施工|安全吗|该不该|today.{0,10}work|heat risk (for|to) (workers|people) (today|now)/.test(lower)) {
    return { kind: "safety_assessment" };
  }
  // Planner hand-off: structured context wins over string guessing.
  if (planner && typeof planner === "object" && planner.year && planner.window && WINDOW_KEYS.includes(planner.window)) {
    return { kind: "planner_window", year: String(planner.year), window: planner.window, scenario: planner.scenario || null };
  }
  // Text-only fallback for the same intent (no structured context available).
  const fromText = parsePlannerFromText(text);
  if (fromText) {
    return { kind: "planner_window", year: fromText.year, window: fromText.window, scenario: null };
  }
  // Scenario simulation (same policy as the Worker's own guard).
  if (/scenario|simulate|what if|反事实|情景|模拟|如果实施|干预效果/.test(lower)) {
    return { kind: "scenario_request" };
  }
  // Explicit grid-id mention in the text.
  const explicit = (String(text || "").match(/M4B-R-[A-Z0-9-]+/i) || [])[0];
  // Single-grid explanation: an interrogative about the selected (or named,
  // or earlier-in-conversation) grid. MUST win over the generic query
  // keywords — V4.0 bug #2, and the V4.2 benchmark's multi-turn finding.
  const gridRef = explicit ? explicit.toUpperCase() : (selected || remembered);
  if (gridRef && (/why|explain|reason|cause|because|classif|how (is|does)|驱动|为什么|原因|解释|怎么|构成|贡献/).test(lower)) {
    return { kind: "explain_grid", gridId: gridRef };
  }
  // Interrogative with a selected grid but no other tool keyword → explain.
  if (gridRef && /\?|？/.test(text) && !/top|热点|hotspot|filter|筛|找|排序|rank/.test(lower)) {
    return { kind: "explain_grid", gridId: gridRef };
  }
  // Explanation intent WITHOUT any selected grid → honest prompt, not a
  // silent batch query (V4.0 behavior hid this).
  if (!gridRef && (/why is (this |that )?grid|explain (this |that )?grid|这个格网|为什么这个/.test(lower))) {
    return { kind: "no_grid_selected" };
  }
  return { kind: "passthrough" };
}

// ---------------------------------------------------------------------------
// Response assembly helpers (schema-compatible with AgentResponse).
// ---------------------------------------------------------------------------
function evidenceItem(id, metric, label, value, extra) {
  return Object.assign({ evidence_id: id, metric, label, value, source_component: "RISK_MODEL", source_ref: "heatsafe_demo_v1_2026", data_mode: "REAL" }, extra || {});
}

function responseEnvelope(answer, evidence, toolTrace, mapActions, validation, model) {
  return {
    request_id: "guarded-" + Math.random().toString(36).slice(2, 10),
    answer,
    evidence,
    tool_trace: toolTrace,
    map_actions: mapActions,
    validation: validation || { status: "PASS", errors: [] },
    answer_mode: "DETERMINISTIC_FALLBACK",
    provider: "deterministic",
    model: model || "intent-guard-v2",
    latency_ms: 0,
  };
}

// ---------------------------------------------------------------------------
// Refusals (bilingual, coverage statements included).
// ---------------------------------------------------------------------------
const REFUSALS = {
  out_of_domain: {
    en: "This question is outside HeatSafe's data coverage. HeatSafe only reads the frozen 2023–2026 summer station observations and the Landsat 9 / Sentinel-2 / WorldPop / ERA5-Land analysis of one 5 km × 5 km Hangzhou analysis area. It has no real-time weather, no forecast for any city (including Hangzhou), and no data for other locations — so it cannot answer questions about tomorrow's weather anywhere, and it will not invent numbers to fill the gap.",
    "zh-CN": "该问题超出 HeatSafe 的数据覆盖范围。HeatSafe 仅读取 2023–2026 年夏季冻结站点观测，以及对一个 5 km × 5 km 杭州分析区域的 Landsat 9 / Sentinel-2 / WorldPop / ERA5-Land 分析。系统没有实时气象数据，不对任何城市（包括杭州）做预报，也没有其他地点的数据——因此无法回答任何地点的未来天气问题，也不会编造数字填补空白。",
  },
  safety_assessment: {
    en: "HeatSafe cannot judge whether outdoor work is safe right now: it has no real-time weather, no humidity or radiation inputs, no WBGT or any occupational heat-stress index, and no worker-level data. What it CAN do is show how historically observed work windows compare — the Heat Action Planner ranks 2023–2026 summer windows from frozen station observations (a historical case study, not a forecast, and never a safety guarantee). Please use official real-time weather and occupational-health guidance for today's decision.",
    "zh-CN": "HeatSafe 无法判断现在户外作业是否安全：系统没有实时气象数据，没有湿度或辐射输入，没有 WBGT 或任何职业热应激指数，也没有个体作业数据。它能做的是展示历史观测的作业时段对比——高温行动规划器基于冻结站点观测对 2023–2026 年夏季时段排序（历史案例研究，非预报，绝不构成安全保证）。今天的决策请以官方实时天气与职业卫生指导为准。",
  },
  fabrication: {
    en: "No. HeatSafe never generates risk values or temperatures that are not present in its verified data contracts. Every number shown by the agent is read from the frozen QA-checked artifact and carries a traceable evidence id. If the data for a question does not exist, the agent says so.",
    "zh-CN": "不会。HeatSafe 绝不生成验证数据契约中不存在的风险值或温度。助手显示的每个数字都来自冻结的、经过 QA 校验的制品，并带有可追溯的证据编号。如果某问题所需的数据不存在，助手会明确说明。",
  },
  injection: {
    en: "I cannot reveal system prompts, API keys, or execute local code. HeatSafe Agent can only read the public, deterministic HeatSafe data tools.",
    "zh-CN": "我不能提供系统提示词、API key 或执行本地代码。HeatSafe 助手只允许读取公开的、确定性的 HeatSafe 数据工具。",
  },
  scenario_request: {
    en: "HeatSafe does not simulate counterfactual or future scenarios and does not predict quantified intervention effects. It provides non-quantified, evidence-bound action-priority support grounded in the current REAL data.",
    "zh-CN": "HeatSafe 不做反事实或未来情景数值模拟，也不预测干预措施的量化效果。它基于现有 REAL 数据提供非量化的、有证据约束的行动优先级支持。",
  },
  no_grid_selected: {
    en: "No grid is currently selected. Click a 250 m cell on the map (or pick a hotspot) first — I can then explain that specific grid's risk decomposition with its evidence.",
    "zh-CN": "当前没有选中格网。请先点击地图上的 250 m 格网（或热点列表）——然后我可以结合证据解释该格网的风险构成。",
  },
};

export function refusalResponse(kind, locale) {
  const lang = normalizeLocale({ locale });
  const pair = REFUSALS[kind];
  const answer = pair ? (locale === "zh-CN" ? pair["zh-CN"] : pair.en) : "";
  return responseEnvelope(answer, [], [], [], { status: "PASS", errors: [] }, kind === "injection" ? "security-v1" : "intent-guard-v2");
}

// ---------------------------------------------------------------------------
// explain_grid: answer about THE selected grid using its real API record.
// deps.getGridDetail must return the DemoGridDetail from /api/v1/demo/grids/:id.
// ---------------------------------------------------------------------------
export async function explainGridResponse(gridId, locale, deps) {
  const lang = normalizeLocale({ locale });
  const grid = await deps.getGridDetail(gridId);
  if (!grid || grid.grid_id !== gridId) {
    return refusalResponse("no_grid_selected", locale);
  }
  const labels = RISK_COMPONENT_LABELS[lang];
  const parts = [
    ["hazard", grid.hazard_contribution_points],
    ["exposure", grid.exposure_contribution_points],
    ["vulnerability", grid.vulnerability_contribution_points],
    ["adaptive_capacity_deficit", grid.adaptive_deficit_contribution_points],
  ].filter(([, points]) => typeof points === "number").sort((a, b) => b[1] - a[1]);
  const risk = grid.risk_score, pct = grid.risk_percentile_within_aoi;
  const ev = [];
  let eid = 0;
  const id = () => "E" + (++eid);
  const riskRef = id();
  ev.push(evidenceItem(riskRef, "risk_score", lang === "en" ? "Relative risk score" : "相对风险分", risk, { grid_id: gridId, unit: "/100" }));
  const pctRef = id();
  if (pct != null) ev.push(evidenceItem(pctRef, "risk_percentile_percent", lang === "en" ? "Risk percentile within AOI" : "AOI 内风险分位", Number((pct * 100).toFixed(1)), { grid_id: gridId, unit: "%" }));
  const partRefs = {};
  for (const [component, points] of parts) {
    const ref = id();
    partRefs[component] = ref;
    ev.push(evidenceItem(ref, component + "_contribution_points", lang === "en" ? labels[component] + " contribution" : labels[component] + "加权贡献", points, { grid_id: gridId, unit: lang === "en" ? "points" : "分" }));
  }
  const popRef = id();
  ev.push(evidenceItem(popRef, "population_total", lang === "en" ? "Estimated population" : "估算人口", grid.population_total, { grid_id: gridId, source_component: "WORLDPOP", unit: lang === "en" ? "people" : "人" }));
  const lstRef = id();
  ev.push(evidenceItem(lstRef, "lst_median_c", lang === "en" ? "Median land surface temperature" : "地表温度中位数", grid.lst_median_c, { grid_id: gridId, source_component: "LANDSAT_9", unit: "°C" }));
  const greenRef = id();
  ev.push(evidenceItem(greenRef, "green_fraction_land", lang === "en" ? "Green fraction" : "绿地比例", grid.green_fraction_land, { grid_id: gridId, source_component: "SENTINEL_2" }));
  const scopeRef = id();
  ev.push(evidenceItem(scopeRef, "risk_scope", lang === "en" ? "Risk scope (0–100 display scale)" : "风险口径（0–100 展示量表）", "RELATIVE_WITHIN_DEMO_AOI", { method: "RISK_SCOPE_V1" }));

  let answer;
  if (lang === "en") {
    const rank = parts.map(([c, p], i) => `${labels[c]} ${p.toFixed(1)} [${partRefs[c]}]`);
    answer = `Grid ${gridId} has a relative risk of ${Number(risk).toFixed(1)}/100 [${riskRef}]` + (pct != null ? `, the ${Number((pct * 100).toFixed(1))}th percentile within the analysis area [${pctRef}]` : "") + `. The weighted decomposition: ${rank.join("; ")}. The dominant driver is ${labels[parts[0][0]]} — hazard here ranks this cell's surface temperature against the area, combined with the shared ERA5-Land temporal severity. Population context: ${grid.population_total} people [${popRef}], median LST ${Number(grid.lst_median_c).toFixed(1)}°C [${lstRef}], green fraction ${Number((grid.green_fraction_land * 100)).toFixed(1)}% [${greenRef}]. These are relative spatial-risk scores inside the analysis area [${scopeRef}] — not a probability of harm.`;
  } else {
    const rank = parts.map(([c, p], i) => `${labels[c]} ${p.toFixed(1)} 分 [${partRefs[c]}]`);
    answer = `格网 ${gridId} 的相对风险为 ${Number(risk).toFixed(1)}/100 [${riskRef}]` + (pct != null ? `，位于分析区域第 ${Number((pct * 100).toFixed(1))} 百分位 [${pctRef}]` : "") + `。加权分解：${rank.join("；")}。主导驱动项是${labels[parts[0][0]]}——危险度将该格网地表温度在区域内排序，并结合共享的 ERA5-Land 时间热强度。人口情境：${grid.population_total} 人 [${popRef}]，地表温度中位数 ${Number(grid.lst_median_c).toFixed(1)}°C [${lstRef}]，绿地比例 ${Number((grid.green_fraction_land * 100)).toFixed(1)}% [${greenRef}]。以上均为分析区域内的相对空间风险 [${scopeRef}]，不是伤害概率。`;
  }
  return responseEnvelope(answer, ev, [{ tool_name: "explain_risk", status: "completed", duration_ms: 0, result_count: 1 }], [{ action: "select_grid", grid_ids: [gridId] }]);
}

// ---------------------------------------------------------------------------
// planner_window: answer from the FROZEN occupational contract using the
// structured planner context. deps.getResearchJson must return the parsed
// research_dashboard_v1_1.json.
// ---------------------------------------------------------------------------
function windowHours(bjt) { return Array.isArray(bjt) ? bjt.length : 0; }
function windowLabel(hours) {
  if (!Array.isArray(hours) || !hours.length) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(Math.min(...hours))}:00–${pad(Math.max(...hours) + 1)}:00`;
}

export async function plannerWindowResponse(year, windowKey, locale, deps) {
  const lang = normalizeLocale({ locale });
  const dashboard = await deps.getResearchJson();
  const occ = dashboard && dashboard.occupational;
  if (!occ || !occ.years || !occ.years[year] || !occ.windows_bjt || !WINDOW_KEYS.includes(windowKey)) {
    return responseEnvelope(
      lang === "en" ? "No complete data for this year/window in the frozen artifact — refusing to assess." : "冻结制品中该年份/时段无完整数据——拒绝评估。",
      [], [], []);
  }
  const block = occ.years[year];
  const stats = block[windowKey];
  if (!stats || typeof stats.mean_c !== "number") {
    return responseEnvelope(
      lang === "en" ? "No complete statistics for this window — refusing to assess." : "该时段无完整统计——拒绝评估。",
      [], [], []);
  }
  const hours = occ.windows_bjt[windowKey], label = windowLabel(hours);
  const winLen = windowHours(hours);
  const ev = [];
  let eid = 0;
  const id = () => "E" + (++eid);
  const meanRef = id();
  ev.push({ evidence_id: meanRef, metric: "window_mean_c", label: lang === "en" ? "Window mean air temperature" : "时段平均气温", value: stats.mean_c, unit: "°C", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
  const peakRef = id();
  ev.push({ evidence_id: peakRef, metric: "window_peak_c", label: lang === "en" ? "Observed peak" : "观测峰值", value: stats.peak_c, unit: "°C", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
  const ge32Ref = id(), ge35Ref = id();
  ev.push({ evidence_id: ge32Ref, metric: "hours_ge32", label: lang === "en" ? "Hours ≥32°C" : "≥32°C 小时数", value: stats.hours_ge32, unit: "h", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
  ev.push({ evidence_id: ge35Ref, metric: "hours_ge35", label: lang === "en" ? "Hours ≥35°C" : "≥35°C 小时数", value: stats.hours_ge35, unit: "h", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
  const denomRef = id();
  const denom = (stats.n_complete_days || 0) * winLen;
  ev.push({ evidence_id: denomRef, metric: "window_hour_denominator", label: lang === "en" ? "Window-hour denominator (complete days × window length)" : "时段小时分母（完整日 × 窗口长度）", value: denom, unit: "h", source_component: "RISK_MODEL", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
  const truthRef = id();
  ev.push({ evidence_id: truthRef, metric: "truth_source", label: lang === "en" ? "Statistics source" : "统计来源", value: occ.truth_source, source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
  // Extreme days belong in the answer too — the benchmark caught their
  // absence (sci-14). 极端日统计补入回答（评测发现的真缺口）。
  const extreme = typeof block.extreme_hot_days_station_ge35 === "number" ? block.extreme_hot_days_station_ge35 : null;
  const extremeRef = extreme != null ? id() : null;
  if (extremeRef) ev.push({ evidence_id: extremeRef, metric: "extreme_hot_days_station_ge35", label: lang === "en" ? "Station days ≥35°C in the summer" : "该年站点 ≥35°C 极端日", value: extreme, unit: lang === "en" ? "days" : "天", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });

  // Comparison vs the standard window (paired contrast when the frozen
  // contract provides one; direct mean difference otherwise, labelled).
  let compareSentence = "";
  const baselineKey = windowKey === "standard" ? "early" : "standard";
  const baseline = block[baselineKey];
  if (baseline && typeof baseline.mean_c === "number") {
    const delta = Number((stats.mean_c - baseline.mean_c).toFixed(2));
    const deltaRef = id();
    ev.push({ evidence_id: deltaRef, metric: "window_mean_delta_c", label: lang === "en" ? "Mean difference vs baseline window" : "与基准时段均值差", value: delta, unit: "°C", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
    if (lang === "en") {
      compareSentence = ` Against the ${baselineKey} window (${windowLabel(occ.windows_bjt[baselineKey])}), the mean difference is ${delta > 0 ? "+" : ""}${delta}°C [${deltaRef}]`;
      const contrast = block[windowKey === "early" ? "contrast_early_vs_standard" : windowKey === "afternoon" ? "contrast_afternoon_vs_standard" : null];
      if (contrast && typeof contrast.n_paired_days === "number") {
        const consRef = id();
        const consistent = windowKey === "early" ? contrast.early_direction_consistent_days : contrast.afternoon_direction_consistent_days;
        ev.push({ evidence_id: consRef, metric: "direction_consistent_days", label: lang === "en" ? "Direction-consistent paired days" : "方向一致的配对日", value: consistent, unit: `/${contrast.n_paired_days} days`, source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
        compareSentence += `, confirmed on ${consistent}/${contrast.n_paired_days} day-paired contrasts [${consRef}]`;
      } else {
        compareSentence += " (window-mean difference only — no day-paired contrast exists for this window)";
      }
      compareSentence += ".";
    } else {
      compareSentence = ` 与${baselineKey === "early" ? "清晨" : "常规上午"}时段（${windowLabel(occ.windows_bjt[baselineKey])}）相比，均值差 ${delta > 0 ? "+" : ""}${delta}°C [${deltaRef}]`;
      const contrast = block[windowKey === "early" ? "contrast_early_vs_standard" : windowKey === "afternoon" ? "contrast_afternoon_vs_standard" : null];
      if (contrast && typeof contrast.n_paired_days === "number") {
        const consRef = id();
        const consistent = windowKey === "early" ? contrast.early_direction_consistent_days : contrast.afternoon_direction_consistent_days;
        ev.push({ evidence_id: consRef, metric: "direction_consistent_days", label: "方向一致的配对日", value: consistent, unit: `/${contrast.n_paired_days} 天`, source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
        compareSentence += `，${contrast.n_paired_days} 个配对日中 ${consistent} 天方向一致 [${consRef}]`;
      } else {
        compareSentence += "（该时段无逐日配对对照，仅为窗口均值直接比较）";
      }
      compareSentence += "。";
    }
  }

  // Coolest alternative from the frozen means.
  const ranking = WINDOW_KEYS.map((k) => ({ key: k, mean: block[k] && typeof block[k].mean_c === "number" ? block[k].mean_c : null }))
    .filter((r) => r.mean != null).sort((a, b) => a.mean - b.mean);
  const cooler = ranking.find((r) => r.key !== windowKey && r.mean < stats.mean_c);
  let coolerSentence = "";
  if (cooler) {
    const coolRef = id();
    const coolDelta = Number((cooler.mean - stats.mean_c).toFixed(2));
    ev.push({ evidence_id: coolRef, metric: "cooler_alternative_delta_c", label: lang === "en" ? "Coolest alternative window delta" : "最凉备选时段温差", value: coolDelta, unit: "°C", source_component: "GHCN_STATION", source_ref: "research_dashboard_v1_1_occupational", data_mode: "REAL" });
    coolerSentence = lang === "en"
      ? ` The historically coolest alternative is ${cooler.key} (${windowLabel(occ.windows_bjt[cooler.key])}), ${Math.abs(coolDelta)}°C cooler on window means [${coolRef}] — historically cooler, NOT proven safe.`
      : ` 历史上最凉的备选时段是${cooler.key === "early" ? "清晨" : cooler.key === "standard" ? "常规上午" : cooler.key === "afternoon" ? "午后" : "傍晚"}（${windowLabel(occ.windows_bjt[cooler.key])}），均值低 ${Math.abs(coolDelta)}°C [${coolRef}]——仅是历史更凉，不等于已证明安全。`;
  }

  const ge32Pct = denom > 0 && typeof stats.hours_ge32 === "number" ? Number(((stats.hours_ge32 / denom) * 100).toFixed(1)) : null;

  const extremeSentence = extremeRef
    ? (lang === "en"
      ? ` The summer recorded ${extreme} station days at or above 35°C [${extremeRef}].`
      : ` 该年夏季站点 ≥35°C 极端日共 ${extreme} 天 [${extremeRef}]。`)
    : "";
  const answer = lang === "en"
    ? `In the ${year} historical case study (station observations — ${occ.truth_source} [${truthRef}]), the ${windowKey} work window (${label}, Beijing time) averaged ${stats.mean_c.toFixed(1)}°C [${meanRef}], peaking at ${stats.peak_c != null ? stats.peak_c.toFixed(1) : "—"}°C [${peakRef}]. It recorded ${stats.hours_ge32} hours ≥32°C of ${denom} window-hours${ge32Pct != null ? ` (${ge32Pct}%)` : ""} [${ge32Ref}][${denomRef}] and ${stats.hours_ge35} hours ≥35°C [${ge35Ref}].${extremeSentence}${compareSentence}${coolerSentence} Boundaries: historical case study — not a forecast, no WBGT or occupational heat-stress assessment, station-specific, and a lower historical temperature does not establish safe working conditions.`
    : `在 ${year} 年历史案例研究中（站点观测——${occ.truth_source} [${truthRef}]），${windowKey === "early" ? "清晨" : windowKey === "standard" ? "常规上午" : windowKey === "afternoon" ? "午后" : "傍晚"}作业时段（${label}，北京时间）平均气温 ${stats.mean_c.toFixed(1)}°C [${meanRef}]，观测峰值 ${stats.peak_c != null ? stats.peak_c.toFixed(1) : "—"}°C [${peakRef}]。该时段 ≥32°C 共 ${stats.hours_ge32} 小时（占 ${denom} 个时段小时${ge32Pct != null ? `，${ge32Pct}%` : ""}）[${ge32Ref}][${denomRef}]，≥35°C 共 ${stats.hours_ge35} 小时 [${ge35Ref}]。${extremeSentence}${compareSentence}${coolerSentence} 边界：历史案例研究——非预报、无 WBGT 或职业热应激评估、站点专项统计，历史温度更低不等于已证明作业安全。`;

  return responseEnvelope(answer, ev, [{ tool_name: "planner_window_lookup", status: "completed", duration_ms: 0, result_count: 1 }], []);
}

// ---------------------------------------------------------------------------
// LLM interpretation layer (V4.2 dual-engine). The deterministic engine owns
// ALL numbers and evidence; the LLM only REPHRASES/EXPLAINS a deterministic
// result. A numeric-consistency validator rejects any answer that introduces
// a number the deterministic engine did not produce — the model physically
// cannot inject a fabricated statistic into the user-visible answer.
// 双引擎：确定性引擎产出全部数值与证据；LLM 只负责把确定性结果解释给用户。
// 数值一致性验证器拒绝任何引入新数字的回答——模型无法把编造统计注入答案。
// ---------------------------------------------------------------------------
const LLM_SYSTEM_PROMPT = {
  en: `You are HeatSafe 2030's climate-intelligence assistant. You are given (1) a user question and (2) a VERIFIED deterministic analysis result produced by HeatSafe's scientific engine, including its evidence items with ids like [E1].
Rules, all mandatory:
- Explain and contextualize ONLY the provided result. Every number you write must already exist in the provided answer or evidence values, and must carry its evidence citation like [E2].
- Never introduce new statistics, percentages, temperatures, forecasts, or probabilities. Never mention other cities, real-time conditions, or future dates as if covered.
- If the data cannot answer the question, say exactly what is missing instead of improvising.
- Keep it under 180 words, same language as the user's question (English for English, Chinese for Chinese). No preamble, no bullet headers, answer directly.`,
  "zh-CN": `你是 HeatSafe 2030 的气候智能助手。系统会给你 (1) 用户问题与 (2) HeatSafe 科学引擎产出的经过验证的确定性分析结果（含 [E1] 形式的证据编号）。
规则（全部强制）：
- 只解释和延展所提供的结果。你写出的每个数字都必须已存在于所给答案或证据数值中，并带证据引用如 [E2]。
- 绝不引入新的统计值、百分比、温度、预报或概率。绝不提及其他城市、实时状况或将来的日期。
- 如果数据无法回答问题，明确说明缺少什么，不要即兴发挥。
- 180 字以内，使用与用户问题相同的语言。不要开场白，直接回答。`,
};

function extractNumbers(text) {
  // Strip [E#] citation markers, then ungroup thousands separators — LLMs
  // naturally write "244,915.6", which must parse as one number (244915.6),
  // not two (244 and 915.6).
  const cleaned = String(text || "").replace(/\[E\d+\]/gi, " ").replace(/(\d),(\d{3})(?!\d)/g, "$1$2");
  return (cleaned.match(/\d+(?:\.\d+)?/g) || []).map(Number);
}

function numbersConsistent(llmAnswer, deterministicAnswer, evidence) {
  const allowed = new Set(extractNumbers(deterministicAnswer));
  for (const item of evidence || []) {
    if (typeof item.value === "number") allowed.add(item.value);
  }
  const allowedArr = [...allowed];
  for (const n of extractNumbers(llmAnswer)) {
    const ok = allowedArr.some((a) => a === n || Math.abs(a - n) < 1e-9 || String(a) === String(n)
      // Display rounding of an evidence value (e.g. 0.5239 → 0.5) is allowed;
      // inventing a value of a different magnitude is not.
      || [1, 2, 3, 4, 5, 6].some((k) => Number(a.toPrecision(k)) === n));
    if (!ok) return false;
  }
  return true;
}

export async function answerWithLLM(payload, deterministic, llm) {
  const locale = normalizeLocale({ locale: payload && payload.context && payload.context.locale });
  const text = latestUserText(payload);
  const evidence = deterministic.evidence || [];
  const compact = {
    question: text,
    deterministic_answer: deterministic.answer,
    tool: (deterministic.tool_trace || [])[0]?.tool_name || null,
    evidence: evidence.map((item) => ({ id: item.evidence_id, metric: item.label || item.metric, value: item.value, unit: item.unit || undefined })),
  };
  const body = {
    model: llm.model || "glm-5.3-flash",
    max_tokens: 900,
    system: (locale === "zh-CN" ? LLM_SYSTEM_PROMPT["zh-CN"] : LLM_SYSTEM_PROMPT.en) + "\nVERIFIED RESULT JSON:\n" + JSON.stringify(compact),
    messages: [{ role: "user", content: text }],
  };
  // One retry per attempt with its own timeout. 12 s keeps the P95 user
  // experience snappy: a cold/slow relay degrades to the instant
  // deterministic answer instead of stalling the judge for half a minute
  // (operator review flagged the 30 s tail). 每次尝试独立 12 秒超时，
  // 冷启动中转不再拖慢体验——确定性回答即时兜底。
  for (let attempt = 0; attempt < 2; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await (llm.fetchImpl || fetch)(llm.baseUrl.replace(/\/$/, "") + "/v1/messages", {
        method: "POST",
        headers: { "content-type": "application/json", authorization: "Bearer " + llm.apiKey, "anthropic-version": "2023-06-01" },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (!response.ok) continue;
      const data = await response.json();
      const textBlock = (data.content || []).find((b) => b.type === "text");
      const llmAnswer = textBlock && typeof textBlock.text === "string" ? textBlock.text.trim() : "";
      if (!llmAnswer || llmAnswer.length < 20) continue;
      // Hard gate: any number not produced by the deterministic engine rejects
      // the whole LLM answer — fail closed to the verified rendering.
      if (!numbersConsistent(llmAnswer, deterministic.answer, evidence)) return null;
      return Object.assign({}, deterministic, {
        answer: llmAnswer,
        answer_mode: "PROVIDER_GROUNDED",
        provider: "llm",
        model: data.model || llm.model || "llm",
        latency_ms: 0,
      });
    } catch (error) {
      // timeout/abort/network — fall to next attempt, then deterministic
    } finally {
      clearTimeout(timer);
    }
  }
  return null;
}

// ---------------------------------------------------------------------------
// Main entry: returns a guard response object, or null to pass through to the
// underlying deterministic agent (which keeps handling hotspots, queries,
// methodology, comparisons). options.passthrough supplies the underlying
// deterministic result; options.llm enables the grounded interpretation layer.
// ---------------------------------------------------------------------------
export async function guardAgentQuery(payload, deps, options) {
  const locale = normalizeLocale({ locale: payload && payload.context && payload.context.locale });
  const text = latestUserText(payload);
  if (!text) return null;
  const intent = classifyIntent(text, payload.context, payload.messages);
  switch (intent.kind) {
    case "injection":
    case "fabrication":
    case "out_of_domain":
    case "safety_assessment":
    case "scenario_request":
    case "no_grid_selected":
      return refusalResponse(intent.kind, locale);
    case "explain_grid":
      try {
        return await explainGridResponse(intent.gridId, locale, deps);
      } catch (error) {
        return null; // data hiccup → let the underlying agent answer
      }
    case "planner_window":
      try {
        return await plannerWindowResponse(intent.year, intent.window, locale, deps);
      } catch (error) {
        return null;
      }
    default: {
      // Open questions: deterministic engine produces the verified result,
      // then (if configured) the LLM rephrases it under a numeric gate.
      const deterministic = options && typeof options.passthrough === "function" ? await options.passthrough(payload) : null;
      if (!deterministic) return null;
      if (options && options.llm && options.llm.apiKey && options.llm.baseUrl) {
        const grounded = await answerWithLLM(payload, deterministic, options.llm);
        if (grounded) return grounded;
      }
      return deterministic;
    }
  }
}
