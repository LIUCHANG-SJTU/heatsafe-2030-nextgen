// Type declarations for the dual-engine agent guard module.
export interface GuardIntent {
  kind:
    | "explain_grid"
    | "planner_window"
    | "live_weather"
    | "weight_sim"
    | "out_of_domain"
    | "safety_assessment"
    | "fabrication"
    | "injection"
    | "scenario_request"
    | "no_grid_selected"
    | "passthrough";
  gridId?: string;
  year?: string;
  window?: string;
  scenario?: string | null;
}

export interface GuardEvidenceItem {
  evidence_id: string;
  metric: string;
  label: string;
  value: unknown;
  unit?: string;
  grid_id?: string;
  source_component?: string;
  source_ref?: string;
  data_mode?: string;
  method?: string;
}

export interface GuardResponse {
  request_id: string;
  answer: string;
  evidence: GuardEvidenceItem[];
  tool_trace: Array<{ tool_name: string; status: string; duration_ms: number; result_count: number }>;
  map_actions: Array<{ action: string; grid_ids: string[] }>;
  validation: { status: string; errors: unknown[] };
  answer_mode: "DETERMINISTIC_FALLBACK" | "PROVIDER_GROUNDED";
  provider: "deterministic" | "llm";
  model: string;
  latency_ms: number;
}

export interface GuardDeps {
  getGridDetail: (gridId: string) => Promise<Record<string, any> | null>;
  getResearchJson: () => Promise<Record<string, any> | null>;
}

export interface GuardPayload {
  messages?: { role: string; content: string }[];
  context?: {
    locale?: string;
    selected_grid_id?: string | null;
    planner?: { year?: string; window?: string; scenario?: string | null } | null;
    weights?: Record<string, any> | null;
    live_weather?: Record<string, any> | null;
  };
}

export function classifyIntent(text: string, context: GuardPayload["context"], priorMessages?: GuardPayload["messages"]): GuardIntent;
export function refusalResponse(kind: string, locale: string): GuardResponse;
export function explainGridResponse(gridId: string, locale: string, deps: GuardDeps): Promise<GuardResponse>;
export function plannerWindowResponse(year: string, windowKey: string, locale: string, deps: GuardDeps): Promise<GuardResponse>;
export interface GuardOptions {
  passthrough?: (payload: GuardPayload) => Promise<any>;
  llm?: {
    apiKey: string;
    baseUrl: string;
    model?: string;
    protocol?: "anthropic" | "openai";
    timeoutMs?: number;
    fetchImpl?: typeof fetch;
  } | null;
}

export function guardAgentQuery(payload: GuardPayload, deps: GuardDeps, options?: GuardOptions): Promise<GuardResponse | null>;
