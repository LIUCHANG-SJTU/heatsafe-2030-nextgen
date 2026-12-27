import { useMemo, useState } from "react";
import { ArrowUpRight, MapPin } from "lucide-react";
import type { DemoGridCollection } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { displayGridCode } from "../lib/format";
import { compareCoolingPlacement, extractMclpCells } from "../lib/mclp";
import type { SimulationResult } from "../lib/weightSim";

interface Props {
  grids: DemoGridCollection | undefined;
  sim: SimulationResult | null;
  onSelect: (gridId: string) => void;
}

export function CoolingPlannerCard({ grids, sim, onSelect }: Props) {
  const { locale } = useI18n();
  const isZh = locale === "zh-CN";
  const [stationCount, setStationCount] = useState(3);

  const result = useMemo(() => {
    if (!grids?.features?.length) return null;
    const scoreMap = new Map<string, number>();
    if (sim) {
      for (const [gid, row] of sim.byGridId.entries()) scoreMap.set(gid, row.simScore);
    }
    const props = grids.features.map((f) => f.properties);
    const cells = extractMclpCells(props, scoreMap);
    return compareCoolingPlacement(cells, stationCount, 2, 14);
  }, [grids, sim, stationCount]);

  if (!result) return null;

  return (
    <section id="cooling-planner" className="section-block mclp-section">
      <div className="section-title">
        <div>
          <h2>{isZh ? "纳凉驿站最优选址（MCLP）" : "Cooling Shelter Placement (MCLP)"}</h2>
          <p className="section-sub">
            {isZh
              ? "对比传统 GIS 热点贪心选点与精确最大覆盖选址（500 m 步行半径），避免相邻站点服务圈重叠浪费预算。"
              : "Compare naive GIS hotspot ranking against exact Maximal Covering Location Problem (500 m walk radius) over real Hangzhou Xiaoshan cells."}
          </p>
        </div>
        <div className="mclp-head-controls">
          <div className="mclp-k-pills" role="group" aria-label={isZh ? "驿站数量" : "Station count"}>
            {[2, 3, 4].map((k) => (
              <button
                key={k}
                type="button"
                className={stationCount === k ? "active" : ""}
                onClick={() => setStationCount(k)}
              >
                {isZh ? `${k} 座驿站` : `${k} shelters`}
              </button>
            ))}
          </div>
          <a
            href="https://optimind-studio.pages.dev/"
            target="_blank"
            rel="noreferrer"
            className="outline-button"
            style={{ textDecoration: "none" }}
          >
            {isZh ? "跨站校验 · Optimind" : "Verify via Optimind"}
            <ArrowUpRight size={14} aria-hidden="true" />
          </a>
        </div>
      </div>

      <div className="mclp-card">
        <div className="mclp-bars">
          <div className="mclp-bar-row">
            <div className="mclp-bar-meta">
              <strong>{isZh ? "传统 GIS 热点贪心" : "Naive GIS Hotspot Greedy"}</strong>
              <span>{result.greedyPct.toFixed(1)}% · {result.greedyCovered.toLocaleString("en-US")}</span>
            </div>
            <div className="mclp-track">
              <i style={{ width: `${Math.min(100, result.greedyPct)}%`, background: "var(--muted-dim)" }} />
            </div>
            <div className="mclp-sites">
              {result.greedySites.map((gid) => (
                <button key={gid} type="button" onClick={() => onSelect(gid)}>
                  <MapPin size={11} aria-hidden="true" />
                  {displayGridCode(gid)}
                </button>
              ))}
            </div>
          </div>

          <div className="mclp-bar-row">
            <div className="mclp-bar-meta">
              <strong>
                {isZh ? "精确 MCLP 最大覆盖" : "Exact MCLP Placement"}
                {result.gainDemand > 0 && (
                  <em className="mclp-gain">
                    +{result.gainDemand.toLocaleString("en-US")} (+{result.gainPct.toFixed(1)} pp)
                  </em>
                )}
              </strong>
              <span>{result.exactPct.toFixed(1)}% · {result.exactCovered.toLocaleString("en-US")}</span>
            </div>
            <div className="mclp-track">
              <i style={{ width: `${Math.min(100, result.exactPct)}%`, background: "var(--brand)" }} />
            </div>
            <div className="mclp-sites exact">
              {result.exactSites.map((gid) => (
                <button key={gid} type="button" onClick={() => onSelect(gid)}>
                  <MapPin size={11} aria-hidden="true" />
                  {displayGridCode(gid)}
                </button>
              ))}
            </div>
          </div>
        </div>

        <p className="mclp-foot">
          {isZh
            ? `基于当前风险权重下的 ${result.candidatesEvaluated} 个高需求候选格网精确组合求解（分母：全区风险加权常住需求总和 ${result.totalDemand.toLocaleString("en-US")}），仅作规划辅助推演，实际选址需结合物业与电网可达性勘察。`
            : `Exact combinatorial optimization over the top ${result.candidatesEvaluated} high-demand candidate cells (denominator: ${result.totalDemand.toLocaleString("en-US")} risk-weighted resident demand). Planning aid only — field site access and power audits remain required.`}
        </p>
      </div>
    </section>
  );
}
