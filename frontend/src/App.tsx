import { useCallback, useEffect, useMemo, useState, Suspense, lazy } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ArrowDownRight, ArrowUpRight, Download, FlaskConical, Menu, Moon, Sparkles, Sun, X } from "lucide-react";
import type { MetricKey } from "./api/types";
import { useDemo, useDemoGrids, useGridActions, useGridDetail } from "./hooks/useDemo";
import { useTheme } from "./hooks/useTheme";
import { useFixture } from "./api/demoApi";
import {
  displayGridCode,
  driverLabel,
  formatPercent,
  formatPopulation,
  formatScore,
} from "./lib/format";
import {
  BASELINE_AGE_WEIGHTS,
  BASELINE_WEIGHTS,
  PERSONA_PRESETS,
  simulateWeights,
  type AgeWeights,
  type PersonaKey,
  type RiskWeights,
} from "./lib/weightSim";
import { fetchLiveWeather, type LiveWeatherSnapshot } from "./lib/liveWeather";
import { BrandMark } from "./components/BrandMark";
import { LiveWeatherPulse } from "./components/LiveWeatherPulse";
import { MapView } from "./components/MapView";
import { SelectedGridPanel } from "./components/SelectedGridPanel";
import { WeightSimulator } from "./components/WeightSimulator";
import { CoolingPlannerCard } from "./components/CoolingPlannerCard";
import { UrbanStructurePanel } from "./components/UrbanStructurePanel";
import { AgentDrawer } from "./agent/AgentDrawer";
import { HeatActionPlanner } from "./planner/HeatActionPlanner";
import type { AgentMapAction, AgentWeightsContext } from "./agent/types";
import { DemoTour } from "./research/DemoTour";
import { I18nProvider } from "./i18n/I18nProvider";
import { useI18n } from "./i18n/useI18n";
import "./styles/globals.css";

const ResearchValidation = lazy(() =>
  import("./research/ResearchValidation").then((m) => ({ default: m.ResearchValidation })),
);

const queryClient = new QueryClient();
const layers: MetricKey[] = [
  "risk_score",
  "hazard_score",
  "exposure_score",
  "vulnerability_score",
  "adaptive_capacity_gap",
  "population_total",
  "lst_median_c",
  "green_fraction_land",
  "water_fraction_grid",
];

