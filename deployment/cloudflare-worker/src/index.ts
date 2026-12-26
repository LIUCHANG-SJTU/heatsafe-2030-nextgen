import { EvidenceLedger } from "./contracts";
import { gridActionsTool, hotspotActionsTool } from "./actions";
import { answerAgent, status as deterministicStatus } from "./agent";
import { guardAgentQuery } from "./agentGuard";
import { artifact, grids, byId, executeTool, PUBLIC_TOOLS } from "./tools";
import { validateAnswer } from "./validator";
import { simulatePolicyWeights, type SimulateInput } from "./simulate";

export interface Env {
  ASSETS?: Fetcher;
  HEATSAFE_LLM_API_KEY?: string;
  HEATSAFE_LLM_BASE_URL?: string;
  HEATSAFE_LLM_MODEL?: string;
  HEATSAFE_LLM_PROTOCOL?: "anthropic" | "openai";
}

const CORS_HEADERS = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, OPTIONS",
  "access-control-allow-headers": "content-type, accept",
};

const SECURITY_HEADERS = {
  "x-content-type-options": "nosniff",
  "referrer-policy": "strict-origin-when-cross-origin",
  "permissions-policy": "geolocation=(), camera=(), microphone=()",
};

// Enriched GeoJSON properties so the Policy Weight & Equity Lab works identically
// on live Cloudflare deployments — including 3-group age sliders (65+ / 0–14 / 15–64).
const COMPACT_KEYS = [
  "grid_id",
  "analysis_status",
  "analysis_reasons",
  "ranking_eligible",
  "landsat_quality_flag",
  "sentinel_quality_flag",
  "risk_score",
  "risk_percentile_within_aoi",
  "hazard_score",
  "exposure_score",
  "vulnerability_score",
  "adaptive_capacity_score",
  "population_total",
  "population_age_0_14",
  "population_age_65_plus",
  "elderly_share",
  "child_share",
  "lst_median_c",
  "ndvi_median_land",
  "green_fraction_land",
  "water_fraction_grid",
  "spatial_heat_score",
  "primary_driver",
];

function buildJson(data: unknown, statusCode = 200, extraHeaders: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(data), {
    status: statusCode,
    headers: {
      "content-type": "application/json; charset=utf-8",
      ...CORS_HEADERS,
      ...SECURITY_HEADERS,
      ...extraHeaders,
    },
  });
}

function logEvent(event: Record<string, unknown>) {
  console.log(JSON.stringify({ service: "heatsafe-2030", ts: new Date().toISOString(), ...event }));
}

