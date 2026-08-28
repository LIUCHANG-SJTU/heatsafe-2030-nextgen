import { useEffect, useRef } from "react";
import maplibregl, { type Map } from "maplibre-gl";
import type { DemoGridCollection, MetricKey } from "../api/types";
import { fillColorExpression } from "../lib/mapStyles";
import "maplibre-gl/dist/maplibre-gl.css";
import "../styles/map-tooltip.css";

type Props = { grids: DemoGridCollection; metric: MetricKey; selectedId: string | null; agentHighlightIds?: string[]; onSelect: (id: string) => void };

export function MapView({ grids, metric, selectedId, agentHighlightIds = [], onSelect }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const mapRef = useRef<Map | null>(null);
  const onSelectRef = useRef(onSelect); onSelectRef.current = onSelect;
  const selectedRef = useRef(selectedId); selectedRef.current = selectedId;
  useEffect(() => {
    if (!ref.current || mapRef.current) return;
    const map = new maplibregl.Map({ container: ref.current, style: { version: 8, sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": "#dfe6eb" } }] }, attributionControl: false });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    map.on("load", () => {
      map.addSource("demo-grids", { type: "geojson", data: grids });
      map.addLayer({ id: "risk-grid-fill", type: "fill", source: "demo-grids", paint: { "fill-color": fillColorExpression("risk_score") as any, "fill-opacity": 0.88 } });
      map.addLayer({ id: "grid-outline", type: "line", source: "demo-grids", paint: { "line-color": "#ffffff", "line-width": 0.45, "line-opacity": 0.75 } });
      map.addLayer({ id: "selected-grid-outline", type: "line", source: "demo-grids", filter: ["==", ["get", "grid_id"], ""], paint: { "line-color": "#102039", "line-width": 3 } });
      map.addLayer({ id: "agent-highlight-outline", type: "line", source: "demo-grids", filter: ["==", ["get", "grid_id"], ""], paint: { "line-color": "#16a6b6", "line-width": 2.2, "line-dasharray": [2, 1] } });
      map.setFilter("selected-grid-outline", ["==", ["get", "grid_id"], selectedRef.current || ""]);
      map.on("click", "risk-grid-fill", (event) => { const feature = event.features?.[0]; const id = feature?.properties?.grid_id; if (id) onSelectRef.current(String(id)); });
      map.on("mouseenter", "risk-grid-fill", () => { map.getCanvas().style.cursor = "pointer"; });
      map.on("mousemove", "risk-grid-fill", (event) => {
        const feature = event.features?.[0];
        if (!feature) return;
        document.querySelectorAll(".maplibregl-popup").forEach((popup) => popup.remove());
        const properties = feature.properties || {};
        const risk = properties.risk_score == null ? "N/A" : Number(properties.risk_score).toFixed(1);
        new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 }).setLngLat(event.lngLat).setHTML(`<div class="map-tooltip"><b>${String(properties.grid_id || "")}</b><span>Risk ${risk} · Pop ${properties.population_total == null ? "—" : Math.round(Number(properties.population_total)).toLocaleString()}</span><span>${String(properties.analysis_status || "").replaceAll("_", " ")}</span></div>`).addTo(map);
      });
      map.on("mouseleave", "risk-grid-fill", () => { map.getCanvas().style.cursor = ""; document.querySelectorAll(".maplibregl-popup").forEach((popup) => popup.remove()); });
      const bounds = new maplibregl.LngLatBounds();
      grids.features.forEach((feature) => feature.geometry.coordinates[0].forEach(([lng, lat]) => bounds.extend([lng, lat])));
      map.fitBounds(bounds, { padding: 30, duration: 0 });
    });
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, [grids]);
  useEffect(() => {
    const map = mapRef.current; if (!map || !map.isStyleLoaded()) return;
    if (map.getLayer("risk-grid-fill")) map.setPaintProperty("risk-grid-fill", "fill-color", fillColorExpression(metric) as any);
  }, [metric]);
  useEffect(() => {
    const map = mapRef.current; if (!map || !map.isStyleLoaded() || !map.getLayer("selected-grid-outline")) return;
    map.setFilter("selected-grid-outline", ["==", ["get", "grid_id"], selectedId || ""]);
  }, [selectedId]);
  useEffect(() => {
    const map = mapRef.current; if (!map || !map.isStyleLoaded() || !map.getLayer("agent-highlight-outline")) return;
    map.setFilter("agent-highlight-outline", agentHighlightIds.length ? ["in", ["get", "grid_id"], ["literal", agentHighlightIds]] : ["==", ["get", "grid_id"], ""]);
  }, [agentHighlightIds]);
  return <div ref={ref} className="map-canvas" aria-label="HeatSafe 250 metre risk grid map" />;
}
