// Phase 2.7 Task G — evaluator demo tour. Non-intrusive: a single
// position-fixed card with step/next/prev/skip; every step links to a
// REAL implemented view. No fabricated predictions — each step's copy
// states what the data actually shows.
import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { useI18n } from "../i18n/useI18n";

interface Step { zh: string; en: string; go: () => void }

export function DemoTour() {
  const { locale } = useI18n();
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);

  useEffect(() => {
    // Phase 2.7 visual pass: the tour NEVER auto-expands — first-time
    // visitors see only the small "Demo Tour" entry pill, so the page is
    // never dimmed or covered on arrival.
    const dismissed = window.localStorage.getItem("heatsafe-tour-done") === "1";
    if (dismissed) setOpen(false);
  }, []);

  const close = () => { setOpen(false); window.localStorage.setItem("heatsafe-tour-done", "1"); };
  const steps: Step[] = [
    { zh: "城市高温问题与真实数据：本平台全部基于公开可溯源数据（WorldPop / Landsat / Sentinel-2 / ERA5-Land / GHCNh）。", en: "Urban heat, real data only: WorldPop, Landsat, Sentinel-2, ERA5-Land, GHCNh — every number traceable.", go: () => { window.location.hash = ""; } },
    { zh: "杭州 5×5 km 研究区：400 个 250 m 格网，315 个可分析陆地 + 85 个水域排除。", en: "Hangzhou 5×5 km AOI: 400 grids of 250 m — 315 analyzable land, 85 water-excluded.", go: () => { window.location.hash = ""; } },
    { zh: "点击任一高风险格网查看详情（默认选中风险第一名 R16-C13）。", en: "Click any high-risk grid (top-1 R16-C13 selected by default).", go: () => { window.location.hash = ""; window.dispatchEvent(new CustomEvent("tour:focus-map")); } },
    { zh: "评分构成与 Evidence：H/E/V/A 四维贡献点与数据来源在右侧面板可查。", en: "Score contributions (H/E/V/A) and Evidence are in the side panel.", go: () => { window.location.hash = ""; } },
    { zh: "进入科研验证工作台：2023–2026 四年观测 × ERA5-Land。", en: "Enter the Research Validation Studio: 2023–2026 observations × ERA5-Land.", go: () => { window.location.hash = "#/research/validation"; } },
    { zh: "校准改善：2023 训练的常数偏差使 2025/2026 完整夏季 MAE 下降约 35%（1.66→1.07 / 1.65→1.06）。", en: "Calibration gain: a 2023-trained constant bias cuts full-summer MAE ~35% on 2025/2026 (1.66→1.07 / 1.65→1.06).", go: () => { window.location.hash = "#/research/validation"; } },
    { zh: "失败案例同级展示：2024 年 8 月校准后 MAE 反升（1.22→1.71），46/93 天变差。", en: "Failure shown as first-class: Aug 2024 worsens after calibration (1.22→1.71), 46/93 days worse.", go: () => { window.location.hash = "#/research/validation"; } },
    { zh: "空间边界：结论仅适用于萧山机场站与其 4.38 km 的 ERA5 格点，不可外推城区。", en: "Spatial boundary: results apply ONLY to the airport station and its 4.38 km grid cell — not the urban area.", go: () => { window.location.hash = "#/research/validation"; } },
    { zh: "职业作业时段：研究情景，仅有环境气温分布；无个体暴露、无 WBGT、无健康结局。", en: "Work-window analysis: research scenario, ambient temperature only — no WBGT, no health outcomes.", go: () => { window.location.hash = "#/research/validation"; } },
    { zh: "治理价值：确定性 Agent、九项只读工具、fail-closed 证据校验——下一步是城区独立站点验证。", en: "Governance: deterministic agent, nine read-only tools, fail-closed evidence. Next: an independent urban station.", go: () => { window.location.hash = ""; } },
  ];
  if (!open) {
    return (
      <button className="tour-reopen" onClick={() => { setStep(0); setOpen(true); }} aria-label="Demo Tour">
        {locale === "zh-CN" ? "演示导览" : "Demo Tour"}
      </button>
    );
  }
  const current = steps[step];
  const text = locale === "zh-CN" ? current.zh : current.en;
  return (
    <aside className="tour-card" role="dialog" aria-label={locale === "zh-CN" ? "演示导览" : "Demo tour"} aria-live="polite">
      <div className="tour-head">
        <span className="tour-step">{step + 1} / {steps.length}</span>
        <button className="tour-close" onClick={close} aria-label={locale === "zh-CN" ? "退出导览" : "Exit tour"}><X size={14} /></button>
      </div>
      <p className="tour-text">{text}</p>
      <div className="tour-actions">
        <button onClick={() => setStep((s) => Math.max(0, s - 1))} disabled={step === 0}>{locale === "zh-CN" ? "上一步" : "Prev"}</button>
        {step < steps.length - 1 ? (
          <button className="tour-primary" onClick={() => { current.go(); setStep((s) => s + 1); }}>{locale === "zh-CN" ? "下一步" : "Next"}</button>
        ) : (
          <button className="tour-primary" onClick={close}>{locale === "zh-CN" ? "完成" : "Done"}</button>
        )}
        <button onClick={close}>{locale === "zh-CN" ? "跳过" : "Skip"}</button>
      </div>
    </aside>
  );
}
