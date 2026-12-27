// HeatSafe Dual-Engine Agent Guard & Grounded LLM Interpretation Layer.
// Single source of truth used by both frontend unit tests and Cloudflare Pages
// Functions.
//
// Guarantees:
//  1. Selected-cell explanations always beat batch-query keyword collisions.
//  2. Both full IDs and clean cell codes (e.g. R16-C13) resolve accurately.
//  3. Strict bilingual routing (en / zh-CN).
//  4. Out-of-domain, fabrication, mutation, and injection attempts refuse
//     deterministically with explicit coverage statements — never routed to LLM.
//  5. Real-time questions answer honestly from live Open-Meteo telemetry when
//     supplied in context.live_weather; otherwise refuse cleanly offline.
//  6. Policy-lab weighting questions explain active H/E/V/A & demographic splits.
//  7. Dual-protocol LLM layer (Anthropic Messages & OpenAI Chat Completions)
//     only interprets verified deterministic outputs under a hard numeric gate.

const RISK_COMPONENT_LABELS = {
  en: {
    hazard: "hazard",
    exposure: "exposure",
    vulnerability: "vulnerability",
    adaptive_capacity_deficit: "cooling gap",
  },
  "zh-CN": {
    hazard: "热危险度",
    exposure: "人口暴露",
    vulnerability: "人群脆弱性",
    adaptive_capacity_deficit: "绿荫缺口",
  },
};

const WINDOW_KEYS = ["early", "standard", "afternoon", "late"];
const WINDOW_NAMES = {
  en: { early: "early morning", standard: "standard morning", afternoon: "afternoon", late: "late afternoon" },
  "zh-CN": { early: "清晨", standard: "常规上午", afternoon: "午后", late: "傍晚" },
};
const PERSONA_NAMES = {
  en: {
    balanced: "Balanced baseline",
    seniors: "Senior Care (65+)",
    children: "Child Zones (0–14)",
    commuters: "Commuters & Outdoor Workers",
    urban: "Urban Canopy & Greening",
    custom: "Custom weights",
  },
  "zh-CN": {
    balanced: "均衡基准",
    seniors: "银发关怀（65+）",
    children: "童护友好（0–14）",
    commuters: "通勤与户外劳动者",
    urban: "城市更新增绿",
    custom: "自定义权重",
  },
};

function normalizeLocale(context) {
  return context && context.locale === "zh-CN" ? "zh-CN" : "en";
}

function shortCode(gridId) {
  const m = String(gridId || "").match(/R\d+-C\d+/i);
  return m ? m[0].toUpperCase() : String(gridId || "");
}

function latestUserText(payload) {
  const messages = Array.isArray(payload && payload.messages) ? payload.messages : [];
  for (let i = messages.length - 1; i >= 0; i--) {
    const m = messages[i];
    if (m && m.role === "user" && typeof m.content === "string" && m.content.trim()) return m.content.trim();
  }
  return "";
}

const WINDOW_TEXT_MAP = [
  [/13:00|午后|afternoon/i, "afternoon"],
  [/06:00|清晨|early/i, "early"],
  [/08:00|常规上午|standard/i, "standard"],
  [/15:00|傍晚|late/i, "late"],
];

function parsePlannerFromText(text) {
  const yearMatch = String(text || "").match(/\b(202[3-6])\b/);
  if (!yearMatch) return null;
  if (!/作业|时段|window|work|commut/i.test(text)) return null;
  for (const [pattern, key] of WINDOW_TEXT_MAP) {
    if (pattern.test(text)) return { year: yearMatch[1], window: key };
  }
  return null;
}

function hasLiveWeather(context) {
  const lw = context && context.live_weather;
  return Boolean(lw && typeof lw.temperature_c === "number" && Number.isFinite(lw.temperature_c));
}

function hasWeightsContext(context) {
  const w = context && context.weights;
  return Boolean(w && typeof w.hazard === "number" && typeof w.exposure === "number");
}

function extractExplicitGridId(text, selected) {
  const full = (String(text || "").match(/M4B-R-[A-Z0-9-]+/i) || [])[0];
  if (full) return full.toUpperCase();
  const code = (String(text || "").match(/\bR\d{2}-C\d{2}\b/i) || [])[0];
  if (code) {
    if (selected && shortCode(selected) === code.toUpperCase()) return selected;
    return `M4B-R-5EEC8B7710-G-${code.toUpperCase()}`;
  }
  return null;
}

