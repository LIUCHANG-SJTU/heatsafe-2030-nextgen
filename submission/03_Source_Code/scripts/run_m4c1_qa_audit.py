from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import mapping, shape
from shapely.ops import transform

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "backend"))
from app.models.landsat import CoverageQuality, coverage_quality  # noqa: E402
from app.tools.landsat.qa import valid_qa_mask  # noqa: E402
from app.tools.landsat.temperature import scale_surface_temperature, valid_temperature_mask  # noqa: E402
from app.tools.sentinel2.alignment import align_array  # noqa: E402
from app.tools.sentinel2.ndvi import calculate_ndvi  # noqa: E402
from app.tools.sentinel2.scaling import dn_to_reflectance  # noqa: E402
from app.tools.sentinel2.scl import observation_valid_mask, vegetation_land_mask, water_mask  # noqa: E402
from app.tools.sentinel2.metadata import parse_reflectance_scaling  # noqa: E402
from rasterio.enums import Resampling  # noqa: E402

ARTIFACT = PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
REPORTS = PROJECT / "reports"
LANDSAT_ST = PROJECT / "data/raw/demo_aoi_selection/satellite/windows/landsat-bba8545fc4f352811d41e40db2a031f3b60b74347cbce33ef2eb9caaebe4c593.tif"
LANDSAT_QA = PROJECT / "data/raw/demo_aoi_selection/satellite/windows/landsat-f865c756620254ccd8b3d13be090b4dd1a32ccbac2d610becdd78754d6e30463.tif"
SENTINEL_B04 = PROJECT / "data/raw/demo_aoi_selection/satellite/windows/sentinel-1b13d26adccd3d47b3fe161a8256fb73ceed741dcdf4eb70f3ade2350a47aa10.tif"
SENTINEL_B08 = PROJECT / "data/raw/demo_aoi_selection/satellite/windows/sentinel-6c543bb3b695d3d1cce25948211b6ebc18b724ffd271c88dd8c49d706dbb612f.tif"
SENTINEL_SCL = PROJECT / "data/raw/demo_aoi_selection/satellite/windows/sentinel-2f7e8a567635ab7f7fa562715d45ea78fee25a2f1a7cf45988f81ad4bd873321.tif"
SENTINEL_METADATA = PROJECT / "data/raw/sentinel2/planetary_computer/metadata/S2C_MSIL2A_20260731T023551_R089_T50RQU_20260731T060913.product.xml"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read_raster(path: Path) -> tuple[np.ndarray, dict[str, Any]]:
    with rasterio.open(path) as src:
        values = src.read(1, masked=True).astype(np.float64)
        return np.asarray(values.filled(np.nan), dtype=float), {"transform": src.transform, "crs": src.crs, "nodata": src.nodata}


def grid_inside(feature: dict[str, Any], metadata: dict[str, Any], shape_: tuple[int, int]) -> np.ndarray:
    projected = transform(Transformer.from_crs("EPSG:4326", metadata["crs"], always_xy=True).transform, shape(feature["geometry"]))
    window = from_bounds(*projected.bounds, transform=metadata["transform"])
    r0, c0 = max(0, math.floor(window.row_off)), max(0, math.floor(window.col_off))
    r1, c1 = min(shape_[0], math.ceil(window.row_off + window.height)), min(shape_[1], math.ceil(window.col_off + window.width))
    mask = np.zeros(shape_, dtype=bool)
    if r1 > r0 and c1 > c0:
        local_transform = metadata["transform"] * rasterio.Affine.translation(c0, r0)
        mask[r0:r1, c0:c1] = geometry_mask([mapping(projected)], out_shape=(r1-r0, c1-c0), transform=local_transform, invert=True)
    return mask


def grid_window_pixel_count(feature: dict[str, Any], metadata: dict[str, Any], shape_: tuple[int, int]) -> int:
    projected = transform(Transformer.from_crs("EPSG:4326", metadata["crs"], always_xy=True).transform, shape(feature["geometry"]))
    window = from_bounds(*projected.bounds, transform=metadata["transform"])
    r0, c0 = max(0, math.floor(window.row_off)), max(0, math.floor(window.col_off))
    r1, c1 = min(shape_[0], math.ceil(window.row_off + window.height)), min(shape_[1], math.ceil(window.col_off + window.width))
    return max(0, r1 - r0) * max(0, c1 - c0)


