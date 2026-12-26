import { useEffect, useMemo, useRef, useState } from "react";
import { Send, Sparkles, X } from "lucide-react";
import { streamAgent } from "./agentStream";
import { getAgentStatus } from "./agentApi";
import type {
  AgentContext,
  AgentEvidence,
  AgentLiveWeatherContext,
  AgentMapAction,
  AgentMessage,
  AgentResponse,
  AgentWeightsContext,
} from "./types";
import { AgentEvidence as EvidenceCards, evidenceIdsInText } from "./AgentEvidence";
import { useI18n } from "../i18n/useI18n";
import { displayGridCode } from "../lib/format";

type Props = {
  open: boolean;
  onClose: () => void;
  selectedGridId: string | null;
  activeLayer: string;
  focusedHotspotId?: string | null;
  weightsContext?: AgentWeightsContext | null;
  liveWeather?: AgentLiveWeatherContext | null;
  onMapAction: (action: AgentMapAction) => void;
};

export function AgentDrawer({
  open,
  onClose,
  selectedGridId,
  activeLayer,
  focusedHotspotId,
  weightsContext = null,
  liveWeather = null,
  onMapAction,
}: Props) {
  const { locale, t } = useI18n();
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [input, setInput] = useState("");
  const [answer, setAnswer] = useState<AgentResponse | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [draft, setDraft] = useState("");
  const [providerEnabled, setProviderEnabled] = useState(false);
  const [lastPrompt, setLastPrompt] = useState<string | null>(null);
  const previousLocale = useRef(locale);
  const pendingQuestion = useRef<string | null>(null);
  const pendingPlanner = useRef<{ year: string; window: string; scenario?: string | null } | null>(null);
  const [plannerContext, setPlannerContext] = useState<AgentContext["planner"]>(null);

  useEffect(() => {
    const ask = (event: Event) => {
      const detail = (event as CustomEvent).detail;
      if (typeof detail === "string") {
        pendingQuestion.current = detail;
        pendingPlanner.current = null;
      } else if (detail && typeof detail === "object") {
        pendingQuestion.current = detail.question || null;
        pendingPlanner.current = detail.planner || null;
      }
    };
    window.addEventListener("heatsafe:agent-question", ask);
    return () => window.removeEventListener("heatsafe:agent-question", ask);
  }, []);

  useEffect(() => {
    if (!open) return;
    getAgentStatus()
      .then((status) => setProviderEnabled(Boolean(status.enabled)))
      .catch(() => setProviderEnabled(false));
  }, [open]);

  useEffect(() => {
    if (previousLocale.current === locale) return;
    previousLocale.current = locale;
    setMessages([{ role: "assistant", content: t("agent.languageChanged") }]);
    setAnswer(null);
    setDraft("");
    setInput("");
  }, [locale, t]);

  const suggestions = useMemo(
    () =>
      selectedGridId
        ? [
            t("agent.suggestionGridAction"),
            t("agent.suggestionGridWhy"),
            t("agent.suggestionGridCompare"),
            t("agent.suggestionEffect"),
          ]
        : [
            t("agent.suggestionHotspotAction"),
            t("agent.suggestionHotspots"),
            t("agent.suggestionQuery"),
            t("agent.suggestionMethod"),
          ],
    [selectedGridId, t],
  );

  const sendRef = useRef<(text?: string, planner?: AgentContext["planner"]) => Promise<void>>();
  useEffect(() => {
    if (!open) return;
    const question = pendingQuestion.current;
    if (!question) return;
    pendingQuestion.current = null;
    const planner = pendingPlanner.current;
    pendingPlanner.current = null;
    if (planner) setPlannerContext(planner);
    void sendRef.current?.(question, planner ?? undefined);
  }, [open]);

  if (!open) return null;

  const send = async (text = input, plannerOverride?: AgentContext["planner"]) => {
    const content = text.trim();
    if (!content || streaming) return;
    const next = [...messages, { role: "user" as const, content }].slice(-12);
    setMessages(next);
    setInput("");
    setLastPrompt(content);
    setAnswer(null);
    setDraft("");
    setStreaming(true);
    try {
      let tokenStarted = false;
      const response = await streamAgent(
        next,
        {
          locale,
          selected_grid_id: selectedGridId,
          active_layer: activeLayer,
          focused_hotspot_id: focusedHotspotId,
          agent_highlighted_grid_ids: [],
          planner: plannerOverride ?? plannerContext,
          weights: weightsContext,
          live_weather: liveWeather,
        },
        (event) => {
          if (event.type === "status" && !tokenStarted) setDraft(event.data.message);
          if (event.type === "token") {
            setDraft((value) => (tokenStarted ? value + event.data.text : event.data.text));
            tokenStarted = true;
          }
        },
      );
      setDraft("");
      setAnswer(response);
      setMessages((current) => [...current, { role: "assistant" as const, content: response.answer }].slice(-12));
      response.map_actions.forEach(onMapAction);
    } catch {
      const fallback = t("agent.unavailable");
      setMessages((current) => [...current, { role: "assistant" as const, content: fallback }].slice(-12));
      setAnswer({
        request_id: "",
        answer: fallback,
        evidence: [],
        tool_trace: [],
        map_actions: [],
        validation: { status: "FAIL", errors: [] },
        answer_mode: "DETERMINISTIC_FALLBACK",
        provider: "error",
        model: "",
        latency_ms: 0,
      });
    } finally {
      setStreaming(false);
    }
  };
  sendRef.current = send;

  const activeProviderLabel =
    answer?.answer_mode === "PROVIDER_GROUNDED" || providerEnabled
      ? t("agent.realProvider")
      : t("agent.fallbackProvider");

  return (
    <aside className="agent-drawer" role="dialog" aria-label={t("agent.title")}>
      <div className="agent-drawer-header">
        <div>
          <h2>
            <Sparkles size={18} aria-hidden="true" />
            {t("agent.title")}
          </h2>
          <span className="agent-badge">{activeProviderLabel}</span>
        </div>
        <button type="button" className="icon-button" aria-label={t("agent.close")} onClick={onClose}>
          <X size={18} />
        </button>
      </div>

      <div className="agent-context">
        <span>
          {t("agent.selectedGrid")}
          <b title={selectedGridId || undefined}>{selectedGridId ? displayGridCode(selectedGridId) : t("agent.noGrid")}</b>
        </span>
        <span>
          {t("agent.layer")}
          <b>{t(`layers.${activeLayer}` as Parameters<typeof t>[0])}</b>
        </span>
      </div>

      <div className="agent-suggestions">
        {suggestions.map((suggestion) => (
          <button key={suggestion} type="button" onClick={() => send(suggestion)} disabled={streaming}>
            {suggestion}
          </button>
        ))}
      </div>

      <div className="agent-conversation">
        {messages.map((message, index) => (
          <div className={`agent-message ${message.role}`} key={`${message.role}-${index}`}>
            {message.content}
          </div>
        ))}
        {streaming && (
          <div className="agent-message assistant" role="status">
            {draft || t("agent.loading")}
          </div>
        )}
        {answer && !streaming && (
          <div className="agent-verify-row" aria-live="polite">
            <span
              className={`agent-verify-pill ${
                answer.provider === "error"
                  ? "is-error"
                  : answer.answer_mode === "SCOPE_LIMITATION"
                    ? "is-guard"
                    : answer.validation.status === "PASS"
                      ? "is-ok"
                      : "is-fallback"
              }`}
            >
              {answer.provider === "error"
                ? locale === "zh-CN"
                  ? "请求未完成"
                  : "Request failed"
                : answer.answer_mode === "SCOPE_LIMITATION"
                  ? locale === "zh-CN"
                    ? "边界拒答 · 安全守卫"
                    : "Boundary guard"
                  : answer.validation.status === "PASS"
                    ? locale === "zh-CN"
                      ? answer.answer_mode === "PROVIDER_GROUNDED"
                        ? "数值校验通过"
                        : "实测数据摘要 · 已核验"
                      : answer.answer_mode === "PROVIDER_GROUNDED"
                        ? "Numeric check passed"
                        : "Verified data summary"
                    : locale === "zh-CN"
                      ? "离线摘要"
                      : "Fallback summary"}
            </span>
            {answer.provider === "error" && lastPrompt && (
              <button type="button" className="agent-retry-btn" onClick={() => void send(lastPrompt)}>
                {locale === "zh-CN" ? "重试" : "Retry"}
              </button>
            )}
          </div>
        )}
        {answer && !streaming && (
          <EvidenceCards
            items={answer.evidence as AgentEvidence[]}
            citedEvidenceIds={evidenceIdsInText(answer.answer)}
            onGridClick={(id) => onMapAction({ action: "select_grid", grid_ids: [id] })}
          />
        )}
      </div>

      <form
        className="agent-composer"
        onSubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder={t("agent.placeholder")}
          aria-label={t("agent.ask")}
          maxLength={4000}
        />
        <button type="submit" aria-label={t("agent.send")} disabled={!input.trim() || streaming}>
          <Send size={17} />
        </button>
      </form>
      <button
        type="button"
        className="agent-clear"
        onClick={() => {
          setMessages([]);
          setAnswer(null);
          setDraft("");
        }}
      >
        {t("agent.clear")}
      </button>
    </aside>
  );
}
