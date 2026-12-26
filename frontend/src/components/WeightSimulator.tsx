import { Download, RotateCcw, SlidersHorizontal, Users, Building2, Baby, HeartHandshake, Scale } from "lucide-react";
import { useI18n } from "../i18n/useI18n";
import { formatPopulation, displayGridCode } from "../lib/format";
import {
  BASELINE_AGE_WEIGHTS,
  BASELINE_WEIGHTS,
  PERSONA_PRESETS,
  type AgeWeights,
  type PersonaKey,
  type RiskWeights,
  type SimulationResult,
} from "../lib/weightSim";

interface Props {
  activePersona: PersonaKey | "custom";
  weights: RiskWeights;
  ageWeights: AgeWeights;
  sim: SimulationResult | null;
  onSelectPersona: (key: PersonaKey) => void;
  onChangeWeights: (next: RiskWeights) => void;
  onChangeAgeWeights: (next: AgeWeights) => void;
  onReset: () => void;
}

const PERSONA_ICONS: Record<PersonaKey, typeof Scale> = {
  balanced: Scale,
  seniors: HeartHandshake,
  children: Baby,
  commuters: Users,
  urban: Building2,
};

export function WeightSimulator({
  activePersona,
  weights,
  ageWeights,
  sim,
  onSelectPersona,
  onChangeWeights,
  onChangeAgeWeights,
  onReset,
}: Props) {
  const { locale, t } = useI18n();
  const isZh = locale === "zh-CN";
  const pct = (v: number) => `${Math.round(v * 100)}%`;

  const wSum = weights.hazard + weights.exposure + weights.vulnerability + weights.adaptive || 1;
  const aSum = ageWeights.elderly + ageWeights.children + ageWeights.working || 1;

  const macroSliders: Array<{ key: keyof RiskWeights; label: string; color: string; share: number }> = [
    { key: "hazard", label: t("grid.hazard"), color: "var(--heat)", share: weights.hazard / wSum },
    { key: "exposure", label: t("grid.exposure"), color: "var(--warn)", share: weights.exposure / wSum },
    { key: "vulnerability", label: t("grid.vulnerability"), color: "var(--iris)", share: weights.vulnerability / wSum },
    { key: "adaptive", label: t("grid.adaptiveDeficit"), color: "var(--green)", share: weights.adaptive / wSum },
  ];

  const ageSliders: Array<{ key: keyof AgeWeights; label: string; color: string; share: number }> = [
    { key: "elderly", label: t("sim.ageElderly"), color: "var(--iris)", share: ageWeights.elderly / aSum },
    { key: "children", label: t("sim.ageChildren"), color: "var(--brand)", share: ageWeights.children / aSum },
    { key: "working", label: t("sim.ageWorking"), color: "var(--warn)", share: ageWeights.working / aSum },
  ];

  const isDirty = sim ? !sim.isBaseline : false;

  const exportPolicyBrief = () => {
    if (!sim) return;
    const esc = (v: unknown) => String(v ?? "—").replace(/&/g, "&amp;").replace(/</g, "&lt;");
    const personaName = t(`sim.persona.${activePersona === "custom" ? "balanced" : activePersona}` as Parameters<typeof t>[0]);
    const label = activePersona === "custom" ? (isZh ? "自定义权重" : "Custom weights") : personaName;
    const generatedAt = new Date().toISOString().replace("T", " ").slice(0, 16) + " UTC";
    const rows = sim.top10
      .map(
        (r) =>
          `<tr><td>#${r.simRank}</td><td><b>${esc(displayGridCode(r.grid_id))}</b></td><td>${r.simScore.toFixed(1)}</td><td>${
            r.rankShift === 0 ? "—" : r.rankShift > 0 ? `↑${r.rankShift}` : `↓${Math.abs(r.rankShift)}`
          }</td><td>${formatPopulation(r.population, locale)}</td><td>${
            r.lst != null ? r.lst.toFixed(1) + "°C" : "—"
          }</td><td>${r.green != null ? (r.green * 100).toFixed(1) + "%" : "—"}</td></tr>`,
      )
      .join("");
    const html = `<!doctype html><html lang="${isZh ? "zh-CN" : "en"}"><head><meta charset="utf-8"><title>HeatSafe 2030 · ${
      isZh ? "政策权重推演简报" : "Policy Sensitivity Brief"
    }</title><style>body{font-family:'PingFang SC','Microsoft YaHei UI',system-ui,sans-serif;max-width:860px;margin:36px auto;padding:0 24px;color:#0f2a2f;background:#f2f6f5}.card{background:#fff;border:1px solid #d6e1de;border-radius:12px;padding:28px 32px}h1{font-family:'STKaiti','KaiTi','Noto Serif SC',serif;font-size:28px;margin:0 0 6px}h2{font-size:15px;color:#0f6a6e;border-bottom:1px solid #d6e1de;padding-bottom:6px;margin:24px 0 10px}.meta{font-size:12.5px;color:#4b656a;margin-bottom:14px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0}.kpi{background:#f6f9f8;border:1px solid #d6e1de;border-radius:8px;padding:12px}.kpi span{display:block;font-size:11.5px;color:#4b656a}.kpi strong{display:block;font-size:20px;margin-top:4px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #d6e1de;padding:8px 10px;text-align:left}th{background:#ebf1ef}.note{background:#fdf1ec;border-left:3px solid #c84a27;padding:12px 14px;font-size:12.5px;line-height:1.65;margin-top:18px;border-radius:0 6px 6px 0}</style></head><body><div class="card"><h1>HeatSafe 2030 · ${
      isZh ? "政策权重推演简报" : "Policy Sensitivity Brief"
    }</h1><div class="meta">${isZh ? "视角" : "Lens"}: <b>${esc(label)}</b> · ${isZh ? "生成时间" : "Generated"}: ${generatedAt}</div><div class="kpis"><div class="kpi"><span>${isZh ? "秩相关 ρ" : "Spearman ρ"}</span><strong>${sim.spearmanRho.toFixed(3)}</strong></div><div class="kpi"><span>${isZh ? "前十重合" : "Top-10 Overlap"}</span><strong>${sim.top10Overlap} / 10</strong></div><div class="kpi"><span>${isZh ? "高风险圈人口" : "High-Risk Pop"}</span><strong>${formatPopulation(sim.highRiskPopSim, locale)}</strong></div><div class="kpi"><span>${isZh ? "均风险分" : "Mean Risk"}</span><strong>${sim.meanRiskSim.toFixed(1)}</strong></div></div><h2>${
      isZh ? "权重配置" : "Weight Allocation"
    }</h2><table><tr><th>H</th><th>E</th><th>V</th><th>1-A</th><th>65+</th><th>0–14</th><th>15–64</th></tr><tr><td>${pct(sim.weightsNormalized.hazard)}</td><td>${pct(sim.weightsNormalized.exposure)}</td><td>${pct(sim.weightsNormalized.vulnerability)}</td><td>${pct(sim.weightsNormalized.adaptive)}</td><td>${pct(sim.ageWeightsNormalized.elderly)}</td><td>${pct(sim.ageWeightsNormalized.children)}</td><td>${pct(sim.ageWeightsNormalized.working)}</td></tr></table><h2>${
      isZh ? "前十优先街区" : "Top 10 Priority Cells"
    }</h2><table><tr><th>#</th><th>${isZh ? "街区" : "Cell"}</th><th>${isZh ? "推演分" : "Score"}</th><th>${isZh ? "位次变化" : "Shift"}</th><th>${isZh ? "常住人口" : "Pop"}</th><th>LST</th><th>${isZh ? "绿地" : "Green"}</th></tr>${rows}</table><div class="note">${
      isZh
        ? "本简报基于杭州萧山 315 个实测陆地格网开展敏感性推演，基准模型（40/25/20/15）保持冻结。15–64 岁占比按常住人口补集代理，未直接观测日间通勤流入。"
        : "Generated via live sensitivity analysis over 315 real land cells in Hangzhou Xiaoshan. The canonical baseline (40/25/20/15) remains frozen. Working-age share (15–64) reflects residential demographics rather than daytime commuter inflow."
    }</div></div></body></html>`;
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `heatsafe-policy-brief-${activePersona}.html`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section id="simulator" className="section-block sim-section">
      <div className="section-title">
        <div>
          <h2>{t("sim.title")}</h2>
          <p className="section-sub">{t("sim.subtitle")}</p>
        </div>
        <div className="sim-head-actions">
          <button type="button" className="outline-button" onClick={exportPolicyBrief} disabled={!sim}>
            <Download size={15} aria-hidden="true" />
            {isZh ? "导出推演简报" : "Export Policy Brief"}
          </button>
          {isDirty && (
            <button type="button" className="outline-button" onClick={onReset} title={t("sim.reset")}>
              <RotateCcw size={15} aria-hidden="true" />
              {t("sim.reset")}
            </button>
          )}
        </div>
      </div>

      <div className="persona-strip" role="tablist" aria-label={t("sim.presetsAria")}>
        {PERSONA_PRESETS.map((preset) => {
          const Icon = PERSONA_ICONS[preset.key];
          const active = activePersona === preset.key;
          return (
            <button
              key={preset.key}
              type="button"
              role="tab"
              aria-selected={active}
              className={`persona-tab ${active ? "active" : ""}`}
              onClick={() => onSelectPersona(preset.key)}
            >
              <Icon size={16} aria-hidden="true" />
              <span>
                <strong>{t(`sim.persona.${preset.key}` as Parameters<typeof t>[0])}</strong>
                <small>{t(`sim.personaDesc.${preset.key}` as Parameters<typeof t>[0])}</small>
              </span>
            </button>
          );
        })}
      </div>

      <div className="sim-layout">
        <div className="sim-controls-panel">
          <div className="sim-group-head">
            <SlidersHorizontal size={15} aria-hidden="true" />
            <strong>{t("sim.macroTitle")}</strong>
            <span>{t("sim.autoNormalized")}</span>
          </div>

          <div className="sim-weight-bar" aria-hidden="true">
            {macroSliders.map((s) => (
              <i key={s.key} style={{ width: `${s.share * 100}%`, background: s.color }} />
            ))}
          </div>

          <div className="sim-sliders">
            {macroSliders.map((s) => (
              <label key={s.key} className="sim-slider-row">
                <span className="sim-slider-label">
                  <i className="sim-dot" style={{ background: s.color }} />
                  {s.label}
                </span>
                <input
                  type="range"
                  min={0}
                  max={60}
                  step={1}
                  value={weights[s.key]}
                  aria-label={s.label}
                  onChange={(e) => onChangeWeights({ ...weights, [s.key]: Number(e.target.value) })}
                />
                <strong>{pct(s.share)}</strong>
              </label>
            ))}
          </div>

          {sim?.hasAgeShares && (
            <div className="sim-age-block">
              <div className="sim-group-head">
                <Users size={15} aria-hidden="true" />
                <strong>{t("sim.ageTitle")}</strong>
                <span>{t("sim.ageNote")}</span>
              </div>
              <div className="sim-sliders">
                {ageSliders.map((s) => (
                  <label key={s.key} className="sim-slider-row">
                    <span className="sim-slider-label">
                      <i className="sim-dot" style={{ background: s.color }} />
                      {s.label}
                    </span>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      step={5}
                      value={ageWeights[s.key]}
                      aria-label={s.label}
                      onChange={(e) => onChangeAgeWeights({ ...ageWeights, [s.key]: Number(e.target.value) })}
                    />
                    <strong>{pct(s.share)}</strong>
                  </label>
                ))}
              </div>
            </div>
          )}

          <p className="sim-disclaimer">
            {isZh
              ? `基准 40/25/20/15 冻结，滑块仅作敏感性推演；15–64 岁为常住人口代理。`
              : `Baseline 40/25/20/15 stays frozen; 15–64 share reflects residential demographics.`}
          </p>
        </div>

        <div className="sim-metrics-panel">
          <div className="sim-kpi-grid">
            <div className="sim-kpi">
              <span>{t("sim.spearman")}</span>
              <strong>{sim ? sim.spearmanRho.toFixed(3) : "—"}</strong>
              <small>{t("sim.spearmanSub")}</small>
            </div>
            <div className="sim-kpi">
              <span>{t("sim.overlap")}</span>
              <strong>{sim && sim.top10.length > 0 ? `${sim.top10Overlap} / ${sim.top10.length}` : "—"}</strong>
              <small>{t("sim.overlapSub")}</small>
            </div>
            <div className="sim-kpi">
              <span>{t("sim.highRiskPop")}</span>
              <strong>{sim ? formatPopulation(sim.highRiskPopSim, locale) : "—"}</strong>
              <small>
                {sim && Math.abs(sim.highRiskPopSim - sim.highRiskPopBaseline) >= 1
                  ? `${sim.highRiskPopSim >= sim.highRiskPopBaseline ? "+" : "−"}${formatPopulation(Math.abs(sim.highRiskPopSim - sim.highRiskPopBaseline), locale)} ${isZh ? "较基准" : "vs baseline"}`
                  : t("sim.highRiskPopSub")}
              </small>
            </div>
            <div className="sim-kpi">
              <span>{t("sim.maxShift")}</span>
              <strong>
                {sim?.maxShift && sim.maxShift.shift !== 0
                  ? `${displayGridCode(sim.maxShift.grid_id)} ${sim.maxShift.shift > 0 ? "↑" : "↓"}${Math.abs(sim.maxShift.shift)}`
                  : isZh
                    ? "无变化"
                    : "Unchanged"}
              </strong>
              <small>{t("sim.maxShiftSub")}</small>
            </div>
          </div>

          <div className="sim-persona-insight">
            <strong>{t("sim.focusHeading")}</strong>
            <p>{t(`sim.focusBody.${activePersona === "custom" ? "balanced" : activePersona}` as Parameters<typeof t>[0])}</p>
          </div>
        </div>
      </div>
    </section>
  );
}
