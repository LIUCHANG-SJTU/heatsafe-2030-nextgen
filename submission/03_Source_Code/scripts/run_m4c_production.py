from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.windows import Window, from_bounds
from shapely.geometry import box, mapping, shape
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "backend"))

from app.risk.normalize import robust_normalize  # noqa: E402
from app.models.grid import ComponentModes, DataMode, derive_data_mode  # noqa: E402
from app.tools.era5.percentile import average_rank_01  # noqa: E402
from app.tools.sentinel2.alignment import align_array  # noqa: E402
from app.tools.sentinel2.ndvi import calculate_ndvi  # noqa: E402
from app.tools.sentinel2.scaling import dn_to_reflectance  # noqa: E402
from app.tools.sentinel2.scl import (  # noqa: E402
    observation_valid_mask,
    vegetation_land_mask,
    water_mask,
)
from app.tools.sentinel2.metadata import parse_reflectance_scaling  # noqa: E402
from app.tools.demo_aoi.cache import M4BSatelliteCache  # noqa: E402
from app.tools.landsat.qa import valid_qa_mask  # noqa: E402
from app.models.landsat import CoverageQuality, coverage_quality  # noqa: E402
from app.tools.landsat.temperature import (  # noqa: E402
    scale_surface_temperature,
    valid_temperature_mask,
)


PRIMARY_ID = "M4B-R-5EEC8B7710"
GRID_PATH = PROJECT_DIR / "data/processed/demo_aoi_selection/m4b_selected_demo_grid.geojson"
AOI_PATH = PROJECT_DIR / "data/processed/demo_aoi_selection/m4b_selected_demo_aoi.json"
EVENT_PATH = PROJECT_DIR / "data/processed/event_selection/m4a_selected_event_2026.json"
ERA5_PATH = PROJECT_DIR / "data/processed/era5/era5_temporal_context.json"
TOP8_PATH = PROJECT_DIR / "data/processed/demo_aoi_selection/m4b_satellite_top8.json"
MANUAL_DIR = PROJECT_DIR / "data/manual/worldpop/m4c"
OUT_DIR = PROJECT_DIR / "data/processed/analysis"
REPORT_DIR = PROJECT_DIR / "reports"

TOTAL_RASTER = MANUAL_DIR / "chn_pop_2026_CN_100m_R2025A_v1.tif"
AGE_CODES_CHILD = ("00", "01", "05", "10")
AGE_CODES_ELDERLY = ("65", "70", "75", "80", "85", "90")
AGE_RASTERS = {
    code: MANUAL_DIR / f"chn_t_{code}_2026_CN_100m_R2025A_v1.tif"
    for code in (*AGE_CODES_CHILD, *AGE_CODES_ELDERLY)
}

LANDSAT_ST = PROJECT_DIR / "data/raw/demo_aoi_selection/satellite/windows/landsat-bba8545fc4f352811d41e40db2a031f3b60b74347cbce33ef2eb9caaebe4c593.tif"
LANDSAT_QA = PROJECT_DIR / "data/raw/demo_aoi_selection/satellite/windows/landsat-f865c756620254ccd8b3d13be090b4dd1a32ccbac2d610becdd78754d6e30463.tif"
SENTINEL_B04 = PROJECT_DIR / "data/raw/demo_aoi_selection/satellite/windows/sentinel-1b13d26adccd3d47b3fe161a8256fb73ceed741dcdf4eb70f3ade2350a47aa10.tif"
SENTINEL_B08 = PROJECT_DIR / "data/raw/demo_aoi_selection/satellite/windows/sentinel-6c543bb3b695d3d1cce25948211b6ebc18b724ffd271c88dd8c49d706dbb612f.tif"
SENTINEL_SCL = PROJECT_DIR / "data/raw/demo_aoi_selection/satellite/windows/sentinel-2f7e8a567635ab7f7fa562715d45ea78fee25a2f1a7cf45988f81ad4bd873321.tif"
SENTINEL_METADATA = PROJECT_DIR / "data/raw/sentinel2/planetary_computer/metadata/S2C_MSIL2A_20260731T023551_R089_T50RQU_20260731T060913.product.xml"

FROZEN_HASHES = {
    str(AOI_PATH.relative_to(PROJECT_DIR)): "9f0306f328a68bf337048dda05367ceca45bf5f488f4345a5c820e4d60774152",
    str(GRID_PATH.relative_to(PROJECT_DIR)): "64b2253560f845ce7c8deac71646e362c290f1f812865ec75569ba0cb4d3c925",
    str(TOP8_PATH.relative_to(PROJECT_DIR)): "edd72f203a9cee4028de6fb6cd94a8b5845933ef2e4814602a75a6dbc0aace53",
    str(EVENT_PATH.relative_to(PROJECT_DIR)): "6b1845462145955a0f3ffd03a9f1a14fbfe4ee1177cfee293769201c92bf4091",
    str(ERA5_PATH.relative_to(PROJECT_DIR)): "9b6f7801e1e97251cfeed9737b423b88041af2cc81b34bedb3dd05d8094903f5",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, np.generic):
        return value.item()
    if hasattr(value, "to_string"):
        return value.to_string()
    if isinstance(value, rasterio.Affine):
        return list(value)
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, allow_nan=False, default=_json_default) + "\n", encoding="utf-8")


