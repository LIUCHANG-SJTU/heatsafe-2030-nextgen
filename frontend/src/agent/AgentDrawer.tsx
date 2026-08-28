import { useEffect, useMemo, useState } from "react";
import { Bot, Send, X } from "lucide-react";
import { streamAgent } from "./agentStream";
import { getAgentStatus } from "./agentApi";
import type { AgentContext, AgentEvidence, AgentMapAction, AgentMessage, AgentResponse } from "./types";
import { AgentEvidence as EvidenceCards } from "./AgentEvidence";

type Props = { open: boolean; onClose: () => void; selectedGridId: string | null; activeLayer: string; focusedHotspotId?: string | null; onMapAction: (action: AgentMapAction) => void };

export function AgentDrawer({ open, onClose, selectedGridId, activeLayer, focusedHotspotId, onMapAction }: Props) {
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [input, setInput] = useState("");
  const [answer, setAnswer] = useState<AgentResponse | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [draft, setDraft] = useState("");
  const [providerEnabled, setProviderEnabled] = useState(false);
  useEffect(() => { if (!open) return; getAgentStatus().then((status) => setProviderEnabled(status.enabled)).catch(() => setProviderEnabled(false)); }, [open]);
  const suggestions = useMemo(() => selectedGridId ? ["为什么这个网格风险高？", "它和 Top 1 有什么区别？", "如何向评委解释这个风险模型？", "如果绿地增加20%，风险会下降多少？"] : ["为什么 Top 1 风险最高？", "解释当前 Top 3 热点", "哪些区域人口暴露高但绿地较好？", "如何向评委解释这个风险模型？"], [selectedGridId]);
  if (!open) return null;
  const send = async (text = input) => {
    const content = text.trim(); if (!content || streaming) return;
    const next = [...messages, { role: "user" as const, content }].slice(-12);
    setMessages(next); setInput(""); setAnswer(null); setDraft(""); setStreaming(true);
    try {
      const response = await streamAgent(next, { selected_grid_id: selectedGridId, active_layer: activeLayer, focused_hotspot_id: focusedHotspotId, agent_highlighted_grid_ids: [] }, (event) => { if (event.type === "token") setDraft((value) => value + event.data.text); });
      setAnswer(response); setMessages((current) => [...current, { role: "assistant" as const, content: response.answer }].slice(-12));
      response.map_actions.forEach(onMapAction);
    } catch (error) {
      setAnswer({ request_id: "", answer: error instanceof Error ? error.message : "Agent unavailable", evidence: [], tool_trace: [], map_actions: [], validation: { status: "FAIL", errors: [] }, answer_mode: "DETERMINISTIC_FALLBACK", provider: "error", model: "", latency_ms: 0 });
    } finally { setStreaming(false); }
  };
  return <aside className="agent-drawer" role="dialog" aria-label="HeatSafe Intelligence Agent"><div className="agent-drawer-header"><div><span className="eyebrow">HEATSAFE INTELLIGENCE</span><h2><Bot size={18} /> Grounded AI Copilot</h2><span className="agent-badge">{providerEnabled ? "REAL PROVIDER · API v1" : "DETERMINISTIC FALLBACK · REAL DATA"}</span></div><button className="icon-button" aria-label="Close Agent" onClick={onClose}><X size={17} /></button></div><div className="agent-context"><span>SELECTED GRID <b>{selectedGridId || "No grid selected"}</b></span><span>LAYER <b>{activeLayer.replaceAll("_", " ")}</b></span></div><div className="agent-suggestions">{suggestions.map((suggestion) => <button key={suggestion} onClick={() => send(suggestion)} disabled={streaming}>{suggestion}</button>)}</div><div className="agent-conversation">{messages.map((message, index) => <div className={`agent-message ${message.role}`} key={`${message.role}-${index}`}>{message.content}</div>)}{(draft || streaming) && <div className="agent-message assistant">{draft || "正在读取 HeatSafe 数据…"}</div>}{answer && !streaming && <EvidenceCards items={answer.evidence as AgentEvidence[]} onGridClick={(id) => onMapAction({ action: "select_grid", grid_ids: [id] })} />}</div><form className="agent-composer" onSubmit={(event) => { event.preventDefault(); void send(); }}><input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Ask HeatSafe…" aria-label="Ask HeatSafe" maxLength={4000} /><button type="submit" aria-label="Send question" disabled={!input.trim() || streaming}><Send size={16} /></button></form><button className="agent-clear" onClick={() => { setMessages([]); setAnswer(null); setDraft(""); }}>Clear conversation</button></aside>;
}
