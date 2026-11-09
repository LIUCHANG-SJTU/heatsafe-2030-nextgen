// Phase 2.6 — spatial provenance mini-map: GHCNh station, ERA5-Land grid
// point, and the frozen AOI rectangle. Coordinates come exclusively from
// the research_dashboard_v1 contract (no hand-typed geography).
import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import type { SpatialInfo } from "./types";

interface Props { spatial: SpatialInfo }

export function StationMap({ spatial }: Props) {
  const container = useRef<HTMLDivElement | null>(null);
  const station = spatial.station;
  const cell = spatial.era5_grid;
  const center: [number, number] = [(station.lon + cell.lon) / 2, (station.lat + cell.lat) / 2];

  useEffect(() => {
    if (!container.current) return;
    const aoi = spatial.aoi;
    // AOI goes into the static style: it must render even when remote tiles
    // are unreachable (an unreachable basemap never fires the 'load' event).
    const style: maplibregl.StyleSpecification = {
      version: 8,
      sources: {
        base: {
          type: "raster",
          tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
          tileSize: 256,
          attribution: "© OpenStreetMap contributors",
        },
        aoi: {
          type: "geojson",
          data: {
            type: "Feature",
            properties: {},
            geometry: {
              type: "Polygon",
              coordinates: [[
                [aoi.west, aoi.south], [aoi.east, aoi.south],
                [aoi.east, aoi.north], [aoi.west, aoi.north],
                [aoi.west, aoi.south],
              ]],
            },
          },
        },
      },
      layers: [
        { id: "base", type: "raster", source: "base" },
        { id: "aoi-fill", type: "fill", source: "aoi", paint: { "fill-color": "#2c5f8a", "fill-opacity": 0.12 } },
        { id: "aoi-line", type: "line", source: "aoi", paint: { "line-color": "#3f89c9", "line-width": 1.4 } },
      ],
    };
    const map = new maplibregl.Map({
      container: container.current,
      style,
      center,
      zoom: 10.5,
      attributionControl: false,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");

    const addMarkers = () => {
      map.addSource("link", {
        type: "geojson",
        data: {
          type: "Feature",
          properties: {},
          geometry: { type: "LineString", coordinates: [[station.lon, station.lat], [cell.lon, cell.lat]] },
        },
      });
      map.addLayer({ id: "link-line", type: "line", source: "link", paint: { "line-color": "#ff8a4c", "line-dasharray": [2, 2], "line-width": 1.6 } });

      const marker = (lng: number, lat: number, color: string, label: string, title: string) => {
        const el = document.createElement("div");
        el.className = "research-marker";
        el.title = title;
        el.innerHTML = `<span style="background:${color}"></span><b>${label}</b>`;
        return new maplibregl.Marker({ element: el }).setLngLat([lng, lat]).addTo(map);
      };
      marker(station.lon, station.lat, "#2fbf9b", "GHCNh", `${station.id} ${station.name} (${station.lat}N ${station.lon}E)`);
      marker(cell.lon, cell.lat, "#ff8a4c", "ERA5", `${cell.product} grid ${cell.lat}N/${cell.lon}E`);
    };
    // style.load fires once the style graph is ready — independent of
    // basemap tile downloads, which may be blocked in offline environments.
    map.on("style.load", addMarkers);

    return () => map.remove();
  }, [spatial]);

  return (
    <div className="research-map-wrap">
      <div ref={container} className="research-map" role="img" aria-label="station and ERA5 grid point map" />
      <ul className="research-map-legend">
        <li><i style={{ background: "#2fbf9b" }} />GHCNh {station.name} ({station.lat}N, {station.lon}E)</li>
        <li><i style={{ background: "#ff8a4c" }} />ERA5-Land cell ({cell.lat}N, {cell.lon}E) · {spatial.distance_km} km from station</li>
        <li><i style={{ background: "#3f89c9" }} />HeatSafe AOI ({spatial.aoi.grid_polys_read} grids read from frozen artifact)</li>
      </ul>
    </div>
  );
}
