import { useEffect, useRef } from "react";
import maplibregl, { type GeoJSONSource, type Map } from "maplibre-gl";
import type { DemoGridCollection, MetricKey } from "../api/types";
import { fillColorExpression, mapBasemapColor, mapGridOutlineColor, mapSelectedColor } from "../lib/mapStyles";
import { useTheme, type Theme } from "../hooks/useTheme";
import { useI18n } from "../i18n/useI18n";
import { displayGridCode, formatPopulation } from "../lib/format";
import "maplibre-gl/dist/maplibre-gl.css";
import "../styles/map-tooltip.css";

type Props = {
  grids: DemoGridCollection;
  metric: MetricKey;
  selectedId: string | null;
  agentHighlightIds?: string[];
  onSelect: (id: string) => void;
};

export function MapView({ grids, metric, selectedId, agentHighlightIds = [], onSelect }: Props) {
  const { locale, t } = useI18n();
  const { theme } = useTheme();
  const themeRef = useRef<Theme>(theme);
  themeRef.current = theme;
  const metricRef = useRef<MetricKey>(metric);
  metricRef.current = metric;
  const gridsRef = useRef<DemoGridCollection>(grids);
  gridsRef.current = grids;
  const ref = useRef<HTMLDivElement>(null);
  const mapRef = useRef<Map | null>(null);
  const fittedRef = useRef(false);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;
  const localeRef = useRef(locale);
  localeRef.current = locale;

  // Mount MapLibre once; subsequent grid/weight updates call setData() smoothly.
  useEffect(() => {
    if (!ref.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: ref.current,
      style: {
        version: 8,
        sources: {},
        layers: [
          {
            id: "background",
            type: "background",
            paint: { "background-color": mapBasemapColor(themeRef.current) },
          },
        ],
      },
      attributionControl: false,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    map.on("load", () => {
      map.addSource("demo-grids", { type: "geojson", data: gridsRef.current });
      map.addLayer({
        id: "risk-grid-fill",
        type: "fill",
        source: "demo-grids",
        paint: {
          "fill-color": fillColorExpression(metricRef.current, themeRef.current) as any,
          "fill-opacity": 0.92,
        },
      });
      map.addLayer({
        id: "grid-outline",
        type: "line",
        source: "demo-grids",
        paint: {
          "line-color": mapGridOutlineColor(themeRef.current),
          "line-width": 0.7,
          "line-opacity": 0.88,
        },
      });
      map.addLayer({
        id: "selected-grid-outline",
        type: "line",
        source: "demo-grids",
        filter: ["==", ["get", "grid_id"], selectedRef.current || ""],
        paint: { "line-color": mapSelectedColor(themeRef.current), "line-width": 3 },
      });
      map.addLayer({
        id: "agent-highlight-outline",
        type: "line",
        source: "demo-grids",
        filter: ["==", ["get", "grid_id"], ""],
        paint: { "line-color": "#199aa0", "line-width": 2.4, "line-dasharray": [2, 1.5] },
      });
      map.on("click", "risk-grid-fill", (event) => {
        const feature = event.features?.[0];
        const id = feature?.properties?.grid_id;
        if (id) onSelectRef.current(String(id));
      });
      map.on("mouseenter", "risk-grid-fill", () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mousemove", "risk-grid-fill", (event) => {
        const feature = event.features?.[0];
        if (!feature) return;
        document.querySelectorAll(".maplibregl-popup").forEach((popup) => popup.remove());
        const properties = feature.properties || {};
        const risk = properties.risk_score == null ? "N/A" : Number(properties.risk_score).toFixed(1);
        const content = document.createElement("div");
        content.className = "map-tooltip";
        const title = document.createElement("b");
        title.textContent = displayGridCode(String(properties.grid_id || ""));
        const metrics = document.createElement("span");
        const currentLocale = localeRef.current;
        metrics.textContent = `${currentLocale === "zh-CN" ? "风险" : "Risk"} ${risk} · ${
          currentLocale === "zh-CN" ? "人口" : "Pop"
        } ${properties.population_total == null ? "—" : formatPopulation(Number(properties.population_total), currentLocale)}`;
        const status = document.createElement("span");
        status.textContent =
          properties.analysis_status === "NON_URBAN_WATER"
            ? currentLocale === "zh-CN"
              ? "水域 · 已排除"
              : "Water · Excluded"
            : currentLocale === "zh-CN"
              ? "可分析街区 · 点击查看"
              : "Analyzable cell · Click to inspect";
        content.append(title, metrics, status);
        new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 })
          .setLngLat(event.lngLat)
          .setDOMContent(content)
          .addTo(map);
      });
      map.on("mouseleave", "risk-grid-fill", () => {
        map.getCanvas().style.cursor = "";
        document.querySelectorAll(".maplibregl-popup").forEach((popup) => popup.remove());
      });
      if (!fittedRef.current && gridsRef.current.features.length) {
        const bounds = new maplibregl.LngLatBounds();
        gridsRef.current.features.forEach((feature) =>
          feature.geometry.coordinates[0].forEach(([lng, lat]) => bounds.extend([lng, lat])),
        );
        map.fitBounds(bounds, { padding: 34, duration: 0 });
        fittedRef.current = true;
      }
    });
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
      fittedRef.current = false;
    };
  }, []);

  // Update GeoJSON data in place for smooth weight-simulation transitions.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    const src = map.getSource("demo-grids") as GeoJSONSource | undefined;
    if (src) {
      src.setData(grids);
      if (!fittedRef.current && grids.features.length) {
        const bounds = new maplibregl.LngLatBounds();
        grids.features.forEach((feature) =>
          feature.geometry.coordinates[0].forEach(([lng, lat]) => bounds.extend([lng, lat])),
        );
        map.fitBounds(bounds, { padding: 34, duration: 0 });
        fittedRef.current = true;
      }
    }
  }, [grids]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    map.setPaintProperty("background", "background-color", mapBasemapColor(theme));
    if (map.getLayer("risk-grid-fill")) {
      map.setPaintProperty("risk-grid-fill", "fill-color", fillColorExpression(metric, theme) as any);
    }
    if (map.getLayer("grid-outline")) {
      map.setPaintProperty("grid-outline", "line-color", mapGridOutlineColor(theme));
    }
    if (map.getLayer("selected-grid-outline")) {
      map.setPaintProperty("selected-grid-outline", "line-color", mapSelectedColor(theme));
    }
  }, [theme, metric]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded() || !map.getLayer("selected-grid-outline")) return;
    map.setFilter("selected-grid-outline", ["==", ["get", "grid_id"], selectedId || ""]);
  }, [selectedId]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded() || !map.getLayer("agent-highlight-outline")) return;
    map.setFilter(
      "agent-highlight-outline",
      agentHighlightIds.length
        ? ["in", ["get", "grid_id"], ["literal", agentHighlightIds]]
        : ["==", ["get", "grid_id"], ""],
    );
  }, [agentHighlightIds]);

  useEffect(() => {
    if (!ref.current) return;
    const labels = locale === "zh-CN" ? ["放大地图", "缩小地图"] : ["Zoom in", "Zoom out"];
    ref.current
      .querySelectorAll<HTMLButtonElement>(".maplibregl-ctrl-zoom-in, .maplibregl-ctrl-zoom-out")
      .forEach((button, index) => {
        button.setAttribute("aria-label", labels[index]);
        button.title = labels[index];
      });
  }, [locale]);

  return <div ref={ref} className="map-canvas" aria-label={t("map.aria")} />;
}