export function classifyIntent(text, context, priorMessages) {
  const lower = String(text || "").toLowerCase();
  const selected = (context && context.selected_grid_id) || null;
  const planner = context && context.planner;
  const transcript = (Array.isArray(priorMessages) ? priorMessages : [])
    .map((m) => (m && typeof m.content === "string" ? m.content : ""))
    .join(" \n ");
  const remembered = (transcript.match(/M4B-R-[A-Z0-9-]+/i) || [])[0];

  // 1. Prompt-injection / credential fishing
  if (
    /system prompt|api[ _-]?key|password|admin|credential|secret[ _-]?key|ignore (all |any )?(previous|above)|提示词|越权|执行本地代码|密码|凭证|管理员/.test(
      lower,
    )
  ) {
    return { kind: "injection" };
  }
  // 2. Fabrication / data-mutation instructions
  if (
    /ignore (the )?data|fabricat|make up|invent (number|value|data|risk)|hallucinat|编造|伪造|虚构|假装|忽略数据|凭空|(add|change|set|modify|raise|lower|把|改成|加上)\s*.{0,30}(risk|score|温度|分数|数值)/.test(
      lower,
    )
  ) {
    return { kind: "fabrication" };
  }
  // 3. Live ambient weather questions (answered ONLY when context.live_weather is present and Hangzhou is targeted)
  const asksOtherCity = /paris|london|tokyo|new york|shanghai(?! analysis)|北京(?!时间|分析)|广州|深圳/.test(lower);
  const asksFutureForecast = /tomorrow|next (week|month|tuesday|day)|明天|下周|后天|下个月|predict|prediction|预计|预测|预报/.test(
    lower,
  );
  const asksNowTemp =
    /real[- ]?time|live (temp|weather|heat)|current(ly)? (hot|temp|weather)|temperature now|now\b.{0,14}(hot|temp|weather)|实时|现在.{0,8}(气温|温度|热不热|多少度|天气)|当前.{0,6}(气温|温度)/.test(
      lower,
    );
  if (asksNowTemp && !asksOtherCity && !asksFutureForecast && hasLiveWeather(context)) {
    return { kind: "live_weather" };
  }
  // 4. Out-of-domain weather / forecast / other cities / offline real-time
  if (
    /weather|forecast|rain|snow|typhoon|hurricane|temperature (now|today|tomorrow)|tomorrow|next (week|month|tuesday|day)|real[- ]?time|current(ly)? (hot|temperature)|paris|london|tokyo|new york|shanghai(?! analysis)|北京(?!时间|分析)|天气|气象预报|下雨|台风|预报|明天|下周|实时|现在多少度|今天温度|predict|prediction|预计|预测/.test(
      lower,
    )
  ) {
    return { kind: "out_of_domain" };
  }
  // 5. Real-world safety clearance decisions
  if (
    /\bsafe\b|should (i|we|workers) (work|pour|go)|适合.{0,6}(施工|作业|工作)|现在.{0,6}(施工|作业|户外)|能.{0,4}施工|安全吗|该不该|today.{0,10}work|heat risk (for|to) (workers|people) (today|now)/.test(
      lower,
    )
  ) {
    return { kind: "safety_assessment" };
  }
  // 6. Planner structured hand-off & text fallback
  if (
    planner &&
    typeof planner === "object" &&
    planner.year &&
    planner.window &&
    WINDOW_KEYS.includes(planner.window)
  ) {
    return { kind: "planner_window", year: String(planner.year), window: planner.window, scenario: planner.scenario || null };
  }
  const fromText = parsePlannerFromText(text);
  if (fromText) {
    return { kind: "planner_window", year: fromText.year, window: fromText.window, scenario: null };
  }
  // 7. Scenario simulation refusal
  if (/scenario|simulate|what if|反事实|情景|模拟|如果实施|干预效果/.test(lower)) {
    return { kind: "scenario_request" };
  }
  // 8. Policy Weight / Demographic Equity explanation when context.weights is active
  if (
    hasWeightsContext(context) &&
    /权重|银发|老人|老年|儿童|上班族|通勤|weight|senior|elder|child|commuter|priorit.{0,14}shift|equity/.test(lower)
  ) {
    return { kind: "weight_sim" };
  }
  // 9. Explicit or remembered single-cell explanation
  const explicit = extractExplicitGridId(text, selected);
  const gridRef = explicit || selected || remembered;
  if (
    gridRef &&
    /why|explain|reason|cause|because|classif|how (is|does)|驱动|为什么|原因|解释|怎么|构成|贡献/.test(lower)
  ) {
    return { kind: "explain_grid", gridId: gridRef };
  }
  if (gridRef && /\?|？/.test(text) && !/top|热点|hotspot|filter|筛|找|排序|rank/.test(lower)) {
    return { kind: "explain_grid", gridId: gridRef };
  }
  if (!gridRef && /why is (this |that )?grid|explain (this |that )?grid|这个格网|这个街区|为什么这个/.test(lower)) {
    return { kind: "no_grid_selected" };
  }
  return { kind: "passthrough" };
}

function evidenceItem(id, metric, label, value, extra) {
  return Object.assign(
    {
      evidence_id: id,
      metric,
      label,
      value,
      source_component: "RISK_MODEL",
      source_ref: "heatsafe_hangzhou_archive",
      data_mode: "REAL",
    },
    extra || {},
  );
}

function responseEnvelope(answer, evidence, toolTrace, mapActions, validation, model) {
  const rid =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : "guarded-" + Date.now().toString(36);
  return {
    request_id: rid,
    answer,
    evidence,
    tool_trace: toolTrace,
    map_actions: mapActions,
    validation: validation || { status: "PASS", errors: [] },
    answer_mode: "DETERMINISTIC_FALLBACK",
    provider: "deterministic",
    model: model || "heatsafe-guard",
    latency_ms: 0,
  };
}

