import { useMemo } from "react";
import type { DemoGridCollection } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { displayGridCode, formatPopulation } from "../lib/format";
import { computeStructureStats } from "../lib/weightSim";

interface Props {
  grids: DemoGridCollection | undefined;
  selectedId: string | null;
  onSelect: (gridId: string) => void;
}

export function UrbanStructurePanel({ grids, selectedId, onSelect }: Props) {
  const { locale, t } = useI18n();
  const isZh = locale === "zh-CN";
  const stats = useMemo(() => (grids ? computeStructureStats(grids) : null), [grids]);

  if (!stats) return null;

  const W = 640;
  const H = 290;
  const padL = 48;
  const padR = 20;
  const padT = 18;
  const padB = 42;
  const lstVals = stats.points.map((p) => p.lst);
  const yMin = Math.floor(Math.min(...lstVals) - 1);
  const yMax = Math.ceil(Math.max(...lstVals) + 1);
  const x = (g: number) => padL + g * (W - padL - padR);
  const y = (lst: number) => padT + (1 - (lst - yMin) / Math.max(1, yMax - yMin)) * (H - padT - padB);

  const regStart = stats.intercept;
  const regEnd = stats.intercept + stats.slopePer10PctGreen * 10;

  const tierColors: Record<"low" | "mid" | "high", string> = {
    low: "var(--heat)",
    mid: "var(--warn)",
    high: "var(--green)",
  };
  const tierLabels: Record<"low" | "mid" | "high", string> = {
    low: isZh ? "低绿地高硬化 (<20%)" : "Dense impervious (<20% green)",
    mid: isZh ? "混合街区 (20–50%)" : "Mixed canopy (20–50%)",
    high: isZh ? "高绿地生态区 (≥50%)" : "High green cover (≥50%)",
  };
  const lstSpan = Math.max(1, Math.max(...stats.tiers.map((ti) => ti.meanLst)) - Math.min(...stats.tiers.map((ti) => ti.meanLst)));

  return (
    <section id="structure" className="section-block structure-section">
      <div className="section-title">
        <div>
          <h2>{t("structure.title")}</h2>
          <p className="section-sub">{t("structure.subtitle")}</p>
        </div>
      </div>

      <div className="structure-layout">
        <div className="structure-chart-card">
          <div className="structure-chart-head">
            <strong>{t("structure.scatterTitle")}</strong>
            <span>
              r = {stats.pearsonR.toFixed(2)} ·{" "}
              {stats.slopePer10PctGreen > 0 ? "+" : ""}
              {stats.slopePer10PctGreen.toFixed(2)}°C / +10% {isZh ? "绿地" : "green"}
            </span>
          </div>

          <svg viewBox={`0 0 ${W} ${H}`} className="structure-svg" role="img" aria-label={t("structure.scatterTitle")}>
            {[0, 0.25, 0.5, 0.75, 1].map((f) => {
              const lv = yMin + f * (yMax - yMin);
              return (
                <g key={f}>
                  <line x1={padL} x2={W - padR} y1={y(lv)} y2={y(lv)} stroke="var(--line)" strokeWidth="1" />
                  <text x={padL - 8} y={y(lv) + 4} textAnchor="end" fontSize="11" fill="var(--muted)">
                    {lv.toFixed(0)}°
                  </text>
                </g>
              );
            })}
            {[0, 0.25, 0.5, 0.75, 1].map((f) => (
              <text key={f} x={x(f)} y={H - 18} textAnchor="middle" fontSize="11" fill="var(--muted)">
                {Math.round(f * 100)}%
              </text>
            ))}
            <text x={(padL + W - padR) / 2} y={H - 2} textAnchor="middle" fontSize="11" fill="var(--muted-dim)">
              {isZh ? "有效陆地绿地覆盖率 (Sentinel-2)" : "Valid land green fraction (Sentinel-2)"}
            </text>

            <line
              x1={x(0)}
              y1={y(regStart)}
              x2={x(1)}
              y2={y(regEnd)}
              stroke="var(--brand)"
              strokeWidth="2"
              strokeDasharray="5 4"
              opacity="0.85"
            />

            {stats.points.map((pt) => {
              const isSelected = pt.grid_id === selectedId;
              const fill = pt.risk >= 75 ? "#c84a27" : pt.risk >= 55 ? "#d28c2d" : "#1f7a5a";
              return (
                <circle
                  key={pt.grid_id}
                  cx={x(pt.green)}
                  cy={y(pt.lst)}
                  r={isSelected ? 7 : 3.6}
                  fill={fill}
                  fillOpacity={isSelected ? 1 : 0.65}
                  stroke={isSelected ? "var(--ink)" : "var(--surface)"}
                  strokeWidth={isSelected ? 2.2 : 0.6}
                  className="scatter-point"
                  onClick={() => onSelect(pt.grid_id)}
                >
                  <title>{`${displayGridCode(pt.grid_id)} · ${isZh ? "绿地" : "Green"} ${(pt.green * 100).toFixed(1)}% · LST ${pt.lst.toFixed(1)}°C · ${isZh ? "风险" : "Risk"} ${pt.risk.toFixed(1)}`}</title>
                </circle>
              );
            })}
          </svg>
          <p className="structure-note">{t("structure.note")}</p>
        </div>

        <div className="structure-tiers-card">
          <h3>{t("structure.tiersTitle")}</h3>
          <div className="tier-list">
            {stats.tiers.map((tier) => {
              const barPct = Math.max(12, ((tier.meanLst - (yMin - 1)) / (yMax - yMin + 1)) * 100);
              return (
                <div key={tier.key} className="tier-row">
                  <div className="tier-head">
                    <span>{tierLabels[tier.key]}</span>
                    <strong>{tier.meanLst.toFixed(1)}°C</strong>
                  </div>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${Math.min(100, barPct)}%`, background: tierColors[tier.key] }} />
                  </div>
                  <div className="tier-meta">
                    <span>{isZh ? `${tier.count} 个格网` : `${tier.count} cells`}</span>
                    <span>{isZh ? `均风险 ${tier.meanRisk.toFixed(1)}` : `Avg risk ${tier.meanRisk.toFixed(1)}`}</span>
                    <span>{isZh ? `人口 ${formatPopulation(tier.population, locale)}` : `Pop ${formatPopulation(tier.population, locale)}`}</span>
                  </div>
                </div>
              );
            })}
          </div>
          <p className="structure-caveat">
            {isZh
              ? `高硬化区均温高出高绿地区 ${lstSpan.toFixed(1)}°C（相关性统计，点击散点定位）。`
              : `Impervious cells average ${lstSpan.toFixed(1)}°C above high-green cells (correlational; click dots to locate).`}
          </p>
        </div>
      </div>
    </section>
  );
}
