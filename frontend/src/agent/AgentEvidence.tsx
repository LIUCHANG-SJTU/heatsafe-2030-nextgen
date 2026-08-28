import type { AgentEvidence } from "./types";
import { formatFraction, formatPopulation, formatScore, formatTemperature } from "../lib/format";

function valueLabel(item: AgentEvidence): string {
  if (item.value == null) return "—";
  if (item.metric === "population_total" || item.unit === "people") return formatPopulation(Number(item.value));
  if (item.metric === "risk_score" || item.unit === "/100" || item.unit === "points") return formatScore(Number(item.value));
  if (item.metric === "lst_median_c" || item.unit === "°C") return formatTemperature(Number(item.value));
  if (typeof item.value === "number" && item.value >= 0 && item.value <= 1) return formatFraction(Number(item.value));
  return String(item.value);
}

export function AgentEvidence({ items, onGridClick }: { items: AgentEvidence[]; onGridClick: (gridId: string) => void }) {
  if (!items.length) return null;
  return <div className="agent-evidence"><div className="agent-evidence-title">DATA USED · 数据依据</div><div className="agent-evidence-grid">{items.slice(0, 12).map((item) => <button className="agent-evidence-card" key={item.evidence_id} onClick={() => item.grid_id && onGridClick(item.grid_id)} disabled={!item.grid_id}><span>{item.label} <small>[{item.evidence_id}]</small></span><strong>{valueLabel(item)}</strong><em>{item.source_component}</em></button>)}</div></div>;
}