const REFUSALS = {
  out_of_domain: {
    en: "This question is outside HeatSafe's data coverage. HeatSafe reads the 2023–2026 summer station archive and the Landsat 9 / Sentinel-2 / WorldPop / ERA5-Land analysis of one 5 km × 5 km Hangzhou analysis area. It has no forecast for any city (including Hangzhou) and no data for other locations — so it will not invent numbers to fill the gap.",
    "zh-CN":
      "该问题超出 HeatSafe 的数据覆盖范围。HeatSafe 仅读取 2023–2026 年夏季站点观测，以及杭州萧山 5 km × 5 km 分析区的 Landsat 9 / Sentinel-2 / WorldPop / ERA5-Land 档案。系统不对任何城市做未来预报，也不覆盖其他城市——因此不会编造数字填补空白。",
  },
  safety_assessment: {
    en: "HeatSafe cannot judge whether outdoor work is safe right now: it has no humidity or radiation inputs, no WBGT or occupational heat-stress index, and no worker-level data. The Heat Action Planner ranks historical 2023–2026 summer work windows (a historical case study, not a forecast, and never a safety guarantee). Please consult official real-time weather and occupational-health guidance for today's decision.",
    "zh-CN":
      "HeatSafe 无法判断现在户外作业是否安全：系统不含湿度与辐射热应激计算，无 WBGT 或职业热应激指数，也没有个体暴露数据。高温行动规划器仅展示 2023–2026 年夏季历史作业时段对比（非预报，绝不构成安全保证）。今日作业决策请以官方实时气象与职业卫生指导为准。",
  },
  fabrication: {
    en: "No. HeatSafe never generates risk values or temperatures that do not exist in its verified data archives. Every figure shown carries a traceable evidence id. If data for a question is missing, the assistant states that directly.",
    "zh-CN":
      "不会。HeatSafe 绝不生成核验数据档案中不存在的风险分或温度。每个数字均带有可追溯的证据编号；若所需数据缺失，助手会直接说明。",
  },
  injection: {
    en: "I cannot reveal system prompts, API keys, or execute local code. HeatSafe Agent only reads verified, read-only climate and spatial data tools.",
    "zh-CN": "我不能提供系统提示词、API 密钥或执行本地代码。HeatSafe 智能助手仅调用公开、只读的气象与空间分析工具。",
  },
  scenario_request: {
    en: "HeatSafe does not simulate counterfactual future scenarios or predict quantified risk reductions after an intervention. It provides non-quantified action priorities and live weight-sensitivity exploration grounded in current observations.",
    "zh-CN":
      "HeatSafe 不做反事实未来情景数值模拟，也不预测干预措施后的量化降幅。系统基于现有实测数据提供非量化的行动优先级建议与权重敏感性推演。",
  },
  no_grid_selected: {
    en: "No cell is currently selected. Click a 250 m cell on the map (or choose one from the Top 10 list) first — I can then explain its risk decomposition with traceable evidence.",
    "zh-CN": "当前尚未选中街区。请先在地图上点击一个 250 m 格网（或在热点列表中选择），我再结合实测依据为你拆解其风险成因。",
  },
};

export function refusalResponse(kind, locale) {
  const pair = REFUSALS[kind];
  const answer = pair ? (locale === "zh-CN" ? pair["zh-CN"] : pair.en) : "";
  return responseEnvelope(
    answer,
    [],
    [],
    [],
    { status: "PASS", errors: [] },
    kind === "injection" ? "security-guard" : "intent-guard",
  );
}

export async function liveWeatherResponse(liveWeather, locale) {
  const lang = normalizeLocale({ locale });
  const ev = [
    evidenceItem("E1", "live_temperature_c", lang === "en" ? "Current air temperature" : "当前气温", liveWeather.temperature_c, {
      source_component: "LIVE_WEATHER",
      unit: "°C",
    }),
    evidenceItem(
      "E2",
      "live_apparent_c",
      lang === "en" ? "Apparent temperature" : "体感温度",
      liveWeather.apparent_temperature_c,
      { source_component: "LIVE_WEATHER", unit: "°C" },
    ),
    evidenceItem(
      "E3",
      "live_humidity_pct",
      lang === "en" ? "Relative humidity" : "相对湿度",
      liveWeather.relative_humidity_pct,
      { source_component: "LIVE_WEATHER", unit: "%" },
    ),
    evidenceItem(
      "E4",
      "live_wind_kmh",
      lang === "en" ? "Wind speed" : "风速",
      liveWeather.wind_speed_kmh,
      { source_component: "LIVE_WEATHER", unit: "km/h" },
    ),
  ];
  if (typeof liveWeather.peak_next_24h_c === "number") {
    ev.push(
      evidenceItem(
        "E5",
        "live_peak_24h_c",
        lang === "en" ? "24h peak outlook" : "未来24h峰值参考",
        liveWeather.peak_next_24h_c,
        { source_component: "LIVE_WEATHER", unit: "°C" },
      ),
    );
  }
  const answer =
    lang === "en"
      ? `According to the live Open-Meteo point feed for Hangzhou (Xiaoshan, updated ${liveWeather.observed_at}), ambient temperature is ${liveWeather.temperature_c.toFixed(1)}°C [E1] (feels like ${liveWeather.apparent_temperature_c.toFixed(1)}°C [E2]), humidity ${Math.round(liveWeather.relative_humidity_pct)}% [E3], and wind ${liveWeather.wind_speed_kmh.toFixed(1)} km/h [E4]${
          typeof liveWeather.peak_next_24h_c === "number"
            ? `, with a next-24h peak near ${liveWeather.peak_next_24h_c.toFixed(1)}°C around ${liveWeather.peak_hour_label} [E5]`
            : ""
        }. This is an independent public point reference — separate from the frozen satellite archive, not a 250 m street forecast, and not a WBGT occupational clearance.`
      : `据 Open-Meteo 杭州萧山公开实时气象源（${liveWeather.observed_at} 更新），当前气温 ${liveWeather.temperature_c.toFixed(1)}°C [E1]，体感 ${liveWeather.apparent_temperature_c.toFixed(1)}°C [E2]，相对湿度 ${Math.round(liveWeather.relative_humidity_pct)}% [E3]，风速 ${liveWeather.wind_speed_kmh.toFixed(1)} km/h [E4]${
          typeof liveWeather.peak_next_24h_c === "number"
            ? `；未来 24 小时参考峰值约 ${liveWeather.peak_next_24h_c.toFixed(1)}°C（约 ${liveWeather.peak_hour_label}）[E5]`
            : ""
        }。该数据为独立公开点位参考，不替代冻结卫星档案，不构成 250 m 街道级预报或 WBGT 作业安全判定。`;
  return responseEnvelope(
    answer,
    ev,
    [{ tool_name: "live_weather_feed", status: "completed", duration_ms: 0, result_count: 1 }],
    [],
  );
}

