import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { useI18n } from "../i18n/useI18n";

interface Step {
  zh: string;
  en: string;
  go: () => void;
}

export function DemoTour() {
  const { locale } = useI18n();
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);

  useEffect(() => {
    const dismissed = window.localStorage.getItem("heatsafe-tour-done") === "1";
    if (dismissed) setOpen(false);
  }, []);

  const close = () => {
    setOpen(false);
    window.localStorage.setItem("heatsafe-tour-done", "1");
  };

  const scrollTo = (id: string) => {
    window.location.hash = "";
    setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }), 60);
  };

  const steps: Step[] = [
    {
      zh: "融合公开多源数据：Landsat 9 热红外、Sentinel-2 光学植被、WorldPop 2026 人口结构、ERA5-Land 与地面实测站点。",
      en: "Grounded in open sources: Landsat 9 thermal, Sentinel-2 canopy, WorldPop 2026 demographics, ERA5-Land, and ground station records.",
      go: () => {
        window.location.hash = "";
      },
    },
    {
      zh: "5×5 km 空间地图：400 个 250 m 格网（315 陆地可分析，85 水域排除），右上角提供独立实时气象。",
      en: "Hangzhou Xiaoshan 5×5 km atlas: 400 cells of 250 m (315 land, 85 excluded water), paired with an independent live weather feed.",
      go: () => scrollTo("map"),
    },
    {
      zh: "多元人群权重推演：一键切换银发关怀、童护友好、通勤劳动者或城市更新视角，实时查看地图重绘与热点排序敏感度。",
      en: "Policy Weight Lab: switch between Senior Care, Child Zones, Commuters, and Urban Canopy to watch rankings update live with Spearman ρ stability.",
      go: () => scrollTo("simulator"),
    },
    {
      zh: "城市结构解析：绿地覆盖率与地表温度（LST）散点回归，点击任一圆点即可在地图定位对应街区。",
      en: "Urban Form diagnostics: green cover vs surface temperature across all 315 land cells. Click any dot to focus it on the map.",
      go: () => scrollTo("structure"),
    },
    {
      zh: "高温行动规划：覆盖施工、配送、职场通勤、赛事与校园训练，对比四个实测北京时间窗口并可一键导出精美行动简报。",
      en: "Heat Action Planner: compares four observed Beijing-time windows across construction, delivery, commuting, events, and youth training.",
      go: () => scrollTo("planner"),
    },
    {
      zh: "科研验证工作台：公开四年跨年校准增益（约 35% MAE 下降），也坦诚呈现 2024 年 8 月负迁移失败案例与空间边界。",
      en: "Research Validation Studio: shares ~35% cross-year calibration gains alongside the honest August 2024 negative-transfer failure.",
      go: () => {
        window.location.hash = "#/research/validation";
      },
    },
    {
      zh: "双引擎循证助手：确定性科学引擎产出全部数值与依据，大语言模型在严格数值一致性校验下提供清晰解读。",
      en: "Dual-engine AI Agent: deterministic tools supply every number and citation while the LLM interprets results under a hard numeric gate.",
      go: () => {
        window.location.hash = "";
        window.dispatchEvent(new CustomEvent("heatsafe:open-agent"));
      },
    },
  ];

  useEffect(() => {
    const onOpen = () => {
      setStep(0);
      setOpen(true);
    };
    window.addEventListener("heatsafe:open-tour", onOpen);
    return () => window.removeEventListener("heatsafe:open-tour", onOpen);
  }, []);

  if (!open) {
    return null;
  }

  const current = steps[step];
  const text = locale === "zh-CN" ? current.zh : current.en;
  return (
    <aside
      className="tour-card"
      role="dialog"
      aria-label={locale === "zh-CN" ? "快速导览" : "Guided tour"}
      aria-live="polite"
    >
      <div className="tour-head">
        <span className="tour-step">
          {step + 1} / {steps.length}
        </span>
        <button
          type="button"
          className="tour-close"
          onClick={close}
          aria-label={locale === "zh-CN" ? "退出导览" : "Exit tour"}
        >
          <X size={15} />
        </button>
      </div>
      <p className="tour-text">{text}</p>
      <div className="tour-actions">
        <button type="button" onClick={() => setStep((s) => Math.max(0, s - 1))} disabled={step === 0}>
          {locale === "zh-CN" ? "上一步" : "Prev"}
        </button>
        {step < steps.length - 1 ? (
          <button
            type="button"
            className="tour-primary"
            onClick={() => {
              current.go();
              setStep((s) => s + 1);
            }}
          >
            {locale === "zh-CN" ? "下一步" : "Next"}
          </button>
        ) : (
          <button type="button" className="tour-primary" onClick={close}>
            {locale === "zh-CN" ? "完成" : "Done"}
          </button>
        )}
        <button type="button" onClick={close}>
          {locale === "zh-CN" ? "跳过" : "Skip"}
        </button>
      </div>
    </aside>
  );
}