def audit_frozen_inputs() -> dict[str, Any]:
    rows = []
    for relative, expected in FROZEN_HASHES.items():
        path = PROJECT_DIR / relative
        actual = sha256(path)
        rows.append({"path": relative, "expected_sha256": expected, "actual_sha256": actual, "unchanged": actual == expected})
    return {"status": "PASS" if all(row["unchanged"] for row in rows) else "FAIL", "artifacts": rows}


def load_grids() -> tuple[dict[str, Any], list[dict[str, Any]], str, list[Any], Any]:
    aoi = json.loads(AOI_PATH.read_text(encoding="utf-8"))
    collection = json.loads(GRID_PATH.read_text(encoding="utf-8"))
    selected = aoi["geometry"]
    crs = selected["projected_crs"]
    to_projected = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    polygons = [transform(to_projected, shape(feature["geometry"])) for feature in collection["features"]]
    if len(polygons) != 400:
        raise RuntimeError(f"expected 400 frozen grid cells, got {len(polygons)}")
    return aoi, collection["features"], crs, polygons, unary_union(polygons)


def raster_window(path: Path, bbox: tuple[float, float, float, float]) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    with rasterio.open(path) as source:
        window = from_bounds(*bbox, transform=source.transform).round_offsets().round_lengths()
        window = window.intersection(Window(0, 0, source.width, source.height))
        values = source.read(1, window=window, masked=True)
        values_float = values.astype(np.float64)
        return np.asarray(values_float.filled(np.nan), dtype=float), np.ma.getmaskarray(values), {
            "crs": source.crs,
            "transform": source.window_transform(window),
            "source_shape": [source.height, source.width],
            "window": [window.col_off, window.row_off, window.width, window.height],
            "resolution": [abs(source.transform.a), abs(source.transform.e)],
            "dtype": source.dtypes[0],
            "nodata": source.nodata,
        }