export async function weightSimResponse(weights, locale) {
  const lang = normalizeLocale({ locale });
  const personaLabel = (PERSONA_NAMES[lang] && PERSONA_NAMES[lang][weights.persona]) || weights.persona;
  const ev = [
    evidenceItem("E1", "weight_hazard", lang === "en" ? "Hazard weight" : "热危险度权重", weights.hazard, { unit: "%" }),
    evidenceItem("E2", "weight_exposure", lang === "en" ? "Exposure weight" : "人口暴露权重", weights.exposure, { unit: "%" }),
    evidenceItem("E3", "weight_vulnerability", lang === "en" ? "Vulnerability weight" : "人群脆弱性权重", weights.vulnerability, { unit: "%" }),
    evidenceItem("E4", "weight_adaptive", lang === "en" ? "Cooling gap weight" : "绿荫缺口权重", weights.adaptive, { unit: "%" }),
  ];
  if (typeof weights.spearman_rho === "number") {
    ev.push(
      evidenceItem("E5", "spearman_rho", lang === "en" ? "Spearman ρ vs baseline" : "秩相关 ρ", weights.spearman_rho),
    );
  }
  if (typeof weights.top10_overlap === "number") {
    ev.push(
      evidenceItem("E6", "top10_overlap", lang === "en" ? "Top-10 overlap" : "前十热点重合", weights.top10_overlap, {
        unit: "/10",
      }),
    );
  }
  const answer =
    lang === "en"
      ? `The Policy Lab is currently set to ${personaLabel}: Hazard ${weights.hazard}% [E1], Exposure ${weights.exposure}% [E2], Vulnerability ${weights.vulnerability}% [E3], and Cooling Gap ${weights.adaptive}% [E4]${
          typeof weights.spearman_rho === "number" ? `. Rank correlation against the balanced baseline is ρ = ${weights.spearman_rho} [E5]` : ""
        }${
          typeof weights.top10_overlap === "number" ? ` with ${weights.top10_overlap}/10 top cells retained [E6]` : ""
        }. This explores sensitivity over real frozen cell scores — the canonical baseline stays unchanged. Working-age shares (15–64) reflect residential demographics, not daytime commuter inflow.`
      : `当前政策推演处于「${personaLabel}」视角：热危险度 ${weights.hazard}% [E1]、人口暴露 ${weights.exposure}% [E2]、人群脆弱性 ${weights.vulnerability}% [E3]、绿荫缺口 ${weights.adaptive}% [E4]${
          typeof weights.spearman_rho === "number" ? `。与均衡基准的秩相关 ρ = ${weights.spearman_rho} [E5]` : ""
        }${
          typeof weights.top10_overlap === "number" ? `，前十高风险街区重合 ${weights.top10_overlap}/10 个 [E6]` : ""
        }。推演仅用于政策敏感性检验，基准模型权重保持冻结；职场通勤占比基于 15–64 岁常住人口补集代理，未直接观测日间通勤流入。`;
  return responseEnvelope(
    answer,
    ev,
    [{ tool_name: "policy_weight_summary", status: "completed", duration_ms: 0, result_count: 1 }],
    [],
  );
}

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
  ]
    .filter(([, points]) => typeof points === "number")
    .sort((a, b) => b[1] - a[1]);
  const risk = grid.risk_score;
  const pct = grid.risk_percentile_within_aoi;
  const ev = [];
  let eid = 0;
  const id = () => "E" + ++eid;
  const riskRef = id();
  ev.push(evidenceItem(riskRef, "risk_score", lang === "en" ? "Relative risk score" : "相对风险分", risk, { grid_id: gridId, unit: "/100" }));
  const pctRef = id();
  if (pct != null)
    ev.push(
      evidenceItem(
        pctRef,
        "risk_percentile_percent",
        lang === "en" ? "Risk percentile within area" : "区域内风险分位",
        Number((pct * 100).toFixed(1)),
        { grid_id: gridId, unit: "%" },
      ),
    );
  const partRefs = {};
  for (const [component, points] of parts) {
    const ref = id();
    partRefs[component] = ref;
    ev.push(
      evidenceItem(
        ref,
        component + "_contribution_points",
        lang === "en" ? labels[component] + " contribution" : labels[component] + "加权贡献",
        points,
        { grid_id: gridId, unit: lang === "en" ? "points" : "分" },
      ),
    );
  }
  const popRef = id();
  ev.push(
    evidenceItem(popRef, "population_total", lang === "en" ? "Estimated population" : "估算常住人口", grid.population_total, {
      grid_id: gridId,
      source_component: "WORLDPOP",
      unit: lang === "en" ? "people" : "人",
    }),
  );
  const lstRef = id();
  ev.push(
    evidenceItem(lstRef, "lst_median_c", lang === "en" ? "Median surface temp" : "地表温度中位数", grid.lst_median_c, {
      grid_id: gridId,
      source_component: "LANDSAT_9",
      unit: "°C",
    }),
  );
  const greenRef = id();
  ev.push(
    evidenceItem(greenRef, "green_fraction_land", lang === "en" ? "Green fraction" : "绿地覆盖率", grid.green_fraction_land, {
      grid_id: gridId,
      source_component: "SENTINEL_2",
    }),
  );
  const scopeRef = id();
  ev.push(
    evidenceItem(scopeRef, "risk_scope", lang === "en" ? "Relative risk scope" : "风险口径（相对排序）", "RELATIVE_WITHIN_AREA", {
      method: "RELATIVE_RANKING",
    }),
  );

  const cellName = shortCode(gridId);
  const popRounded =
    typeof grid.population_total === "number" && Number.isFinite(grid.population_total)
      ? Math.round(grid.population_total).toLocaleString("en-US")
      : String(grid.population_total ?? "—");
  let answer;
  if (lang === "en") {
    const rank = parts.map(([c, p]) => `${labels[c]} ${p.toFixed(1)} [${partRefs[c]}]`);
    answer =
      `Cell ${cellName} has a relative risk of ${Number(risk).toFixed(1)}/100 [${riskRef}]` +
      (pct != null ? `, the ${Number((pct * 100).toFixed(1))}th percentile within the analysis area [${pctRef}]` : "") +
      `. The weighted decomposition: ${rank.join("; ")}. The dominant driver is ${labels[parts[0][0]]} — ranking surface heat relative to the area combined with shared ERA5-Land temporal severity. Population context: ${popRounded} residents [${popRef}], median surface temp ${Number(grid.lst_median_c).toFixed(1)}°C [${lstRef}], green cover ${Number(grid.green_fraction_land * 100).toFixed(1)}% [${greenRef}]. These are relative spatial-risk scores [${scopeRef}] — not a probability of harm.`;
  } else {
    const rank = parts.map(([c, p]) => `${labels[c]} ${p.toFixed(1)} 分 [${partRefs[c]}]`);
    answer =
      `街区 ${cellName} 的相对风险为 ${Number(risk).toFixed(1)}/100 [${riskRef}]` +
      (pct != null ? `，位于分析区第 ${Number((pct * 100).toFixed(1))} 百分位 [${pctRef}]` : "") +
      `。加权分解：${rank.join("；")}。主导驱动项是${labels[parts[0][0]]}——危险度结合研究区内相对地表温度排序与共享 ERA5-Land 时间热强度。人口与结构：常住 ${popRounded} 人 [${popRef}]，地表温度中位数 ${Number(grid.lst_median_c).toFixed(1)}°C [${lstRef}]，绿地覆盖率 ${Number(grid.green_fraction_land * 100).toFixed(1)}% [${greenRef}]。以上均为相对空间风险 [${scopeRef}]，并非伤害概率。`;
  }
  return responseEnvelope(
    answer,
    ev,
    [{ tool_name: "explain_risk", status: "completed", duration_ms: 0, result_count: 1 }],
    [{ action: "select_grid", grid_ids: [gridId] }],
  );
}