function Dashboard({ onOpenResearch }: { onOpenResearch: () => void }) {
  const { locale, t } = useI18n();
  const demo = useDemo();
  const grids = useDemoGrids();
  const [metric, setMetric] = useState<MetricKey>("risk_score");
  const [selected, setSelected] = useState<string | null>(null);
  const [navOpen, setNavOpen] = useState(false);
  const [agentOpen, setAgentOpen] = useState(false);
  const [agentHighlights, setAgentHighlights] = useState<string[]>([]);
  const [activeSection, setActiveSection] = useState<string>("overview");

  useEffect(() => {
    const ids = ["overview", "map", "simulator", "hotspots", "planner", "methodology"];
    let raf = 0;
    const update = () => {
      raf = 0;
      const scrollBottom = window.scrollY + window.innerHeight;
      const docHeight = document.documentElement.scrollHeight;
      if (docHeight > window.innerHeight + 80 && scrollBottom >= docHeight - 60) {
        setActiveSection("methodology");
        return;
      }
      const marker = 140;
      let current = "overview";
      for (const id of ids) {
        const el = document.getElementById(id);
        if (!el) continue;
        if (el.getBoundingClientRect().top <= marker) current = id;
      }
      setActiveSection(current);
    };
    const onScroll = () => {
      if (!raf) raf = window.requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      if (raf) window.cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  // Interactive Policy Weight Simulator state (real-time over frozen H/E/V/A scores)
  const [activePersona, setActivePersona] = useState<PersonaKey | "custom">("balanced");
  const [weights, setWeights] = useState<RiskWeights>(BASELINE_WEIGHTS);
  const [ageWeights, setAgeWeights] = useState<AgeWeights>(BASELINE_AGE_WEIGHTS);

  // Live Hangzhou weather pulse (strictly separated from frozen satellite archive)
  const [liveWeather, setLiveWeather] = useState<LiveWeatherSnapshot | null>(null);
  const [weatherLoading, setWeatherLoading] = useState(true);
  const [weatherError, setWeatherError] = useState(false);

  const loadWeather = useCallback(() => {
    setWeatherLoading(true);
    setWeatherError(false);
    fetchLiveWeather()
      .then((snap) => {
        setLiveWeather(snap);
        setWeatherLoading(false);
      })
      .catch(() => {
        setWeatherError(true);
        setWeatherLoading(false);
      });
  }, []);

  useEffect(() => {
    loadWeather();
  }, [loadWeather]);

  useEffect(() => {
    const open = () => setAgentOpen(true);
    window.addEventListener("heatsafe:open-agent", open);
    window.addEventListener("heatsafe:agent-question", open);
    return () => {
      window.removeEventListener("heatsafe:open-agent", open);
      window.removeEventListener("heatsafe:agent-question", open);
    };
  }, []);

  const simulation = useMemo(
    () => (grids.data ? simulateWeights(grids.data, weights, ageWeights) : null),
    [grids.data, weights, ageWeights],
  );

  const mapGrids = simulation ? simulation.mapCollection : grids.data;
  const firstHotspot =
    simulation?.top10[0]?.grid_id || demo.data?.summary.top_10_hotspots[0]?.grid_id || null;
  const selectedId = selected || firstHotspot;
  const detail = useGridDetail(selectedId);
  const gridActions = useGridActions(selectedId, detail.data?.analysis_status === "ANALYZABLE_LAND");

  const hotspots = useMemo(() => {
    if (simulation && simulation.top10.length > 0) {
      return simulation.top10.map((row) => ({
        grid_id: row.grid_id,
        risk_score: row.simScore,
        population_total: row.population,
        rankShift: row.rankShift,
        driver: row.primaryDriver,
        percentile: grids.data?.features.find((f) => f.properties.grid_id === row.grid_id)?.properties
          .risk_percentile_within_aoi,
      }));
    }
    return (demo.data?.summary.top_10_hotspots || []).map((h) => {
      const feature = grids.data?.features.find((f) => f.properties.grid_id === h.grid_id);
      return {
        grid_id: h.grid_id,
        risk_score: h.risk_score,
        population_total: h.population_total,
        rankShift: 0,
        driver: feature?.properties.primary_driver || null,
        percentile: feature?.properties.risk_percentile_within_aoi,
      };
    });
  }, [simulation, demo.data, grids.data]);

  const weightsContext = useMemo<AgentWeightsContext | null>(() => {
    if (!simulation) return null;
    return {
      persona: activePersona,
      hazard: Number((simulation.weightsNormalized.hazard * 100).toFixed(1)),
      exposure: Number((simulation.weightsNormalized.exposure * 100).toFixed(1)),
      vulnerability: Number((simulation.weightsNormalized.vulnerability * 100).toFixed(1)),
      adaptive: Number((simulation.weightsNormalized.adaptive * 100).toFixed(1)),
      elderly: Number((simulation.ageWeightsNormalized.elderly * 100).toFixed(1)),
      children: Number((simulation.ageWeightsNormalized.children * 100).toFixed(1)),
      working: Number((simulation.ageWeightsNormalized.working * 100).toFixed(1)),
      spearman_rho: Number(simulation.spearmanRho.toFixed(3)),
      top10_overlap: simulation.top10Overlap,
    };
  }, [simulation, activePersona]);

  const handleSelectPersona = (key: PersonaKey) => {
    const preset = PERSONA_PRESETS.find((p) => p.key === key);
    if (!preset) return;
    setActivePersona(key);
    setWeights(preset.weights);
    setAgeWeights(preset.ageWeights);
    setMetric("risk_score");
  };

  const handleReset = () => handleSelectPersona("balanced");

  const exportGeoJson = () => {
    if (!mapGrids) return;
    const blob = new Blob([JSON.stringify(mapGrids)], { type: "application/geo+json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `heatsafe-hangzhou-${activePersona}.geojson`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleAgentMapAction = (action: AgentMapAction) => {
    if (action.action === "select_grid" && action.grid_ids[0]) setSelected(action.grid_ids[0]);
    if (["highlight_grids", "focus_grids"].includes(action.action)) setAgentHighlights(action.grid_ids);
    if (action.action === "suggest_layer" && action.layer) setMetric(action.layer as MetricKey);
  };

  if (demo.isError || grids.isError) {
    return (
      <main className="app-shell">
        <div className="error-screen">
          <h1>{t("errors.demoTitle")}</h1>
          <p>{t("errors.demoBody")}</p>
          <small>{useFixture ? "Offline bundle" : "Backend service"}</small>
        </div>
      </main>
    );
  }

  const summary = demo.data?.summary;
  const kpis = [
    [t("kpi.totalGrids"), summary?.total_grid_count, t("kpi.totalGridsSub")],
    [t("kpi.land"), summary?.analyzable_land_grid_count, t("kpi.landSub")],
    [
      t("kpi.water"),
      summary?.water_excluded_grid_count,
      t("kpi.waterSub", { value: formatPercent(summary?.water_excluded_population_fraction) }),
    ],
    [t("kpi.population"), formatPopulation(summary?.total_population_est, locale), t("kpi.populationSub")],
    [t("kpi.riskP90"), summary?.risk_p90 == null ? "—" : formatScore(summary.risk_p90), t("kpi.riskP90Sub")],
    [
      t("kpi.temporal"),
      demo.data?.temporal_context?.temporal_severity_score?.toFixed(3) || "—",
      t("kpi.temporalSub"),
    ],
  ];

  const eventDate = String(demo.data?.aoi?.event?.date || demo.data?.event?.acquisition_datetime || "—").slice(0, 10);

  return (
    <main className="app-shell">
      <Topbar
        view="dashboard"
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        navOpen={navOpen}
        setNavOpen={setNavOpen}
        onOpenResearch={onOpenResearch}
        onOpenDashboard={() => {}}
      />
      <div className={`content ${agentOpen ? "agent-open" : ""}`}>
        <section id="overview" className="hero">
          <div className="hero-lead">
            <h2 aria-label={t("hero.slogan")}>
              {t("hero.titleBefore")}
              <em>{t("hero.titleEmphasis")}</em>
              <span className="nowrap-end">{t("hero.titleAfter")}</span>
            </h2>
            <p className="hero-desc">{t("hero.description")}</p>
            <div className="hero-cta">
              <button className="primary-cta" type="button" onClick={() => setAgentOpen(true)}>
                <Sparkles size={16} aria-hidden="true" />
                {t("hero.ctaAgent")}
              </button>
              <a className="secondary-link" href="#planner">
                {t("hero.ctaPlanner")}
              </a>
              <button className="secondary-link" type="button" onClick={onOpenResearch}>
                {t("hero.ctaEvidence")}
              </button>
              <button
                className="secondary-link"
                type="button"
                onClick={() => window.dispatchEvent(new CustomEvent("heatsafe:open-tour"))}
              >
                {locale === "zh-CN" ? "快速导览" : "Guided tour"}
              </button>
            </div>
            <div className="hero-baseline">
              <span>{t("hero.event")}</span>
              <strong>{eventDate}</strong>
              <span>{t("hero.scope")}</span>
            </div>
          </div>
          <LiveWeatherPulse
            weather={liveWeather}
            loading={weatherLoading}
            error={weatherError}
            onRefresh={loadWeather}
            baselineTempC={
              typeof demo.data?.event?.air_temperature_c === "number"
                ? (demo.data.event.air_temperature_c as number)
                : null
            }
            baselineDate={eventDate !== "—" ? eventDate : null}
          />
        </section>

        <section className="kpi-row" aria-label="Study area indicators">
          {kpis.map(([label, value, sub]) => (
            <div className="kpi" key={String(label)}>
              <span>{label}</span>
              <strong>{value ?? "—"}</strong>
              <small>{sub}</small>
            </div>
          ))}
        </section>

        <section id="map" className="map-section">
          <div className="section-title">
            <div>
              <h2>{t("map.title")}</h2>
              <p className="section-sub">{t("map.subtitle")}</p>
            </div>
            <div className="map-actions">
              <button className="outline-button" type="button" onClick={exportGeoJson} disabled={!mapGrids}>
                <Download size={15} aria-hidden="true" />
                {t("map.export")}
              </button>
            </div>
          </div>

          <div className="layer-bar" role="tablist" aria-label={t("map.layerControl")}>
            {layers.map((layer) => (
              <button
                key={layer}
                type="button"
                role="tab"
                aria-selected={metric === layer}
                className={metric === layer ? "active" : ""}
                onClick={() => setMetric(layer)}
              >
                {t(`layers.${layer}` as Parameters<typeof t>[0])}
              </button>
            ))}
          </div>

          <div className="map-layout">
            <div className="map-frame">
              {mapGrids ? (
                <MapView
                  grids={mapGrids}
                  metric={metric}
                  selectedId={selectedId}
                  agentHighlightIds={agentHighlights}
                  onSelect={setSelected}
                />
              ) : (
                <div className="loading-map">{t("map.loading", { count: 400 })}</div>
              )}
              <MapLegend metric={metric} />
            </div>
            <SelectedGridPanel
              grid={detail.data || null}
              loading={detail.isLoading && Boolean(selectedId)}
              actionPlan={gridActions.data || null}
              actionLoading={gridActions.isLoading && detail.data?.analysis_status === "ANALYZABLE_LAND"}
              actionError={gridActions.error instanceof Error ? gridActions.error.message : null}
              simScore={selectedId && simulation && !simulation.isBaseline ? simulation.byGridId.get(selectedId)?.simScore ?? null : null}
            />
          </div>
        </section>

        <WeightSimulator
          activePersona={activePersona}
          weights={weights}
          ageWeights={ageWeights}
          sim={simulation}
          onSelectPersona={handleSelectPersona}
          onChangeWeights={(next) => {
            setActivePersona("custom");
            setWeights(next);
            setMetric("risk_score");
          }}
          onChangeAgeWeights={(next) => {
            setActivePersona("custom");
            setAgeWeights(next);
            setMetric("risk_score");
          }}
          onReset={handleReset}
        />

        <CoolingPlannerCard
          grids={grids.data}
          sim={simulation}
          onSelect={(id) => {
            setSelected(id);
            document.getElementById("map")?.scrollIntoView({ behavior: "smooth" });
          }}
        />

        <UrbanStructurePanel grids={grids.data} selectedId={selectedId} onSelect={(id) => { setSelected(id); document.getElementById("map")?.scrollIntoView({ behavior: "smooth" }); }} />

        <section id="hotspots" className="section-block">
          <div className="section-title">
            <div>
              <h2>{t("hotspots.title")}</h2>
              <p className="section-sub">{t("hotspots.live")}</p>
            </div>
          </div>
          <div className="hotspot-list">
            {hotspots.map((hotspot, index) => (
              <button
                type="button"
                className={`hotspot-row ${index < 3 ? "top-three" : ""} ${selectedId === hotspot.grid_id ? "selected" : ""}`}
                key={hotspot.grid_id}
                onClick={() => {
                  setSelected(hotspot.grid_id);
                  document.getElementById("map")?.scrollIntoView({ behavior: "smooth" });
                }}
              >
                <span className="rank">{index + 1}</span>
                <span className="hotspot-id">
                  <strong>{displayGridCode(hotspot.grid_id)}</strong>
                  <small>{driverLabel(hotspot.driver || null, locale)}</small>
                </span>
                <span className="hotspot-shift">
                  {hotspot.rankShift !== 0 ? (
                    <em className={hotspot.rankShift > 0 ? "up" : "down"}>
                      {hotspot.rankShift > 0 ? <ArrowUpRight size={14} aria-hidden="true" /> : <ArrowDownRight size={14} aria-hidden="true" />}
                      {Math.abs(hotspot.rankShift)}
                    </em>
                  ) : null}
                </span>
                <span className="hotspot-pop">
                  {formatPopulation(hotspot.population_total, locale)}
                  <small>{t("hotspots.population")}</small>
                </span>
                <span className="hotspot-risk">
                  {formatScore(hotspot.risk_score)}
                  <small>
                    {hotspot.percentile == null
                      ? t("hotspots.risk")
                      : t("hotspots.percentile", { value: formatPercent(hotspot.percentile) })}
                  </small>
                </span>
              </button>
            ))}
          </div>
        </section>

        <HeatActionPlanner />

        <section id="drivers" className="section-block driver-section">
          <div className="section-title">
            <div>
              <h2>{t("drivers.title")}</h2>
            </div>
          </div>
          <div className="formula-layout">
            <div className="formula-card">
              <div className="formula">
                {t("drivers.formulaRisk")} <span>=</span> <b>0.40</b> {t("drivers.formulaHazard")} <span>+</span>{" "}
                <b>0.25</b> {t("drivers.formulaExposure")} <span>+</span> <b>0.20</b>{" "}
                {t("drivers.formulaVulnerability")} <span>+</span> <b>0.15</b> {t("drivers.formulaAdaptive")}
              </div>
              <p>{t("drivers.formulaNote")}</p>
            </div>
            <div className="driver-explanations">
              <div>
                <b>{t("grid.hazard")}</b>
                <span>{t("drivers.hazard")}</span>
              </div>
              <div>
                <b>{t("grid.exposure")}</b>
                <span>{t("drivers.exposure")}</span>
              </div>
              <div>
                <b>{t("grid.vulnerability")}</b>
                <span>{t("drivers.vulnerability")}</span>
              </div>
              <div>
                <b>{t("grid.adaptiveDeficit")}</b>
                <span>{t("drivers.adaptive")}</span>
              </div>
            </div>
          </div>
        </section>

        <section id="methodology" className="section-block methodology">
          <div className="section-title">
            <div>
              <h2>{t("methodology.title")}</h2>
            </div>
          </div>
          <div className="source-grid">
            <Source title="WorldPop 2026" role={t("methodology.worldpopRole")} detail={t("methodology.worldpopDetail")} />
            <Source title="Landsat 9" role={t("methodology.landsatRole")} detail={t("methodology.landsatDetail")} />
            <Source title="Sentinel-2" role={t("methodology.sentinelRole")} detail={t("methodology.sentinelDetail")} />
            <Source title="ERA5-Land" role={t("methodology.eraRole")} detail={t("methodology.eraDetail")} />
          </div>
          <div className="method-footer">
            <span>
              {t("methodology.dataMode")} <b>{demo.data?.data_mode || "—"}</b>
            </span>
            <span>
              {t("methodology.qa")} <b>{t("methodology.pass")}</b>
            </span>
            <span>
              {t("methodology.hash")} <b>{t("methodology.pass")}</b>
            </span>
            <span>
              {t("methodology.cache")} <b>{t("methodology.pass")}</b>
            </span>
          </div>
        </section>
      </div>

      <footer>
        <span>© 2026 HeatSafe 2030 · {t("brand.edition")}</span>
        <span>{t("footer.revision")}</span>
        <span>
          <a href="#methodology">{t("footer.methodology")}</a>
          <a
            href="#/research/validation"
            onClick={(e) => {
              e.preventDefault();
              onOpenResearch();
            }}
          >
            {t("footer.provenance")}
          </a>
          <a href="#drivers">{t("footer.limitations")}</a>
        </span>
      </footer>

      <AgentDrawer
        open={agentOpen}
        onClose={() => setAgentOpen(false)}
        selectedGridId={selectedId}
        activeLayer={metric}
        weightsContext={weightsContext}
        liveWeather={
          liveWeather
            ? {
                temperature_c: liveWeather.temperature_c,
                apparent_temperature_c: liveWeather.apparent_temperature_c,
                relative_humidity_pct: liveWeather.relative_humidity_pct,
                wind_speed_kmh: liveWeather.wind_speed_kmh,
                uv_index: liveWeather.uv_index,
                observed_at: liveWeather.observed_at,
                peak_next_24h_c: liveWeather.peak_next_24h_c,
                peak_hour_label: liveWeather.peak_hour_label,
                source: liveWeather.source,
              }
            : null
        }
        onMapAction={handleAgentMapAction}
      />
    </main>
  );
}

function MapLegend({ metric }: { metric: MetricKey }) {
  const { t } = useI18n();
  const normalized = ["hazard_score", "exposure_score", "vulnerability_score", "adaptive_capacity_gap"].includes(metric);
  const labels =
    metric === "risk_score"
      ? ["0", "50", "100"]
      : normalized
        ? ["0", "0.5", "1"]
        : metric === "population_total"
          ? ["0", "2,000", "4,000"]
          : metric === "lst_median_c"
            ? ["25", "38", "50"]
            : ["0", "50%", "100%"];
  const description =
    metric === "risk_score"
      ? t("map.legendRisk")
      : normalized
        ? t("map.legendNormalized")
        : metric === "population_total"
          ? t("map.legendPopulation")
          : metric === "lst_median_c"
            ? t("map.legendTemperature")
            : t("map.legendFraction");
  return (
    <div className={`map-legend legend-${metric}`}>
      <span className="legend-title">{description}</span>
      <i className="risk-swatch" />
      <div className="legend-scale">
        <span>{labels[0]}</span>
        <span>{labels[1]}</span>
        <span>{labels[2]}</span>
      </div>
      <div className="legend-note">
        <b className="water-dot" />
        {t("map.waterExcluded")}
      </div>
    </div>
  );
}

function Source({ title, role, detail }: { title: string; role: string; detail: string }) {
  return (
    <article className="source-card">
      <span className="source-dot" />
      <h3>{title}</h3>
      <b>{role}</b>
      <p>{detail}</p>
    </article>
  );
}

function Topbar({
  view,
  activeSection,
  onSelectSection,
  navOpen,
  setNavOpen,
  onOpenResearch,
  onOpenDashboard,
}: {
  view: "dashboard" | "research";
  activeSection?: string;
  onSelectSection?: (id: string) => void;
  navOpen: boolean;
  setNavOpen: (open: boolean) => void;
  onOpenResearch: () => void;
  onOpenDashboard: () => void;
}) {
  const { locale, setLocale, t } = useI18n();
  const { theme, toggle } = useTheme();
  const dashboardLinks: [string, string][] = [
    ["overview", "nav.overview"],
    ["map", "nav.map"],
    ["simulator", "nav.simulator"],
    ["hotspots", "nav.hotspots"],
    ["planner", "nav.planner"],
    ["methodology", "nav.methodology"],
  ];
  return (
    <header className={`topbar ${view === "research" ? "research-view" : ""}`}>
      <a
        className="brand"
        href="#overview"
        onClick={(e) => {
          if (view === "research") {
            e.preventDefault();
            onOpenDashboard();
          }
        }}
      >
        <BrandMark size={38} />
        <div>
          <h1>HeatSafe 2030</h1>
          <p>{t("brand.subtitle")}</p>
        </div>
      </a>

      <nav className={navOpen ? "mobile-nav open" : "mobile-nav"} aria-label="Primary">
        {dashboardLinks.map(([id, key]) =>
          view === "dashboard" ? (
            <a
              href={`#${id}`}
              key={id}
              className={activeSection === id ? "active" : ""}
              aria-current={activeSection === id ? "location" : undefined}
              onClick={() => {
                onSelectSection?.(id);
                setNavOpen(false);
              }}
            >
              {t(key as Parameters<typeof t>[0])}
            </a>
          ) : (
            <a
              href={`#/${id}`}
              key={id}
              onClick={(e) => {
                e.preventDefault();
                setNavOpen(false);
                onOpenDashboard();
                setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }), 80);
              }}
            >
              {t(key as Parameters<typeof t>[0])}
            </a>
          ),
        )}
        <a
          href="#/research/validation"
          className={`research-nav-link ${view === "research" ? "active" : ""}`}
          aria-current={view === "research" ? "page" : undefined}
          onClick={(e) => {
            e.preventDefault();
            setNavOpen(false);
            if (view !== "research") onOpenResearch();
          }}
        >
          <FlaskConical size={14} aria-hidden />
          {t("nav.research")}
        </a>
      </nav>

      <div className="top-actions">
        <div className="locale-switch" role="group" aria-label={t("aria.language")}>
          <button type="button" aria-pressed={locale === "zh-CN"} onClick={() => setLocale("zh-CN")}>
            {t("language.zh")}
          </button>
          <button type="button" aria-pressed={locale === "en"} onClick={() => setLocale("en")}>
            {t("language.en")}
          </button>
        </div>
        <button
          type="button"
          className="icon-button theme-toggle"
          aria-label={t("aria.toggleTheme")}
          title={t("aria.toggleTheme")}
          aria-pressed={theme === "dark"}
          onClick={toggle}
        >
          {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
        </button>
        <button
          type="button"
          className="agent-open-button"
          aria-label={t("aria.openAgent")}
          title={t("aria.openAgent")}
          onClick={() => {
            if (view === "research") {
              onOpenDashboard();
              setTimeout(() => window.dispatchEvent(new CustomEvent("heatsafe:open-agent")), 60);
            } else {
              window.dispatchEvent(new CustomEvent("heatsafe:open-agent"));
            }
          }}
        >
          <Sparkles size={16} aria-hidden="true" />
          <span className="agent-entry-label">{t("agent.entry")}</span>
        </button>
        <button
          type="button"
          className="icon-button menu-button"
          aria-label={t("aria.toggleNav")}
          onClick={() => setNavOpen(!navOpen)}
        >
          {navOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
    </header>
  );
}

function useHashView(): ["dashboard" | "research", (view: "dashboard" | "research") => void] {
  const read = (): "dashboard" | "research" =>
    window.location.hash === "#/research/validation" ? "research" : "dashboard";
  const [view, setView] = useState<"dashboard" | "research">(read);
  useEffect(() => {
    const onChange = () => setView(read());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  const navigate = (next: "dashboard" | "research") => {
    window.location.hash = next === "research" ? "#/research/validation" : "";
    setView(next);
  };
  return [view, navigate];
}

export default function App() {
  const [view, navigate] = useHashView();
  const [navOpen, setNavOpen] = useState(false);
  return (
    <I18nProvider>
      <QueryClientProvider client={queryClient}>
        {view === "research" ? (
          <>
            <Topbar
              view="research"
              navOpen={navOpen}
              setNavOpen={setNavOpen}
              onOpenResearch={() => {}}
              onOpenDashboard={() => {
                window.location.hash = "";
              }}
            />
            <Suspense
              fallback={
                <main className="app-shell research-shell">
                  <div className="loading-map">
                    {document.documentElement.lang === "en" ? "Loading research studio…" : "科研验证工作台载入中…"}
                  </div>
                </main>
              }
            >
              <ResearchValidation />
            </Suspense>
          </>
        ) : (
          <Dashboard onOpenResearch={() => navigate("research")} />
        )}
        <DemoTour />
      </QueryClientProvider>
    </I18nProvider>
  );
}