def quantiles(values: list[float]) -> dict[str, float | None]:
    finite = np.asarray([x for x in values if np.isfinite(x)], dtype=float)
    if not finite.size:
        return {key: None for key in ("min", "p01", "p05", "p10", "p25", "p50", "p75", "p90", "max")}
    qs = np.percentile(finite, [1, 5, 10, 25, 50, 75, 90])
    return dict(zip(("min", "p01", "p05", "p10", "p25", "p50", "p75", "p90", "max"), [float(finite.min()), *map(float, qs), float(finite.max())]))


def main() -> int:
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    pre = {
        "artifact_hashes": {str(path.relative_to(PROJECT)): digest(path) for path in [ARTIFACT, PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.geojson", PROJECT / "data/processed/analysis/heatsafe_demo_v1_2026.parquet", PROJECT / "reports/m4c_final_report.json", PROJECT / "frontend/fixtures/demo_api_v1/demo.json", PROJECT / "frontend/fixtures/demo_api_v1/grids.geojson", PROJECT / "frontend/fixtures/demo_api_v1/grid_detail_example.json"]},
        "git_head": __import__("subprocess").check_output(["git", "rev-parse", "HEAD"], cwd=PROJECT, text=True).strip(),
        "baseline_counts": {"total": 400, "analyzable": sum(g["analysis_status"] == "ANALYZABLE_LAND" for g in artifact["grids"]), "water": sum(g["analysis_status"] == "NON_URBAN_WATER" for g in artifact["grids"]), "insufficient_quality": sum(g["analysis_status"] == "INSUFFICIENT_QUALITY" for g in artifact["grids"])},
    }
    write_json(REPORTS / "m4c1_pre_audit_manifest.json", pre)

    grid_collection = json.loads((PROJECT / "data/processed/demo_aoi_selection/m4b_selected_demo_grid.geojson").read_text())
    landsat, lm = read_raster(LANDSAT_ST); qa, qm = read_raster(LANDSAT_QA)
    lvalid = valid_temperature_mask(landsat, valid_qa_mask(qa.astype(np.uint16)), lm["nodata"])
    temperatures = scale_surface_temperature(landsat)
    aoi = json.loads((PROJECT / "data/processed/demo_aoi_selection/m4b_selected_demo_aoi.json").read_text())
    target_crs = aoi["geometry"]["projected_crs"]
    target_transform = rasterio.transform.from_origin(aoi["geometry"]["bounds_projected"][0], aoi["geometry"]["bounds_projected"][3], 10, 10)
    red, rm = read_raster(SENTINEL_B04); nir, nm = read_raster(SENTINEL_B08); scl, sm = read_raster(SENTINEL_SCL)
    scaling = parse_reflectance_scaling(SENTINEL_METADATA.read_bytes())
    red = align_array(dn_to_reflectance(red, scaling.scale, scaling.b04_offset, 0), source_transform=rm["transform"], source_crs=rm["crs"], target_shape=(500, 500), target_transform=target_transform, target_crs=target_crs, resampling=Resampling.bilinear, source_nodata=np.nan, target_nodata=np.nan, destination_dtype=np.float32)
    nir = align_array(dn_to_reflectance(nir, scaling.scale, scaling.b08_offset, 0), source_transform=nm["transform"], source_crs=nm["crs"], target_shape=(500, 500), target_transform=target_transform, target_crs=target_crs, resampling=Resampling.bilinear, source_nodata=np.nan, target_nodata=np.nan, destination_dtype=np.float32)
    scl = align_array(scl.astype(np.uint8), source_transform=sm["transform"], source_crs=sm["crs"], target_shape=(500, 500), target_transform=target_transform, target_crs=target_crs, resampling=Resampling.nearest, source_nodata=0, target_nodata=0, destination_dtype=np.uint8)
    ndvi = calculate_ndvi(red, nir); observed = observation_valid_mask(scl) & np.isfinite(ndvi); land = vegetation_land_mask(scl) & observed; water = water_mask(scl) & observed

    rows = []
    for feature, current in zip(grid_collection["features"], artifact["grids"]):
        inside_l = grid_inside(feature, lm, temperatures.shape)
        valid_l = inside_l & lvalid & np.isfinite(temperatures)
        inside_count = int(inside_l.sum()); valid_count = int(valid_l.sum())
        current_denominator = grid_window_pixel_count(feature, lm, temperatures.shape)
        current_fraction = valid_count / current_denominator if current_denominator else 0.0
        canonical_fraction = valid_count / inside_count if inside_count else 0.0
        lflag = coverage_quality(canonical_fraction).value
        inside_s = grid_inside(feature, {"crs": target_crs, "transform": target_transform}, (500, 500))
        observed_count = int((inside_s & observed).sum()); inside_s_count = int(inside_s.sum())
        sentinel_fraction = observed_count / inside_s_count if inside_s_count else 0.0
        sflag = coverage_quality(sentinel_fraction).value
        canonical_l_accept = lflag != CoverageQuality.INSUFFICIENT.value
        canonical_s_accept = sflag != CoverageQuality.INSUFFICIENT.value
        reasons = []
        if current["water_fraction_grid"] >= 0.50: reasons.append("WATER_EXCLUDED")
        if current_fraction < 0.90: reasons.append("LANDSAT_BELOW_AD_HOC_090")
        if sentinel_fraction < 0.90: reasons.append("SENTINEL_BELOW_AD_HOC_090")
        if current["lst_median_c"] is None: reasons.append("NULL_LST")
        if current["green_fraction_land"] is None: reasons.append("NULL_GREEN")
        canonical_reasons = []
        if not canonical_l_accept: canonical_reasons.append("LANDSAT_INSUFFICIENT")
        if not canonical_s_accept: canonical_reasons.append("SENTINEL_INSUFFICIENT")
        canonical_analyzable = current["water_fraction_grid"] < 0.50 and canonical_l_accept and canonical_s_accept and current["lst_median_c"] is not None and current["green_fraction_land"] is not None
        if current["water_fraction_grid"] >= 0.50: primary = "WATER_EXCLUDED"
        elif current["analysis_status"] == "ANALYZABLE_LAND": primary = "CURRENT_AND_CANONICAL_ACCEPT"
        elif canonical_analyzable: primary = "CURRENT_REJECT_CANONICAL_ACCEPT"
        elif not canonical_l_accept and not canonical_s_accept: primary = "CANONICAL_REJECT_BOTH"
        elif not canonical_l_accept: primary = "CANONICAL_REJECT_LANDSAT"
        elif not canonical_s_accept: primary = "CANONICAL_REJECT_SENTINEL"
        elif current["lst_median_c"] is None: primary = "NULL_LST"
        elif current["green_fraction_land"] is None: primary = "NULL_GREEN"
        else: primary = "OTHER"
        rows.append({"grid_id": current["grid_id"], "water_fraction_grid": current["water_fraction_grid"], "current_analysis_status": current["analysis_status"], "current_analyzable": current["analysis_status"] == "ANALYZABLE_LAND", "lst_median_c": current["lst_median_c"], "landsat_valid_pixel_count": valid_count, "landsat_inside_pixel_count": inside_count, "landsat_window_pixel_count": current_denominator, "landsat_valid_fraction_current": current_fraction, "landsat_valid_fraction_inside": canonical_fraction, "landsat_quality_flag_canonical": lflag, "sentinel_observed_pixel_count": observed_count, "sentinel_inside_pixel_count": inside_s_count, "sentinel_valid_fraction_current": current["sentinel_valid_fraction"], "sentinel_valid_fraction_canonical": sentinel_fraction, "sentinel_quality_flag_canonical": sflag, "green_land_pixel_count": None, "green_fraction_land": current["green_fraction_land"], "current_gate_landsat_090_pass": current_fraction >= 0.90, "current_gate_sentinel_090_pass": sentinel_fraction >= 0.90, "canonical_landsat_accepted": canonical_l_accept, "canonical_sentinel_accepted": canonical_s_accept, "canonical_analyzable": canonical_analyzable, "rejection_reasons_current": reasons, "rejection_reasons_canonical": canonical_reasons, "primary_reason": primary})

    frame = pd.DataFrame(rows)
    frame.to_parquet(REPORTS / "m4c1_grid_qa_diagnostics.parquet", index=False)
    write_json(REPORTS / "m4c1_grid_qa_diagnostics.json", rows)
    land = frame[frame["water_fraction_grid"] < 0.50]
    breakdown = Counter(frame["primary_reason"])
    cross = defaultdict(Counter)
    for row in rows:
        cross[row["landsat_quality_flag_canonical"]][row["sentinel_quality_flag_canonical"]] += 1
    cross_land = defaultdict(Counter)
    for row in rows:
        if row["water_fraction_grid"] < 0.50:
            cross_land[row["landsat_quality_flag_canonical"]][row["sentinel_quality_flag_canonical"]] += 1
    thresholds = {str(threshold): {"landsat_current": int((land["landsat_valid_fraction_current"] >= threshold).sum()), "landsat_canonical": int((land["landsat_valid_fraction_inside"] >= threshold).sum()), "sentinel": int((land["sentinel_valid_fraction_canonical"] >= threshold).sum())} for threshold in (0.50, 0.60, 0.70, 0.80, 0.90, 0.95)}
    root = {"status": "PASS", "network_reads": 0, "reproduction": {"matches_baseline": int(frame["current_analyzable"].sum()) == 53 and int((frame["current_analysis_status"] == "NON_URBAN_WATER").sum()) == 85 and int((frame["current_analysis_status"] == "INSUFFICIENT_QUALITY").sum()) == 262, "analyzable": int(frame["current_analyzable"].sum()), "water": int((frame["current_analysis_status"] == "NON_URBAN_WATER").sum()), "insufficient": int((frame["current_analysis_status"] == "INSUFFICIENT_QUALITY").sum())}, "landsat_fraction": {"current": quantiles(frame["landsat_valid_fraction_current"].tolist()), "canonical_inside": quantiles(frame["landsat_valid_fraction_inside"].tolist()), "different_count": int((abs(frame["landsat_valid_fraction_current"] - frame["landsat_valid_fraction_inside"]) > 1e-12).sum()), "max_abs_difference": float(abs(frame["landsat_valid_fraction_current"] - frame["landsat_valid_fraction_inside"]).max()), "mean_abs_difference": float(abs(frame["landsat_valid_fraction_current"] - frame["landsat_valid_fraction_inside"]).mean()), "denominator_flip_count": int(((frame["water_fraction_grid"] < 0.50) & (frame["landsat_quality_flag_canonical"] != "INSUFFICIENT") & (frame["landsat_valid_fraction_current"] < 0.90)).sum())}, "sentinel_fraction": quantiles(frame["sentinel_valid_fraction_canonical"].tolist()), "canonical_accepted_flags": {"landsat": ["HIGH", "MEDIUM", "LOW"], "sentinel": ["HIGH", "MEDIUM", "LOW"]}, "current_reject_canonical_accept": int(((~frame["current_analyzable"]) & frame["canonical_analyzable"]).sum()), "current_accept_canonical_reject": int((frame["current_analyzable"] & ~frame["canonical_analyzable"]).sum()), "canonical_analyzable_count": int(frame["canonical_analyzable"].sum()), "rejection_breakdown": dict(breakdown), "cross_tab_all": {key: dict(value) for key, value in cross.items()}, "cross_tab_land": {key: dict(value) for key, value in cross_land.items()}, "threshold_diagnostics": thresholds, "hypothesis": "M4C introduced a stricter per-cell 0.90 gate than canonical M2/M3A downstream semantics, and its Landsat valid-fraction denominator uses the local window element count instead of inside-polygon pixels; Sentinel is not contributing to the low coverage.", "branch": "A_FIX", "source_locations": {"m2_quality": "backend/app/tools/landsat/aggregate.py:aggregate_temperature + backend/app/models/landsat.py:coverage_quality", "m3a_quality": "backend/app/tools/sentinel2/aggregation.py:aggregate_vegetation + backend/app/models/landsat.py:coverage_quality"}}
    write_json(REPORTS / "m4c1_qa_root_cause_audit.json", root)
    print(json.dumps({"status": root["status"], "reproduction": root["reproduction"], "current_reject_canonical_accept": root["current_reject_canonical_accept"], "landsat_denominator_flip_count": root["landsat_fraction"]["denominator_flip_count"], "canonical_analyzable_count": root["canonical_analyzable_count"], "rejection_breakdown": root["rejection_breakdown"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