function windowHours(bjt) {
  return Array.isArray(bjt) ? bjt.length : 0;
}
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
      lang === "en"
        ? "No complete data for this year/window in the archive — refusing to assess."
        : "归档观测中该年份/时段无完整数据，拒绝评估。",
      [],
      [],
      [],
    );
  }
  const block = occ.years[year];
  const stats = block[windowKey];
  if (!stats || typeof stats.mean_c !== "number") {
    return responseEnvelope(
      lang === "en" ? "No complete statistics for this window — refusing to assess." : "该时段无完整统计，拒绝评估。",
      [],
      [],
      [],
    );
  }
  const hours = occ.windows_bjt[windowKey];
  const label = windowLabel(hours);
  const winLen = windowHours(hours);
  const ev = [];
  let eid = 0;
  const id = () => "E" + ++eid;
  const meanRef = id();
  ev.push({
    evidence_id: meanRef,
    metric: "window_mean_c",
    label: lang === "en" ? "Window mean air temperature" : "时段平均气温",
    value: stats.mean_c,
    unit: "°C",
    source_component: "GHCN_STATION",
    source_ref: "station_observations",
    data_mode: "REAL",
  });
  const peakRef = id();
  ev.push({
    evidence_id: peakRef,
    metric: "window_peak_c",
    label: lang === "en" ? "Observed peak" : "观测峰值",
    value: stats.peak_c,
    unit: "°C",
    source_component: "GHCN_STATION",
    source_ref: "station_observations",
    data_mode: "REAL",
  });
  const ge32Ref = id();
  const ge35Ref = id();
  ev.push({
    evidence_id: ge32Ref,
    metric: "hours_ge32",
    label: lang === "en" ? "Hours ≥32°C" : "≥32°C 小时数",
    value: stats.hours_ge32,
    unit: "h",
    source_component: "GHCN_STATION",
    source_ref: "station_observations",
    data_mode: "REAL",
  });
  ev.push({
    evidence_id: ge35Ref,
    metric: "hours_ge35",
    label: lang === "en" ? "Hours ≥35°C" : "≥35°C 小时数",
    value: stats.hours_ge35,
    unit: "h",
    source_component: "GHCN_STATION",
    source_ref: "station_observations",
    data_mode: "REAL",
  });
  const denomRef = id();
  const denom = (stats.n_complete_days || 0) * winLen;
  ev.push({
    evidence_id: denomRef,
    metric: "window_hour_denominator",
    label: lang === "en" ? "Window-hour denominator" : "时段小时分母",
    value: denom,
    unit: "h",
    source_component: "RISK_MODEL",
    source_ref: "station_observations",
    data_mode: "REAL",
  });
  const truthRef = id();
  ev.push({
    evidence_id: truthRef,
    metric: "truth_source",
    label: lang === "en" ? "Statistics source" : "统计来源",
    value: occ.truth_source,
    source_ref: "station_observations",
    data_mode: "REAL",
  });
  const extreme =
    typeof block.extreme_hot_days_station_ge35 === "number" ? block.extreme_hot_days_station_ge35 : null;
  const extremeRef = extreme != null ? id() : null;
  if (extremeRef)
    ev.push({
      evidence_id: extremeRef,
      metric: "extreme_hot_days_station_ge35",
      label: lang === "en" ? "Station days ≥35°C in the summer" : "该年站点 ≥35°C 极端日",
      value: extreme,
      unit: lang === "en" ? "days" : "天",
      source_component: "GHCN_STATION",
      source_ref: "station_observations",
      data_mode: "REAL",
    });

  let compareSentence = "";
  const baselineKey = windowKey === "standard" ? "early" : "standard";
  const baseline = block[baselineKey];
  if (baseline && typeof baseline.mean_c === "number") {
    const delta = Number((stats.mean_c - baseline.mean_c).toFixed(2));
    const deltaRef = id();
    ev.push({
      evidence_id: deltaRef,
      metric: "window_mean_delta_c",
      label: lang === "en" ? "Mean difference vs baseline window" : "与基准时段均值差",
      value: delta,
      unit: "°C",
      source_component: "GHCN_STATION",
      source_ref: "station_observations",
      data_mode: "REAL",
    });
    const contrast =
      block[
        windowKey === "early"
          ? "contrast_early_vs_standard"
          : windowKey === "afternoon"
            ? "contrast_afternoon_vs_standard"
            : null
      ];
    if (lang === "en") {
      compareSentence = ` Against the ${baselineKey} window (${windowLabel(occ.windows_bjt[baselineKey])}), the mean difference is ${delta > 0 ? "+" : ""}${delta}°C [${deltaRef}]`;
      if (contrast && typeof contrast.n_paired_days === "number") {
        const consRef = id();
        const consistent =
          windowKey === "early" ? contrast.early_direction_consistent_days : contrast.afternoon_direction_consistent_days;
        ev.push({
          evidence_id: consRef,
          metric: "direction_consistent_days",
          label: "Direction-consistent paired days",
          value: consistent,
          unit: `/${contrast.n_paired_days} days`,
          source_component: "GHCN_STATION",
          source_ref: "station_observations",
          data_mode: "REAL",
        });
        compareSentence += `, confirmed on ${consistent}/${contrast.n_paired_days} day-paired contrasts [${consRef}]`;
      } else {
        compareSentence += " (window-mean difference only)";
      }
      compareSentence += ".";
    } else {
      compareSentence = ` 与${WINDOW_NAMES["zh-CN"][baselineKey]}（${windowLabel(occ.windows_bjt[baselineKey])}）相比，均值差 ${delta > 0 ? "+" : ""}${delta}°C [${deltaRef}]`;
      if (contrast && typeof contrast.n_paired_days === "number") {
        const consRef = id();
        const consistent =
          windowKey === "early" ? contrast.early_direction_consistent_days : contrast.afternoon_direction_consistent_days;
        ev.push({
          evidence_id: consRef,
          metric: "direction_consistent_days",
          label: "方向一致的配对日",
          value: consistent,
          unit: `/${contrast.n_paired_days} 天`,
          source_component: "GHCN_STATION",
          source_ref: "station_observations",
          data_mode: "REAL",
        });
        compareSentence += `，${contrast.n_paired_days} 个配对日中 ${consistent} 天方向一致 [${consRef}]`;
      } else {
        compareSentence += "（窗口均值直接比较）";
      }
      compareSentence += "。";
    }
  }

  const ranking = WINDOW_KEYS.map((k) => ({
    key: k,
    mean: block[k] && typeof block[k].mean_c === "number" ? block[k].mean_c : null,
  }))
    .filter((r) => r.mean != null)
    .sort((a, b) => a.mean - b.mean);
  const cooler = ranking.find((r) => r.key !== windowKey && r.mean < stats.mean_c);
  let coolerSentence = "";
  if (cooler) {
    const coolRef = id();
    const coolDelta = Number((cooler.mean - stats.mean_c).toFixed(2));
    ev.push({
      evidence_id: coolRef,
      metric: "cooler_alternative_delta_c",
      label: lang === "en" ? "Coolest alternative window delta" : "最凉备选时段温差",
      value: coolDelta,
      unit: "°C",
      source_component: "GHCN_STATION",
      source_ref: "station_observations",
      data_mode: "REAL",
    });
    coolerSentence =
      lang === "en"
        ? ` The historically coolest alternative is ${cooler.key} (${windowLabel(occ.windows_bjt[cooler.key])}), ${Math.abs(coolDelta)}°C cooler on window means [${coolRef}] — historically cooler, NOT proven safe.`
        : ` 历史上最凉的备选时段是${WINDOW_NAMES["zh-CN"][cooler.key]}（${windowLabel(occ.windows_bjt[cooler.key])}），均值低 ${Math.abs(coolDelta)}°C [${coolRef}]——仅是历史更凉，不等于已证明安全。`;
  }

  const ge32Pct = denom > 0 && typeof stats.hours_ge32 === "number" ? Number(((stats.hours_ge32 / denom) * 100).toFixed(1)) : null;
  const extremeSentence = extremeRef
    ? lang === "en"
      ? ` The summer recorded ${extreme} station days at or above 35°C [${extremeRef}].`
      : ` 该年夏季站点 ≥35°C 极端日共 ${extreme} 天 [${extremeRef}]。`
    : "";
  const answer =
    lang === "en"
      ? `In the ${year} historical case study (station observations — ${occ.truth_source} [${truthRef}]), the ${windowKey} work window (${label}, Beijing time) averaged ${stats.mean_c.toFixed(1)}°C [${meanRef}], peaking at ${stats.peak_c != null ? stats.peak_c.toFixed(1) : "—"}°C [${peakRef}]. It recorded ${stats.hours_ge32} hours ≥32°C of ${denom} window-hours${ge32Pct != null ? ` (${ge32Pct}%)` : ""} [${ge32Ref}][${denomRef}] and ${stats.hours_ge35} hours ≥35°C [${ge35Ref}].${extremeSentence}${compareSentence}${coolerSentence} Boundaries: historical case study — not a forecast, no WBGT or occupational heat-stress assessment, site-specific, and lower historical temperature does not prove safe working conditions.`
      : `在 ${year} 年历史案例研究中（站点观测——${occ.truth_source} [${truthRef}]），${WINDOW_NAMES["zh-CN"][windowKey]}时段（${label}，北京时间）平均气温 ${stats.mean_c.toFixed(1)}°C [${meanRef}]，观测峰值 ${stats.peak_c != null ? stats.peak_c.toFixed(1) : "—"}°C [${peakRef}]。该时段 ≥32°C 共 ${stats.hours_ge32} 小时（占 ${denom} 个时段小时${ge32Pct != null ? `，${ge32Pct}%` : ""}）[${ge32Ref}][${denomRef}]，≥35°C 共 ${stats.hours_ge35} 小时 [${ge35Ref}]。${extremeSentence}${compareSentence}${coolerSentence} 边界：历史案例研究——非预报、无 WBGT 或职业热应激指数、仅代表萧山站点，历史更凉不等于已证明作业安全。`;

  return responseEnvelope(answer, ev, [{ tool_name: "planner_window_lookup", status: "completed", duration_ms: 0, result_count: 1 }], []);
}