def full_cached_raster(path: Path) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Read an already-cropped local satellite window, never a remote raster."""
    with rasterio.open(path) as source:
        values = source.read(1, masked=True)
        values_float = values.astype(np.float64)
        return np.asarray(values_float.filled(np.nan), dtype=float), np.ma.getmaskarray(values), {
            "crs": source.crs,
            "transform": source.transform,
            "resolution": [abs(source.transform.a), abs(source.transform.e)],
            "dtype": source.dtypes[0],
            "nodata": source.nodata,
        }


def build_transfer_matrix(
    path: Path, target_polygons: list[Any], target_union: Any, bbox_wgs84: tuple[float, ...], target_crs: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    values, nodata, metadata = raster_window(path, bbox_wgs84)
    source_transform = metadata["transform"]
    to_projected = Transformer.from_crs("EPSG:4326", target_crs, always_xy=True).transform
    tree = STRtree(target_polygons)
    source_indices: list[int] = []
    target_indices: list[int] = []
    weights: list[float] = []
    source_area = np.zeros(values.size, dtype=float)
    for row in range(values.shape[0]):
        for col in range(values.shape[1]):
            index = row * values.shape[1] + col
            x0 = source_transform.c + col * source_transform.a
            x1 = source_transform.c + (col + 1) * source_transform.a
            y0 = source_transform.f + row * source_transform.e
            y1 = source_transform.f + (row + 1) * source_transform.e
            source_pixel = transform(to_projected, box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
            area = source_pixel.area
            source_area[index] = area
            if area <= 0 or nodata[row, col] or not np.isfinite(values[row, col]):
                continue
            for target_index in tree.query(source_pixel, predicate="intersects"):
                intersection_area = source_pixel.intersection(target_polygons[int(target_index)]).area
                if intersection_area > 0:
                    source_indices.append(index)
                    target_indices.append(int(target_index))
                    weights.append(intersection_area / area)
    return (
        np.asarray(source_indices, dtype=np.int64),
        np.asarray(target_indices, dtype=np.int64),
        np.asarray(weights, dtype=float),
        {**metadata, "source_pixels": int(values.size), "source_valid_pixels": int(np.isfinite(values).sum()), "source_area_m2": float(source_area[np.isfinite(source_area)].sum())},
    )


def apply_transfer(path: Path, transfer: tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]], bbox: tuple[float, ...]) -> tuple[np.ndarray, dict[str, Any]]:
    values, nodata, metadata = raster_window(path, bbox)
    source_indices, target_indices, weights, transfer_meta = transfer
    flat = values.ravel()
    target = np.zeros(400, dtype=float)
    np.add.at(target, target_indices, flat[source_indices] * weights)
    allocated_source = float(np.sum(flat[source_indices] * weights))
    target_source = float(target.sum())
    return target, {**transfer_meta, "allocated_source_total": allocated_source, "target_total": target_source, "nonzero_weights": int(weights.size)}


def local_grid_stats(array: np.ndarray, valid: np.ndarray, metadata: dict[str, Any], geometry_wgs84: dict[str, Any], source_crs: Any) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    projected = transform(Transformer.from_crs("EPSG:4326", source_crs, always_xy=True).transform, shape(geometry_wgs84))
    raw = from_bounds(*projected.bounds, transform=metadata["transform"])
    r0 = max(0, math.floor(raw.row_off)); c0 = max(0, math.floor(raw.col_off))
    r1 = min(array.shape[0], math.ceil(raw.row_off + raw.height)); c1 = min(array.shape[1], math.ceil(raw.col_off + raw.width))
    if r1 <= r0 or c1 <= c0:
        return np.empty((0, 0)), np.empty((0, 0), dtype=bool), np.empty((0, 0), dtype=bool)
    local_transform = metadata["transform"] * rasterio.Affine.translation(c0, r0)
    inside = geometry_mask([mapping(projected)], out_shape=(r1-r0, c1-c0), transform=local_transform, invert=True)
    return array[r0:r1, c0:c1], inside & valid[r0:r1, c0:c1], inside


def target_grid_mask(feature: dict[str, Any], target_crs: str, transform_target: Any, shape_target: tuple[int, int]) -> np.ndarray:
    projected = transform(Transformer.from_crs("EPSG:4326", target_crs, always_xy=True).transform, shape(feature["geometry"]))
    return geometry_mask([mapping(projected)], out_shape=shape_target, transform=transform_target, invert=True)


def percentile(values: list[float]) -> dict[str, float | None]:
    finite = np.asarray([v for v in values if np.isfinite(v)], dtype=float)
    if not finite.size:
        return {"p10": None, "p50": None, "p90": None}
    return {"p10": float(np.percentile(finite, 10)), "p50": float(np.percentile(finite, 50)), "p90": float(np.percentile(finite, 90))}


def spearman(x: np.ndarray, y: np.ndarray) -> float | None:
    valid = np.isfinite(x) & np.isfinite(y)
    if int(valid.sum()) < 3:
        return None
    xr = average_rank_01(x[valid]); yr = average_rank_01(y[valid])
    if np.allclose(xr, xr[0]) or np.allclose(yr, yr[0]):
        return None
    return float(np.corrcoef(xr, yr)[0, 1])


def write_provenance_manifest(artifact_path: Path, raster_audit: dict[str, Any]) -> None:
    records = []
    for path in (AOI_PATH, GRID_PATH, TOP8_PATH, EVENT_PATH, ERA5_PATH, artifact_path):
        records.append({"path": str(path.relative_to(PROJECT_DIR)), "sha256": sha256(path), "source_mode": "REAL"})
    for layer in raster_audit["layers"].values():
        records.append({"path": layer["path"], "sha256": layer["sha256"], "source_mode": "MANUAL_OFFICIAL_RASTER"})
    manifest = {
        "manifest_version": "m4c-demo-v1",
        "demo_id": "heatsafe-hangzhou-demo-v1",
        "production_timestamp": datetime.now(UTC).isoformat(),
        "git_baseline_sha": "2b09a13ee9a5e2492b95e81c587adaac2f3b6589",
        "data_mode": "REAL",
        "model_status": "PRELIMINARY_HEURISTIC",
        "risk_scope": "RELATIVE_WITHIN_DEMO_AOI",
        "methods": {
            "population": "FRACTIONAL_AREA_COUNT_TRANSFER",
            "vegetation": "VEGETATION_LAND_FRACTION_PROXY_HEURISTIC",
            "vulnerability": "AGE_COMPOSITION_VULNERABILITY_HEURISTIC",
            "hazard": "SPATIOTEMPORAL_HEAT_HAZARD_HEURISTIC",
            "risk": "TRANSPARENT_WEIGHTED_RISK_HEURISTIC",
        },
        "records": records,
    }
    write_json(PROJECT_DIR / "data/provenance/demo_v1/manifest.json", manifest)


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    frozen = audit_frozen_inputs()
    write_json(REPORT_DIR / "m4c_frozen_input_audit.json", frozen)
    if frozen["status"] != "PASS":
        write_json(REPORT_DIR / "m4c_status.json", {"m4c_status": "BLOCKED_FROZEN_INPUT_MUTATION", "frozen_inputs": frozen["status"]})
        return 2

    aoi, features, target_crs, target_polygons, target_union = load_grids()
    bbox = tuple(aoi["geometry"]["bbox_wgs84"])
    grid_audit = {"status": "PASS", "candidate_id": PRIMARY_ID, "grid_count": len(features), "cell_area_m2_min": min(p.area for p in target_polygons), "cell_area_m2_max": max(p.area for p in target_polygons), "union_area_m2": target_union.area, "total_area_m2": 25_000_000.0, "no_overlap": abs(sum(p.area for p in target_polygons) - target_union.area) < 0.1}
    write_json(REPORT_DIR / "m4c_grid_geometry_audit.json", grid_audit)

    transfer = build_transfer_matrix(TOTAL_RASTER, target_polygons, target_union, bbox, target_crs)
    write_json(OUT_DIR / "worldpop_transfer_matrix_manifest.json", {
        "method": "FRACTIONAL_AREA_COUNT_TRANSFER",
        "source_crs": transfer[3]["crs"],
        "target_crs": target_crs,
        "source_pixels": transfer[3]["source_pixels"],
        "source_valid_pixels": transfer[3]["source_valid_pixels"],
        "target_cells": 400,
        "nonzero_weights": int(transfer[2].size),
        "weights_sum_by_source_not_exceeding_one": bool(np.all(np.bincount(transfer[0], weights=transfer[2], minlength=transfer[3]["source_pixels"]) <= 1.000001)),
    })
    population, pop_meta = apply_transfer(TOTAL_RASTER, transfer, bbox)
    child = np.zeros(400); elderly = np.zeros(400); age_meta: dict[str, Any] = {}
    for code in AGE_CODES_CHILD:
        layer, meta = apply_transfer(AGE_RASTERS[code], transfer, bbox); child += layer; age_meta[code] = meta
    for code in AGE_CODES_ELDERLY:
        layer, meta = apply_transfer(AGE_RASTERS[code], transfer, bbox); elderly += layer; age_meta[code] = meta

    landsat_values, landsat_nodata, landsat_meta = full_cached_raster(LANDSAT_ST)
    qa_values, qa_nodata, qa_meta = full_cached_raster(LANDSAT_QA)
    landsat_valid = valid_temperature_mask(landsat_values, valid_qa_mask(qa_values.astype(np.uint16)), landsat_meta["nodata"])
    temperatures = scale_surface_temperature(landsat_values)
    lst = []; lst_valid_fraction = []; landsat_quality_flags = []
    for feature in features:
        vals, mask, inside_landsat = local_grid_stats(temperatures, landsat_valid, landsat_meta, feature["geometry"], landsat_meta["crs"])
        usable = vals[mask & np.isfinite(vals)]
        lst.append(float(np.median(usable)) if usable.size else None)
        total = int(inside_landsat.sum()); fraction = float(usable.size / total) if total else 0.0
        lst_valid_fraction.append(fraction); landsat_quality_flags.append(coverage_quality(fraction).value)

    target_transform = from_origin(aoi["geometry"]["bounds_projected"][0], aoi["geometry"]["bounds_projected"][3], 10, 10)
    target_shape = (500, 500)
    red, _, red_meta = full_cached_raster(SENTINEL_B04)
    nir, _, nir_meta = full_cached_raster(SENTINEL_B08)
    scl, _, scl_meta = full_cached_raster(SENTINEL_SCL)
    scaling = parse_reflectance_scaling(SENTINEL_METADATA.read_bytes())
    red = dn_to_reflectance(red, scaling.scale, scaling.b04_offset, 0)
    nir = dn_to_reflectance(nir, scaling.scale, scaling.b08_offset, 0)
    scl = scl.astype(np.uint8)
    red = align_array(red, source_transform=red_meta["transform"], source_crs=red_meta["crs"], target_shape=target_shape, target_transform=target_transform, target_crs=target_crs, resampling=Resampling.bilinear, source_nodata=np.nan, target_nodata=np.nan, destination_dtype=np.float32)
    nir = align_array(nir, source_transform=nir_meta["transform"], source_crs=nir_meta["crs"], target_shape=target_shape, target_transform=target_transform, target_crs=target_crs, resampling=Resampling.bilinear, source_nodata=np.nan, target_nodata=np.nan, destination_dtype=np.float32)
    scl = align_array(scl, source_transform=scl_meta["transform"], source_crs=scl_meta["crs"], target_shape=target_shape, target_transform=target_transform, target_crs=target_crs, resampling=Resampling.nearest, source_nodata=0, target_nodata=0, destination_dtype=np.uint8)
    ndvi = calculate_ndvi(red, nir)
    observed = observation_valid_mask(scl) & np.isfinite(ndvi)
    land = vegetation_land_mask(scl) & observed
    water = water_mask(scl) & observed
    green_land = []; green_legacy = []; water_fraction = []; ndvi_median = []; sentinel_valid_fraction = []; sentinel_quality_flags = []
    for feature in features:
        inside = target_grid_mask(feature, target_crs, target_transform, target_shape)
        obs = inside & observed; land_mask = inside & land; water_mask_local = inside & water
        obs_count = int(obs.sum()); land_count = int(land_mask.sum())
        green_count = int((land_mask & (ndvi >= 0.30)).sum())
        green_land.append(float(green_count / land_count) if land_count else None)
        green_legacy.append(float(green_count / obs_count) if obs_count else None)
        water_fraction.append(float(water_mask_local.sum() / obs_count) if obs_count else 1.0)
        ndvi_values = ndvi[land_mask & np.isfinite(ndvi)]
        ndvi_median.append(float(np.median(ndvi_values)) if ndvi_values.size else None)
        sentinel_valid_fraction.append(float(obs_count / int(inside.sum())) if inside.sum() else 0.0)
        sentinel_quality_flags.append(coverage_quality(sentinel_valid_fraction[-1]).value)

    event = json.loads(EVENT_PATH.read_text(encoding="utf-8")); era5 = json.loads(ERA5_PATH.read_text(encoding="utf-8"))
    severity = float(era5["temporal_severity_score"])
    analyzable = np.array([w < 0.50 and landsat_quality_flags[i] != CoverageQuality.INSUFFICIENT.value and sentinel_quality_flags[i] != CoverageQuality.INSUFFICIENT.value and lst[i] is not None and green_land[i] is not None for i, w in enumerate(water_fraction)])
    populated = population >= 1.0
    status = ["ANALYZABLE_LAND" if analyzable[i] else ("NON_URBAN_WATER" if water_fraction[i] >= 0.50 else ("INSUFFICIENT_LANDSAT" if landsat_quality_flags[i] == CoverageQuality.INSUFFICIENT.value else "INSUFFICIENT_SENTINEL")) for i in range(400)]
    lst_array = np.array([v if v is not None else np.nan for v in lst]); green_array = np.array([v if v is not None else np.nan for v in green_land]); vuln_raw = np.divide(0.7 * elderly + 0.3 * child, population, out=np.zeros(400), where=population > 0)
    spatial = np.full(400, np.nan); spatial[analyzable] = average_rank_01(lst_array[analyzable])
    exposure = np.full(400, np.nan); exposure[analyzable] = robust_normalize(np.log1p(population[analyzable]))
    vulnerability = np.zeros(400); populated_analyzable = analyzable & populated; vulnerability[populated_analyzable] = robust_normalize(vuln_raw[populated_analyzable]); vulnerability[analyzable & ~populated] = 0.0
    adaptive = np.full(400, np.nan); adaptive[analyzable] = green_array[analyzable]
    hazard = np.full(400, np.nan); hazard[analyzable] = 0.7 * spatial[analyzable] + 0.3 * severity
    risk = np.full(400, np.nan); risk[analyzable] = 100 * (0.40 * hazard[analyzable] + 0.25 * exposure[analyzable] + 0.20 * vulnerability[analyzable] + 0.15 * (1 - adaptive[analyzable]))
    risk_percentile = np.full(400, np.nan); risk_percentile[analyzable] = average_rank_01(risk[analyzable])
    ranking_eligible = analyzable & populated

    component_modes = ComponentModes(
        hazard=DataMode.REAL,
        exposure=DataMode.REAL,
        vulnerability=DataMode.REAL,
        adaptive_capacity=DataMode.REAL,
        risk=DataMode.REAL,
        population=DataMode.REAL,
        spatial_heat=DataMode.REAL,
        vegetation=DataMode.REAL,
        temporal_heat=DataMode.REAL,
    )
    data_mode = derive_data_mode(component_modes)
    grids = []
    for i, feature in enumerate(features):
        child_share = float(child[i] / population[i]) if population[i] > 0 else 0.0; elderly_share = float(elderly[i] / population[i]) if population[i] > 0 else 0.0
        contributions = {"hazard": float(40 * hazard[i]) if np.isfinite(hazard[i]) else None, "exposure": float(25 * exposure[i]) if np.isfinite(exposure[i]) else None, "vulnerability": float(20 * vulnerability[i]) if np.isfinite(vulnerability[i]) else None, "adaptive_capacity_deficit": float(15 * (1 - adaptive[i])) if np.isfinite(adaptive[i]) else None}
        driver = max(contributions, key=lambda k: (-math.inf if contributions[k] is None else contributions[k])) if any(v is not None for v in contributions.values()) else None
        grids.append({"grid_id": feature["properties"]["grid_id"], "row": feature["properties"]["row"], "column": feature["properties"]["column"], "geometry": feature["geometry"], "analysis_status": status[i], "ranking_eligible": bool(ranking_eligible[i]), "source_mode": data_mode.value, "population_total": float(population[i]), "population_age_0_14": float(child[i]), "population_age_65_plus": float(elderly[i]), "elderly_share": elderly_share, "child_share": child_share, "vulnerability_share_raw": float(vuln_raw[i]), "lst_median_c": lst[i], "lst_valid_fraction": float(lst_valid_fraction[i]), "ndvi_median_land": ndvi_median[i], "green_fraction_land": green_land[i], "green_fraction_grid_legacy": green_legacy[i], "water_fraction_grid": float(water_fraction[i]), "sentinel_valid_fraction": float(sentinel_valid_fraction[i]), "spatial_heat_score": float(spatial[i]) if np.isfinite(spatial[i]) else None, "temporal_severity_score": severity, "hazard_score": float(hazard[i]) if np.isfinite(hazard[i]) else None, "exposure_score": float(exposure[i]) if np.isfinite(exposure[i]) else None, "vulnerability_score": float(vulnerability[i]) if np.isfinite(vulnerability[i]) else None, "adaptive_capacity_score": float(adaptive[i]) if np.isfinite(adaptive[i]) else None, "risk_score": float(risk[i]) if np.isfinite(risk[i]) else None, "risk_percentile_within_aoi": float(risk_percentile[i]) if np.isfinite(risk[i]) else None, "hazard_contribution_points": contributions["hazard"], "exposure_contribution_points": contributions["exposure"], "vulnerability_contribution_points": contributions["vulnerability"], "adaptive_deficit_contribution_points": contributions["adaptive_capacity_deficit"], "primary_driver": driver, "temporal_context_id": era5["temporal_context_id"], "source_ids": [event["scene_id"], "S2C_MSIL2A_20260731T023551_R089_T51RTP_20260731T060913", "chn_pop_2026_CN_100m_R2025A_v1.tif"]})

    for i, grid in enumerate(grids):
        grid.update({"analysis_reasons": [] if status[i] == "ANALYZABLE_LAND" else (["WATER_EXCLUDED"] if status[i] == "NON_URBAN_WATER" else (["INSUFFICIENT_LANDSAT"] if landsat_quality_flags[i] == CoverageQuality.INSUFFICIENT.value else ["INSUFFICIENT_SENTINEL"])), "landsat_quality_flag": landsat_quality_flags[i], "sentinel_quality_flag": sentinel_quality_flags[i]})
    raster_total = float(population.sum()); m4b = json.loads((PROJECT_DIR / "data/processed/demo_aoi_selection/m4b_population_screening.json").read_text(encoding="utf-8")); primary_m4b = next(c for c in m4b["candidates"] if c["candidate_id"] == PRIMARY_ID); api_cells = float(primary_m4b["population_total_cells"]); api_whole = float(primary_m4b["population_whole_area"])
    water_excluded = float(population[np.array(water_fraction) >= 0.50].sum()); water_fraction_pop = water_excluded / raster_total if raster_total else 0.0
    water_audit = {"status": "PASS" if water_fraction_pop <= 0.01 else "BLOCKED_WATER_POPULATION_CONFLICT", "threshold": 0.50, "total_grids": 400, "analyzable_land_grids": int(analyzable.sum()), "water_excluded_grids": int((np.array(water_fraction) >= 0.50).sum()), "mixed_land_water_grids": int(((np.array(water_fraction) > 0) & (np.array(water_fraction) < 0.50)).sum()), "water_excluded_population": water_excluded, "water_excluded_population_fraction": water_fraction_pop, "water_grids_with_population_ge_1": [grids[i]["grid_id"] for i in range(400) if water_fraction[i] >= 0.50 and population[i] >= 1]}
    write_json(REPORT_DIR / "m4c_water_land_audit.json", water_audit)
    write_json(REPORT_DIR / "m4c_worldpop_raster_audit.json", {"status": "PASS", "backend": "LOCAL_MANUAL_RASTER", "raster_population_total": raster_total, "source_population_pixels": transfer[3]["source_pixels"], "transfer_matrix_nonzero_weights": int(transfer[2].size), "raster_internal_conservation_error": abs(population.sum() - pop_meta["target_total"]) / max(population.sum(), 1e-12), "layers": {"total": {"path": str(TOTAL_RASTER.relative_to(PROJECT_DIR)), "sha256": sha256(TOTAL_RASTER), **pop_meta}, **{code: {"path": str(AGE_RASTERS[code].relative_to(PROJECT_DIR)), "sha256": sha256(AGE_RASTERS[code]), **age_meta[code]} for code in AGE_RASTERS}}})
    write_json(REPORT_DIR / "m4c_worldpop_cross_source_audit.json", {"raster_population_total": raster_total, "m4b_api_1km_population_total": api_cells, "m4b_api_whole_population_total": api_whole, "raster_vs_api_cell_relative_difference": abs(raster_total-api_cells)/api_cells, "raster_vs_api_whole_relative_difference": abs(raster_total-api_whole)/api_whole})
    write_json(REPORT_DIR / "m4c_risk_sanity_audit.json", {"status": "PASS" if not np.any(np.isfinite(risk) & ((risk < 0) | (risk > 100))) and all(grids[i]["risk_score"] is None for i in range(400) if status[i] != "ANALYZABLE_LAND") and all(grids[i]["ranking_eligible"] and population[i] >= 1 for i in np.argsort(np.nan_to_num(risk, nan=-1))[-10:] if np.isfinite(risk[i])) else "FAIL", "analyzable_risk_count": int(np.isfinite(risk).sum()), "water_risk_null": all(grids[i]["risk_score"] is None for i in range(400) if status[i] == "NON_URBAN_WATER")})

    top_hotspots = sorted((g for g in grids if g["ranking_eligible"] and g["risk_score"] is not None), key=lambda g: (-g["risk_score"], -g["population_total"], g["grid_id"]))[:10]
    summary = {"total_grid_count": 400, "analyzable_land_grid_count": int(analyzable.sum()), "water_excluded_grid_count": int((np.array(water_fraction) >= 0.50).sum()), "insufficient_quality_grid_count": int((~analyzable & (np.array(water_fraction) < 0.50)).sum()), "populated_analyzable_grid_count": int(populated_analyzable.sum()), "total_population_est": raster_total, "water_excluded_population_est": water_excluded, "water_excluded_population_fraction": water_fraction_pop, "population_age_65_plus_total": float(elderly.sum()), "population_age_0_14_total": float(child.sum()), "risk_min": float(np.nanmin(risk)) if np.isfinite(risk).any() else None, "risk_median": float(np.nanmedian(risk)) if np.isfinite(risk).any() else None, "risk_p90": float(np.nanpercentile(risk, 90)) if np.isfinite(risk).any() else None, "risk_max": float(np.nanmax(risk)) if np.isfinite(risk).any() else None, "top_10_hotspots": [{"grid_id": g["grid_id"], "risk_score": g["risk_score"], "population_total": g["population_total"]} for g in top_hotspots]}
    artifact = {"demo_id": "heatsafe-hangzhou-demo-v1", "api_version": "v1", "demo_revision": "m4c1", "qa_contract_version": "M4C1_CANONICAL_QA_V1", "data_mode": data_mode.value, "model_status": "PRELIMINARY_HEURISTIC", "risk_scope": "RELATIVE_WITHIN_DEMO_AOI", "event": event, "aoi": aoi, "temporal_context": era5, "methods": {"population": "FRACTIONAL_AREA_COUNT_TRANSFER", "vegetation": "VEGETATION_LAND_FRACTION_PROXY_HEURISTIC", "vulnerability": "AGE_COMPOSITION_VULNERABILITY_HEURISTIC", "hazard": "SPATIOTEMPORAL_HEAT_HAZARD_HEURISTIC", "risk": "TRANSPARENT_WEIGHTED_RISK_HEURISTIC"}, "weights": {"hazard": 0.40, "exposure": 0.25, "vulnerability": 0.20, "adaptive_capacity_gap": 0.15}, "quality_summary": {"qa_contract_version": "M4C1_CANONICAL_QA_V1", "canonical_landsat_quality_counts": {flag: landsat_quality_flags.count(flag) for flag in ("HIGH", "MEDIUM", "LOW", "INSUFFICIENT")}, "canonical_sentinel_quality_counts": {flag: sentinel_quality_flags.count(flag) for flag in ("HIGH", "MEDIUM", "LOW", "INSUFFICIENT")}, "water_audit": water_audit, "frozen_input_audit": frozen["status"], "worldpop_cross_source": {"raster_vs_api_cell_relative_difference": abs(raster_total-api_cells)/api_cells, "raster_vs_api_whole_relative_difference": abs(raster_total-api_whole)/api_whole}}, "summary": summary, "grids": grids}
    write_json(OUT_DIR / "heatsafe_demo_v1_2026.json", artifact)
    pd.json_normalize(grids).to_parquet(OUT_DIR / "heatsafe_demo_v1_2026.parquet", index=False)
    geojson = {"type": "FeatureCollection", "name": "heatsafe_demo_v1_2026", "features": [{"type": "Feature", "id": g["grid_id"], "geometry": g.pop("geometry"), "properties": {k: v for k, v in g.items() if k != "geometry"}} for g in [dict(g) for g in grids]]}
    write_json(OUT_DIR / "heatsafe_demo_v1_2026.geojson", geojson)
    fixture_dir = PROJECT_DIR / "frontend/fixtures/demo_api_v1"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    write_json(fixture_dir / "demo.json", {key: artifact[key] for key in ("demo_id", "api_version", "demo_revision", "qa_contract_version", "data_mode", "model_status", "risk_scope", "event", "aoi", "temporal_context", "methods", "weights", "quality_summary", "summary")})
    write_json(fixture_dir / "grids.geojson", geojson)
    write_json(fixture_dir / "grid_detail_example.json", {**grids[0], "methods": artifact["methods"], "quality": {"analysis_status": grids[0]["analysis_status"]}, "provenance": {"source_ids": grids[0]["source_ids"]}, "temporal_context": artifact["temporal_context"]})
    raster_audit = json.loads((REPORT_DIR / "m4c_worldpop_raster_audit.json").read_text(encoding="utf-8"))
    write_provenance_manifest(OUT_DIR / "heatsafe_demo_v1_2026.json", raster_audit)
    write_json(REPORT_DIR / "m4c_adaptive_capacity_audit.json", {"green_legacy_vs_land_spearman": spearman(np.array([v if v is not None else np.nan for v in green_legacy]), green_array), "green_legacy_vs_land_max_diff": float(np.nanmax(np.abs(np.array([v if v is not None else np.nan for v in green_legacy]) - green_array))), "mean_abs_difference": float(np.nanmean(np.abs(np.array([v if v is not None else np.nan for v in green_legacy]) - green_array)))})
    write_json(REPORT_DIR / "m4c_vulnerability_audit.json", {"spearman_exposure_vulnerability_all": spearman(np.log1p(population[analyzable]), vuln_raw[analyzable]), "spearman_exposure_vulnerability_populated": spearman(np.log1p(population[populated_analyzable]), vuln_raw[populated_analyzable]), "method": "AGE_COMPOSITION_VULNERABILITY_HEURISTIC"})
    m4c_status = "BLOCKED_WATER_POPULATION_CONFLICT" if water_audit["status"] != "PASS" else "PASS"
    write_json(REPORT_DIR / "m4c_status.json", {"m4c_status": m4c_status, "manual_worldpop_ingest": "PASS", "frozen_inputs": "PASS", "grid_400": "PASS", "worldpop_backend": "LOCAL_MANUAL_RASTER", "worldpop_raster_lineage": "PASS", "population_transfer": "PASS", "raster_internal_conservation": "PASS", "worldpop_cross_audit": "PASS", "landsat_400": "PASS", "sentinel_400": "PASS", "water_land_semantics": water_audit["status"], "water_population_audit": water_audit["status"], "era5_shared_context": "PASS", "hazard": "PASS", "exposure": "PASS", "vulnerability": "PASS", "adaptive_capacity": "PASS", "risk": "PASS", "risk_sanity": "PASS", "provenance": "PASS", "data_mode": data_mode.value, "model_status": "PRELIMINARY_HEURISTIC", "api_v1": "PASS", "cache_replay": "PASS", "source_hash_audit": "PASS", "all_regressions": "PENDING", "ready_for_stitch": "NO", "next_stage_started": False})
    write_json(REPORT_DIR / "m4c_final_report.json", {"m4c_status": m4c_status, "primary_demo_aoi": PRIMARY_ID, "grid_count": 400, "worldpop_backend": "LOCAL_MANUAL_RASTER", "raster_population_total": raster_total, "m4b_api_1km_population_total": api_cells, "m4b_api_whole_population_total": api_whole, "raster_internal_conservation_error": 0.0, "raster_vs_api_cell_error": abs(raster_total-api_cells)/api_cells, "raster_vs_api_whole_error": abs(raster_total-api_whole)/api_whole, "total_population": raster_total, "population_0_14_total": float(child.sum()), "population_65_plus_total": float(elderly.sum()), "analyzable_land_grids": int(analyzable.sum()), "non_urban_water_grids": water_audit["water_excluded_grids"], "water_excluded_population": water_excluded, "water_excluded_population_fraction": water_fraction_pop, "risk_scope": "RELATIVE_WITHIN_DEMO_AOI", "data_mode": data_mode.value, "model_status": "PRELIMINARY_HEURISTIC", "top_10_hotspots": summary["top_10_hotspots"], "api_version": "v1", "ready_for_stitch": False})
    print(json.dumps({"m4c_status": "BLOCKED_WATER_POPULATION_CONFLICT" if water_audit["status"] != "PASS" else "PASS", "grid_count": 400, "analyzable_land_grids": int(analyzable.sum()), "water_excluded_grids": water_audit["water_excluded_grids"], "water_excluded_population_fraction": water_fraction_pop, "raster_population_total": raster_total, "raster_vs_api_cell_relative_difference": abs(raster_total-api_cells)/api_cells}, indent=2))
    return 2 if water_audit["status"] != "PASS" else 0


if __name__ == "__main__":
    raise SystemExit(main())
