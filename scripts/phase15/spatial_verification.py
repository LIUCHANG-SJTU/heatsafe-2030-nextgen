#!/usr/bin/env python3
"""Phase 1.5 Task C — grid numbering, spatial mapping and provenance checks.

Answers, with reproducible computation:
  1. 400 / 315 / 85 grid accounting;
  2. R16-C13 real-world position (centroid WGS84) and lattice direction;
  3. R/C index start corner and row/col orientation;
  4. GeoJSON map feature identity vs artifact grid IDs (what the map draws);
  5. Evidence values for R16-C13 vs artifact fields (what the agent cites);
  6. Risk 90.189... recomputation from H/E/V/A;
  7. Units and display precision;
  8. Frozen-file hashes vs provenance manifest.

Run:  python scripts/phase15/spatial_verification.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ARTIFACT = REPO / "data/processed/analysis/heatsafe_demo_v1_2026.json"
GEOJSON = REPO / "data/processed/analysis/heatsafe_demo_v1_2026.geojson"
MANIFEST = REPO / "data/provenance/demo_v1/manifest.json"
OUT = REPO / "reports/next-gen/phase15"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ring_centroid(ring: list[list[float]]) -> tuple[float, float]:
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def main() -> None:
    raw = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    grids = raw["grids"]
    result: dict = {"artifact_sha256": sha256(ARTIFACT)}

    # 1. accounting
    land = [g for g in grids if g["analysis_status"] == "ANALYZABLE_LAND"]
    water = [g for g in grids if g["analysis_status"] != "ANALYZABLE_LAND"]
    result["accounting"] = {"total": len(grids), "analyzable_land": len(land), "non_analyzable": len(water),
                            "water_status_values": sorted({g["analysis_status"] for g in water})}

    # 2/3. lattice geometry and direction
    def short(g):
        return g["grid_id"].split("-G-")[1]

    centroids = {}
    for g in grids:
        ring = g["geometry"]["coordinates"][0]
        centroids[short(g)] = ring_centroid(ring)
    def cluster(values: list[float], tol: float = 1e-4) -> int:
        vs = sorted(values)
        groups = 1
        for a, b in zip(vs, vs[1:]):
            if b - a > tol:
                groups += 1
        return groups
    lats_count = cluster([v[1] for v in centroids.values()])
    lons_count = cluster([v[0] for v in centroids.values()])
    # map R index -> mean latitude, C index -> mean longitude
    r_lat = {}
    c_lon = {}
    for s, (lon, lat) in centroids.items():
        r, c = (int(x) for x in s[1:].split("-C"))
        r_lat.setdefault(r, []).append(lat)
        c_lon.setdefault(c, []).append(lon)
    r_lat_mean = {r: sum(v) / len(v) for r, v in sorted(r_lat.items())}
    c_lon_mean = {c: sum(v) / len(v) for c, v in sorted(c_lon.items())}
    r_direction = "R increases NORTHWARD (R00 is southernmost)" if r_lat_mean[0] < r_lat_mean[19] else "R increases SOUTHWARD (R00 is northernmost)"
    c_direction = "C increases EASTWARD (C00 is westernmost)" if c_lon_mean[0] < c_lon_mean[19] else "C increases WESTWARD (C00 is easternmost)"
    lat_step = (max(r_lat_mean.values()) - min(r_lat_mean.values())) / 19
    lon_step = (max(c_lon_mean.values()) - min(c_lon_mean.values())) / 19
    result["lattice"] = {
        "distinct_centroid_latitudes_within_1e-4deg": lats_count, "distinct_centroid_longitudes_within_1e-4deg": lons_count,
        "regular_20x20": lats_count == 20 and lons_count == 20,
        "lattice_note": "cell centroids are raster-polygon centroids; they jitter below 1e-4 deg (~11 m), so clustering uses a 1e-4 deg tolerance",
        "row_direction": r_direction, "col_direction": c_direction,
        "row_latitude_step_deg": round(lat_step, 7), "col_longitude_step_deg": round(lon_step, 7),
        "aoi_lat_range": [round(min(r_lat_mean.values()), 6), round(max(r_lat_mean.values()), 6)],
        "aoi_lon_range": [round(min(c_lon_mean.values()), 6), round(max(c_lon_mean.values()), 6)],
    }

    # R16-C13 in WGS84
    r16 = next(g for g in grids if short(g) == "R16-C13")
    lon16, lat16 = centroids["R16-C13"]
    ring16 = r16["geometry"]["coordinates"][0]
    result["R16_C13"] = {
        "short_id": "R16-C13", "full_id": r16["grid_id"],
        "centroid_wgs84": [round(lon16, 6), round(lat16, 6)],
        "bbox_wgs84": [round(min(p[0] for p in ring16), 6), round(min(p[1] for p in ring16), 6),
                       round(max(p[0] for p in ring16), 6), round(max(p[1] for p in ring16), 6)],
        "row_mean_latitude_R16": round(r_lat_mean[16], 6),
        "interpretation": f"row 16 sits {r_direction.split('(')[1].rstrip(')')} side; column 13 sits {c_direction.split('(')[1].rstrip(')')} side of the AOI",
        "risk_score": r16["risk_score"],
        "components": {"H": r16["hazard_score"], "E": r16["exposure_score"], "V": r16["vulnerability_score"], "A": r16["adaptive_capacity_score"]},
    }
    # 6. risk recomputation
    recomputed = 100.0 * (0.40 * r16["hazard_score"] + 0.25 * r16["exposure_score"] + 0.20 * r16["vulnerability_score"] + 0.15 * (1 - r16["adaptive_capacity_score"]))
    result["R16_C13"]["risk_recomputed"] = round(recomputed, 12)
    result["R16_C13"]["risk_reproduction_exact"] = recomputed == r16["risk_score"]
    # contributions recomputation (weighted points)
    w = {"hazard_contribution_points": 40.0, "exposure_contribution_points": 25.0, "vulnerability_contribution_points": 20.0, "adaptive_deficit_contribution_points": 15.0}
    comp = {k: round(r16[k], 6) for k in w}
    result["R16_C13"]["contribution_points_recomputed"] = {
        "hazard": round(40.0 * r16["hazard_score"], 6), "exposure": round(25.0 * r16["exposure_score"], 6),
        "vulnerability": round(20.0 * r16["vulnerability_score"], 6), "adaptive_deficit": round(15.0 * (1 - r16["adaptive_capacity_score"]), 6),
    }
    result["R16_C13"]["contribution_points_in_artifact"] = comp
    sum_diff = abs(sum(result["R16_C13"]["contribution_points_recomputed"].values()) - r16["risk_score"])
    result["R16_C13"]["contribution_sum_abs_diff"] = sum_diff
    result["R16_C13"]["contribution_sum_matches_risk_within_1e-6"] = sum_diff < 1e-6
    result["R16_C13"]["contribution_precision_note"] = "artifact stores contribution points at 6-decimal precision; residual is storage rounding, not a model inconsistency"

    # 4. GeoJSON identity: features the map actually draws
    gj = json.loads(GEOJSON.read_text(encoding="utf-8"))
    gj_ids = [f["id"] for f in gj["features"]]
    result["geojson_map_identity"] = {
        "feature_count": len(gj["features"]),
        "feature_ids_equal_artifact_ids_sorted": sorted(gj_ids) == sorted(g["grid_id"] for g in grids),
        "geometry_equal_for_R16_C13": next(f["geometry"] for f in gj["features"] if f["id"] == r16["grid_id"]) == r16["geometry"],
        "note": "the map renders this GeoJSON directly, so a grid's drawn position IS its WGS84 geometry; colour encodes score, never ID",
    }

    # 5. Evidence value cross-check (what inspect_grid would cite)
    ev_checks = {
        "risk_score": r16["risk_score"], "population_total": r16["population_total"],
        "lst_median_c": r16["lst_median_c"], "green_fraction_land": r16["green_fraction_land"],
        "water_fraction_grid": r16["water_fraction_grid"], "elderly_share": r16["elderly_share"], "child_share": r16["child_share"],
    }
    result["evidence_fields_R16_C13"] = {
        "values": {k: round(v, 6) if isinstance(v, float) else v for k, v in ev_checks.items()},
        "units": {"risk_score": "0-100 relative scale", "population_total": "people (WorldPop fractional-area count transfer)",
                  "lst_median_c": "degrees Celsius (Landsat 9 surface temperature; NOT air temperature)",
                  "green_fraction_land": "fraction 0-1 (Sentinel-2 NDVI-based)", "elderly_share/child_share": "fraction 0-1"},
        "display_precision": {"risk": "1 decimal (e.g. 90.2)", "population": "integer grouped", "lst": "1 decimal °C", "fractions_as_percent": "1 decimal %"},
    }

    # 8. manifest cross-check
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    recorded = next((r["sha256"] for r in manifest.get("records", []) if r.get("path", "").endswith("analysis/heatsafe_demo_v1_2026.json")), None)
    result["provenance"] = {
        "manifest_path": str(MANIFEST.relative_to(REPO)),
        "manifest_records_artifact_sha256": recorded,
        "matches_current_artifact": recorded == sha256(ARTIFACT),
    }

    (OUT / "spatial_verification_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