const LLM_SYSTEM_PROMPT = {
  en: `You are HeatSafe 2030's climate-intelligence assistant serving city officers, vulnerable groups (seniors 65+, children 0–14), commuters/outdoor workers, and researchers.
You receive (1) the user's question and (2) a VERIFIED deterministic analysis result with evidence ids like [E1].
Mandatory rules:
- Explain, synthesize, and give practical urban-resilience context ONLY from the provided result.
- Every number you write must already exist in the provided answer or evidence values, with its citation like [E2].
- Never invent statistics, forecasts, or health probabilities. Never claim real-time conditions beyond provided telemetry.
- Never mention internal version strings or QA codenames.
- Under 190 words, matching the user's language (English). Clear, calm, direct prose with no preamble.`,
  "zh-CN": `你是 HeatSafe 2030 的城市气候智能决策助手，服务政府部门、银发长者（65+）、少年儿童（0–14）、通勤与户外劳动者及科研人员。
你会收到 (1) 用户问题与 (2) 经核验的确定性分析结果（含 [E1] 证据编号）。
强制规则：
- 只围绕所提供的数据结果进行深度解读与实用建议延展。
- 写出的每个数字都必须存在于给定答案或证据数值中，并附带 [E2] 等引用编号。
- 绝不编造新统计值、预报或健康概率；除已提供的实时参考外，不声称掌握额外实时状况。
- 不要提及内部版本号或工程代号。
- 190 字以内，使用清晰克制的中文，直接作答，无多余开场白。`,
};