function sseEvent(event: string, data: unknown): string {
  return `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
}

const MAX_BODY_BYTES = 128 * 1024;
const AGENT_TIMEOUT_MS = 16000;
const MAX_AGENT_CONCURRENCY = 4;
let activeAgentCalls = 0;

class PayloadTooLargeError extends Error {
  constructor() {
    super(`Request body exceeds ${MAX_BODY_BYTES} bytes limit.`);
  }
}

async function readJsonWithLimit(request: Request, maxBytes = MAX_BODY_BYTES): Promise<any> {
  const declaredLength = Number(request.headers.get("content-length") || 0);
  if (Number.isFinite(declaredLength) && declaredLength > maxBytes) {
    throw new PayloadTooLargeError();
  }
  if (!request.body) {
    throw new Error("Request body is required.");
  }
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    if (!value) continue;
    total += value.byteLength;
    if (total > maxBytes) {
      await reader.cancel().catch(() => {});
      throw new PayloadTooLargeError();
    }
    chunks.push(value);
  }
  const combined = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    combined.set(chunk, offset);
    offset += chunk.byteLength;
  }
  const text = new TextDecoder().decode(combined);
  if (!text.trim()) throw new Error("Request body must be valid JSON.");
  return JSON.parse(text);
}

function llmFromEnv(env: Env) {
  if (!env.HEATSAFE_LLM_API_KEY || !env.HEATSAFE_LLM_BASE_URL) return null;
  return {
    apiKey: env.HEATSAFE_LLM_API_KEY,
    baseUrl: env.HEATSAFE_LLM_BASE_URL,
    model: env.HEATSAFE_LLM_MODEL || "glm-5.3-flash",
    protocol: (env.HEATSAFE_LLM_PROTOCOL === "openai" ? "openai" : "anthropic") as "anthropic" | "openai",
    timeoutMs: AGENT_TIMEOUT_MS,
  };
}

function buildFeatureCollection() {
  return {
    type: "FeatureCollection",
    name: "heatsafe_hangzhou_2026",
    features: grids.map((grid) => ({
      type: "Feature",
      id: grid.grid_id,
      geometry: grid.geometry,
      properties: {
        ...Object.fromEntries(COMPACT_KEYS.map((key) => [key, grid[key] ?? null])),
        H: grid.hazard_score,
        E: grid.exposure_score,
        V: grid.vulnerability_score,
        A: grid.adaptive_capacity_score,
      },
    })),
  };
}

function cleanTemporal(tc: Record<string, any> | null | undefined) {
  if (!tc || typeof tc !== "object") return tc;
  return { ...tc, temporal_context_id: String(tc.temporal_context_id || "").replace("pilot_v1", "hangzhou") };
}

function gridDetailPayload(id: string) {
  const grid = byId.get(id);
  if (!grid) return null;
  return {
    ...grid,
    temporal_context_id: String(grid.temporal_context_id || "").replace("pilot_v1", "hangzhou"),
    methods: artifact.methods,
    quality: {
      lst_valid_fraction: grid.lst_valid_fraction,
      sentinel_valid_fraction: grid.sentinel_valid_fraction,
      analysis_status: grid.analysis_status,
    },
    provenance: {
      source_ids: grid.source_ids,
      archive: "HeatSafe Hangzhou Xiaoshan Open Climate Archive",
    },
    temporal_context: cleanTemporal(artifact.temporal_context),
  };
}

async function runAgent(payload: any, env: Env, origin: string) {
  const started = Date.now();
  const saturated = activeAgentCalls >= MAX_AGENT_CONCURRENCY;
  const llm = saturated ? null : llmFromEnv(env);
  if (llm) activeAgentCalls += 1;
  try {
    const deps = {
      getGridDetail: async (gridId: string) => gridDetailPayload(gridId),
      getResearchJson: async () => {
        if (!env.ASSETS) return null;
        const res = await env.ASSETS.fetch(new Request(`${origin}/research/calibration.json`));
        return res.ok ? res.json() : null;
      },
    };
    const guarded = await guardAgentQuery(payload, deps, {
      llm,
      passthrough: async (p: any) => answerAgent(p),
    });
    const out = guarded ?? answerAgent(payload);
    const totalElapsed = Date.now() - started;
    // Strip internal upstream model name from public response payloads while keeping mode & validation transparent.
    return {
      ...out,
      model: out.answer_mode === "PROVIDER_GROUNDED" ? "ai-grounded" : out.answer_mode === "SCOPE_LIMITATION" ? "boundary-guard" : "deterministic",
      telemetry: {
        budget_ms: AGENT_TIMEOUT_MS,
        total_elapsed_ms: totalElapsed,
        budget_exceeded: totalElapsed > AGENT_TIMEOUT_MS,
        concurrency_fallback: saturated,
      },
    };
  } finally {
    if (llm) activeAgentCalls = Math.max(0, activeAgentCalls - 1);
  }
}

async function handleStream(payload: any, env: Env, origin: string, requestId: string): Promise<Response> {
  const locale = payload?.context?.locale === "zh-CN" ? "zh-CN" : "en";
  const frames: string[] = [
    sseEvent("request", { request_id: requestId }),
    sseEvent("status", {
      message: locale === "en" ? "Reading spatial & observation records…" : "正在检索空间与观测档案…",
    }),
  ];
  try {
    const result = await runAgent(payload, env, origin);
    result.request_id = requestId;
    for (const trace of result.tool_trace || []) frames.push(sseEvent("tool", trace));
    if (result.evidence?.length) frames.push(sseEvent("evidence", { items: result.evidence }));
    frames.push(
      sseEvent("status", {
        message: locale === "en" ? "Validating numeric consistency…" : "正在校验数值一致性…",
      }),
    );
    const chunks = result.answer.match(/.{1,12}/g) || [result.answer];
    for (const chunk of chunks) frames.push(sseEvent("token", { text: chunk }));
    frames.push(sseEvent("done", result));
  } catch (err) {
    logEvent({ level: "error", request_id: requestId, path: "/api/agent/stream", message: String(err) });
    frames.push(
      sseEvent("error", {
        request_id: requestId,
        code: "AGENT_REQUEST_FAILED",
        message: locale === "en" ? "HeatSafe Agent request failed." : "智能助手请求失败。",
      }),
    );
  }
  return new Response(frames.join(""), {
    headers: {
      "content-type": "text/event-stream; charset=utf-8",
      "cache-control": "no-store",
      "x-accel-buffering": "no",
      "x-request-id": requestId,
      ...CORS_HEADERS,
      ...SECURITY_HEADERS,
    },
  });
}

async function fetchHandler(request: Request, env: Env): Promise<Response> {
  const requestId = crypto.randomUUID();
  const started = Date.now();
  const url = new URL(request.url);
  const path = url.pathname;
  const reqHeader = { "x-request-id": requestId };

  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: { ...CORS_HEADERS, ...SECURITY_HEADERS, ...reqHeader } });
  }

  try {
    if (path === "/health") {
      const aiEnabled = Boolean(llmFromEnv(env));
      return buildJson(
        {
          status: "ok",
          service: "heatsafe-2030",
          data_mode: "REAL",
          llm_enabled: aiEnabled,
          engine: aiEnabled ? "ai-grounded" : "deterministic",
          grid_count: grids.length,
          limits: {
            body_bytes: MAX_BODY_BYTES,
            agent_timeout_ms: AGENT_TIMEOUT_MS,
            max_agent_concurrency: MAX_AGENT_CONCURRENCY,
          },
        },
        200,
        { "cache-control": "no-store", ...reqHeader },
      );
    }

    if (path === "/api/capabilities") {
      return buildJson(
        {
          service: "HeatSafe 2030",
          scientific_status: "PRELIMINARY_HEURISTIC",
          coverage: {
            area: "Hangzhou Xiaoshan 5 km x 5 km",
            resolution_m: 250,
            total_cells: grids.length,
            analyzable_land: artifact.summary.analyzable_land_grid_count,
            excluded_water: artifact.summary.water_excluded_grid_count,
          },
          limits: {
            body_bytes: MAX_BODY_BYTES,
            agent_timeout_ms: AGENT_TIMEOUT_MS,
            max_agent_concurrency: MAX_AGENT_CONCURRENCY,
          },
          sources: [
            { name: "Landsat 9", role: "Land surface temperature", license: "Public domain (USGS)" },
            { name: "Sentinel-2", role: "NDVI, canopy cover, water mask", license: "Copernicus Open License" },
            { name: "WorldPop 2026", role: "Population & age structure", license: "CC-BY 4.0" },
            { name: "ERA5-Land", role: "Regional temporal heat context", license: "Copernicus License" },
            { name: "GHCNh (NOAA NCEI)", role: "Hourly station validation (2023-2026)", license: "Public domain" },
          ],
          endpoints: {
            summary: "GET /api/summary",
            grids: "GET /api/grids",
            grid_detail: "GET /api/grids/:id",
            grid_actions: "GET /api/actions/grid/:id",
            hotspot_actions: "GET /api/actions/hotspots",
            policy_simulate: "POST /api/simulate",
            export_geojson: "GET /api/export/geojson",
            agent_status: "GET /api/agent/status",
            agent_query: "POST /api/agent/query",
            agent_stream: "POST /api/agent/stream",
          },
          agent: {
            dual_engine: true,
            numeric_consistency_gate: true,
            llm_enabled: Boolean(llmFromEnv(env)),
            tools: PUBLIC_TOOLS,
          },
          disclosures: {
            site_specific_calibration: true,
            urban_transfer_unverified: true,
            spatial_scale_mismatch: true,
            august_2024_negative_transfer_disclosed: true,
          },
          scientific_boundaries: [
            "Relative spatial risk within the analyzed 5 km x 5 km area — not mortality or morbidity probabilities.",
            "Historical work-window statistics are not forecasts and exclude WBGT / humidity / radiation.",
            "Working-age share (15-64) reflects residential demographics rather than daytime commuter inflow.",
            "Station calibration applies only to Xiaoshan station and its 4.38 km ERA5-Land grid cell; transfer to 315 urban cells is unverified.",
          ],
        },
        200,
        { "cache-control": "public, max-age=300", ...reqHeader },
      );
    }

    if (path === "/api/summary") {
      const payload: Record<string, any> = Object.fromEntries(
        Object.entries(artifact).filter(
          ([key]) => !["grids", "api_version", "demo_revision", "qa_contract_version"].includes(key),
        ),
      );
      payload.demo_id = "heatsafe_hangzhou_2026";
      if (payload.quality_summary && typeof payload.quality_summary === "object") {
        const { qa_contract_version: _qcv, ...cleanQuality } = payload.quality_summary;
        payload.quality_summary = cleanQuality;
      }
      if (payload.temporal_context && typeof payload.temporal_context === "object") {
        payload.temporal_context = {
          ...payload.temporal_context,
          temporal_context_id: String(payload.temporal_context.temporal_context_id || "").replace("pilot_v1", "hangzhou"),
        };
      }
      if (payload.aoi?.event && typeof payload.aoi.event === "object") {
        payload.aoi = {
          ...payload.aoi,
          event: {
            ...payload.aoi.event,
            temporal_context_id: String(payload.aoi.event.temporal_context_id || "").replace("pilot_v1", "hangzhou"),
          },
        };
      }
      return buildJson(payload, 200, { "cache-control": "public, max-age=300", ...reqHeader });
    }

    if (path === "/api/grids") {
      return buildJson(buildFeatureCollection(), 200, { "cache-control": "public, max-age=300", ...reqHeader });
    }

    if (path === "/api/export/geojson") {
      return buildJson(buildFeatureCollection(), 200, {
        "content-disposition": 'attachment; filename="heatsafe-hangzhou-xiaoshan.geojson"',
        "cache-control": "public, max-age=300",
        ...reqHeader,
      });
    }

    if (path.startsWith("/api/grids/")) {
      const id = decodeURIComponent(path.split("/").pop() || "");
      const detail = gridDetailPayload(id);
      if (!detail) return buildJson({ detail: "Cell not found" }, 404, reqHeader);
      return buildJson(detail, 200, { "cache-control": "public, max-age=300", ...reqHeader });
    }

    if (path === "/api/simulate" && request.method === "POST") {
      const body = (await readJsonWithLimit(request)) as SimulateInput;
      const result = simulatePolicyWeights(grids, body || {});
      logEvent({ level: "info", request_id: requestId, path, rho: result.metrics.spearman_rho, ms: Date.now() - started });
      return buildJson(result, 200, { "cache-control": "no-store", ...reqHeader });
    }

    if (path === "/api/actions/hotspots") {
      const limit = Math.max(1, Math.min(10, Number(url.searchParams.get("limit") ?? 5)));
      const result = new EvidenceLedger().append(hotspotActionsTool(limit));
      return buildJson(result.data, 200, { "cache-control": "public, max-age=300", ...reqHeader });
    }

    if (path.startsWith("/api/actions/grid/")) {
      const id = decodeURIComponent(path.split("/").pop() || "");
      if (!byId.has(id)) return buildJson({ detail: "Cell not found" }, 404, reqHeader);
      const result = new EvidenceLedger().append(gridActionsTool(id));
      return buildJson(result.data, 200, { "cache-control": "public, max-age=300", ...reqHeader });
    }

    if (path === "/api/agent/status") {
      const llm = llmFromEnv(env);
      const base = deterministicStatus();
      return buildJson(
        {
          ...base,
          enabled: Boolean(llm),
          provider_kind: llm ? "ai-gateway" : "deterministic",
          model: "",
          limits: {
            body_bytes: MAX_BODY_BYTES,
            agent_timeout_ms: AGENT_TIMEOUT_MS,
            max_agent_concurrency: MAX_AGENT_CONCURRENCY,
          },
          tools: [...PUBLIC_TOOLS, "live_weather_feed", "policy_weight_summary", "planner_window_lookup"],
        },
        200,
        { "cache-control": "no-store", ...reqHeader },
      );
    }

    if (path === "/api/agent/query" && request.method === "POST") {
      const payload = await readJsonWithLimit(request);
      const result = await runAgent(payload, env, url.origin);
      logEvent({
        level: "info",
        request_id: requestId,
        path,
        mode: result.answer_mode,
        provider: result.provider,
        budget_ms: result.telemetry?.budget_ms,
        ms: Date.now() - started,
      });
      return buildJson(result, 200, { "cache-control": "no-store", ...reqHeader });
    }

    if (path === "/api/agent/stream" && request.method === "POST") {
      const payload = await readJsonWithLimit(request);
      return await handleStream(payload, env, url.origin, requestId);
    }

    if (path.startsWith("/api/")) {
      return buildJson({ detail: "Not Found" }, 404, reqHeader);
    }

    if (env.ASSETS) {
      return env.ASSETS.fetch(request);
    }
    return new Response("Not Found", { status: 404, headers: { ...SECURITY_HEADERS, ...reqHeader } });
  } catch (err: any) {
    if (err instanceof PayloadTooLargeError) {
      logEvent({ level: "warn", request_id: requestId, path, status: 413, message: err.message });
      return buildJson({ detail: err.message }, 413, reqHeader);
    }
    logEvent({ level: "error", request_id: requestId, path, message: err?.message ?? String(err) });
    return buildJson({ detail: err?.message ?? "Request failed" }, 422, reqHeader);
  }
}

export const __test = {
  executeTool: (name: string, payload: any) =>
    new EvidenceLedger().append(
      name === "recommend_actions"
        ? payload.scope === "hotspots"
          ? hotspotActionsTool(payload.limit ?? 5)
          : gridActionsTool(payload.grid_id, payload.limit ?? 3)
        : executeTool(name, payload),
    ),
  validateAnswer,
  answerAgent,
  simulatePolicyWeights,
};

export default { fetch: fetchHandler };