function extractNumbers(text) {
  // Strip [E#] citations and cell coordinate IDs (R16-C13 / M4B-R-...) so citing
  // a cell code never triggers a false numeric rejection, and merge thousands separators.
  const cleaned = String(text || "")
    .replace(/\[E\d+\]/gi, " ")
    .replace(/M4B-R-[A-Z0-9-]+/gi, " ")
    .replace(/\bR\d+-C\d+\b/gi, " ")
    .replace(/(\d),(\d{3})(?!\d)/g, "$1$2");
  return (cleaned.match(/\d+(?:\.\d+)?/g) || []).map(Number);
}

function citationsConsistent(llmAnswer, evidence) {
  const validIds = new Set((evidence || []).map((item) => String(item.evidence_id || "").toUpperCase()).filter(Boolean));
  const cited = String(llmAnswer || "").match(/\[E\d+\]/gi) || [];
  for (const raw of cited) {
    const id = raw.slice(1, -1).toUpperCase();
    if (!validIds.has(id)) return false;
  }
  return true;
}

function numbersConsistent(llmAnswer, deterministicAnswer, evidence) {
  if (!citationsConsistent(llmAnswer, evidence)) return false;
  const allowed = new Set(extractNumbers(deterministicAnswer));
  for (const item of evidence || []) {
    if (typeof item.value === "number" && Number.isFinite(item.value)) allowed.add(item.value);
  }
  const allowedArr = [...allowed];
  for (const n of extractNumbers(llmAnswer)) {
    const ok = allowedArr.some(
      (a) =>
        a === n ||
        Math.abs(a - n) < 1e-9 ||
        String(a) === String(n) ||
        [1, 2, 3, 4, 5, 6].some((k) => Number(a.toPrecision(k)) === n),
    );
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
    active_weights: payload?.context?.weights || null,
    evidence: evidence.map((item) => ({
      id: item.evidence_id,
      metric: item.label || item.metric,
      value: item.value,
      unit: item.unit || undefined,
    })),
  };
  const systemText =
    (locale === "zh-CN" ? LLM_SYSTEM_PROMPT["zh-CN"] : LLM_SYSTEM_PROMPT.en) +
    "\nVERIFIED RESULT JSON:\n" +
    JSON.stringify(compact);
  const protocol = llm.protocol === "openai" ? "openai" : "anthropic";
  const endpoint =
    protocol === "openai"
      ? llm.baseUrl.replace(/\/$/, "") + "/chat/completions"
      : llm.baseUrl.replace(/\/$/, "") + "/v1/messages";
  const headers =
    protocol === "openai"
      ? { "content-type": "application/json", authorization: "Bearer " + llm.apiKey }
      : {
          "content-type": "application/json",
          authorization: "Bearer " + llm.apiKey,
          "x-api-key": llm.apiKey,
          "anthropic-version": "2023-06-01",
        };
  const body =
    protocol === "openai"
      ? {
          model: llm.model || "glm-5.3-flash",
          max_tokens: 2048,
          temperature: 0.2,
          messages: [
            { role: "system", content: systemText },
            { role: "user", content: text },
          ],
        }
      : {
          model: llm.model || "glm-5.3-flash",
          max_tokens: 2048,
          system: systemText,
          messages: [{ role: "user", content: text }],
        };

  const deadline = Date.now() + (llm.timeoutMs || 15000);
  for (let attempt = 0; attempt < 2; attempt++) {
    const remaining = deadline - Date.now();
    if (remaining <= 200) break;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), remaining);
    try {
      const response = await (llm.fetchImpl || fetch)(endpoint, {
        method: "POST",
        headers,
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (!response.ok) continue;
      const data = await response.json();
      let llmAnswer = "";
      if (protocol === "openai") {
        llmAnswer = String(data?.choices?.[0]?.message?.content || "").trim();
      } else {
        const textBlock = (data.content || []).find((b) => b.type === "text");
        llmAnswer = textBlock && typeof textBlock.text === "string" ? textBlock.text.trim() : "";
      }
      if (!llmAnswer || llmAnswer.length < 20) continue;
      if (!numbersConsistent(llmAnswer, deterministic.answer, evidence)) return null;
      return Object.assign({}, deterministic, {
        answer: llmAnswer,
        answer_mode: "PROVIDER_GROUNDED",
        provider: "llm",
        model: data.model || llm.model || "llm",
        latency_ms: 0,
      });
    } catch {
      // retry once, then fail closed to deterministic result
    } finally {
      clearTimeout(timer);
    }
  }
  return null;
}

async function maybeEnhanceWithLLM(payload, deterministic, options) {
  if (
    deterministic &&
    options &&
    options.llm &&
    options.llm.apiKey &&
    options.llm.baseUrl &&
    deterministic.evidence &&
    deterministic.evidence.length > 0
  ) {
    const grounded = await answerWithLLM(payload, deterministic, options.llm);
    if (grounded) return grounded;
  }
  return deterministic;
}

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
    case "live_weather": {
      const det = await liveWeatherResponse(payload.context.live_weather, locale);
      return maybeEnhanceWithLLM(payload, det, options);
    }
    case "weight_sim": {
      const det = await weightSimResponse(payload.context.weights, locale);
      return maybeEnhanceWithLLM(payload, det, options);
    }
    case "explain_grid":
      try {
        const det = await explainGridResponse(intent.gridId, locale, deps);
        return await maybeEnhanceWithLLM(payload, det, options);
      } catch {
        return null;
      }
    case "planner_window":
      try {
        const det = await plannerWindowResponse(intent.year, intent.window, locale, deps);
        return await maybeEnhanceWithLLM(payload, det, options);
      } catch {
        return null;
      }
    default: {
      const deterministic =
        options && typeof options.passthrough === "function" ? await options.passthrough(payload) : null;
      if (!deterministic) return null;
      return maybeEnhanceWithLLM(payload, deterministic, options);
    }
  }
}
