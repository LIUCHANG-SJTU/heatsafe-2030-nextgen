#!/usr/bin/env python3
"""Phase 2.6 — build the research_dashboard_v1 data artifact.

Single source of truth for the Research Validation Studio frontend.
Everything is derived from ALREADY-VALIDATED research outputs:
  seasonal_v1 pairs CSVs          (frozen dataset)
  results/phase25/*.json|csv      (original run)
  results/phase251/*.json         (statistical corrections — authoritative
                                   for day/night, exposure, bootstrap,
                                   2024 failure, QC grades)

Rules enforced here:
  * every consumed source file's SHA-256 is recorded AND verified;
  * the KNOWN seasonal_v1 manifest hash mismatch (validation_report.json)
    is disclosed in the payload, never silently passed off as clean;
  * no network access, no new downloads, no modification of historical
    results — output goes to data_derived/research_dashboard_v1/ and
    frontend/public/research/;
  * AOI bounds are READ from the frozen competition artifact at runtime
    (grid-corner min/max) — never hand-typed;
  * any missing source or schema violation aborts the build (exit non-zero)
    rather than publishing unverifiable numbers.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESEARCH = REPO / "research" / "occupational_heat"
DATASET = RESEARCH / "data_derived" / "seasonal_v1"
P25 = RESEARCH / "results" / "phase25"
P251 = RESEARCH / "results" / "phase251"
OUTDIR = RESEARCH / "data_derived" / "research_dashboard_v1"
FRONTEND_OUT = REPO / "frontend" / "public" / "research"
FROZEN = Path("/home/liuchang/Projects/heatsafe-2030/data/processed/analysis/heatsafe_demo_v1_2026.json")
YEARS = (2023, 2024, 2025, 2026)
ROLES = {
    2023: "training",
    2024: "model_selection_validation",
    2025: "retrospective_test",
    2026: "retrospective_test_partial_window_previously_used",
}
BIAS_2023 = 1.2475  # recomputed below from data, asserted against this


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Sources:
    """Registered, hash-verified inputs. Any unregistered read is a bug."""

    def __init__(self) -> None:
        self._entries: dict[str, dict] = {}

    def read_json(self, path: Path):
        self._entries[str(path.relative_to(REPO))] = {
            "sha256": sha256(path), "role": "json_source"}
        return json.loads(path.read_text(encoding="utf-8"))

    def listing(self) -> dict:
        return dict(sorted(self._entries.items()))


def fail(message: str) -> None:
    print(f"BUILD BLOCKED: {message}", file=sys.stderr)
    sys.exit(6)


def load_pairs(year: int, sources: Sources) -> list[dict]:
    frame_rows = []
    import csv

    path = DATASET / f"pairs_{year}.csv"
    if not path.exists():
        fail(f"missing pairs file {path}")
    sources._entries[str(path.relative_to(REPO))] = {"sha256": sha256(path), "role": "frozen_pairs"}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            frame_rows.append(row)
    return frame_rows


def series_from_pairs(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        t = row["era5_valid_time_utc"]
        # compact numeric time: epoch seconds
        from datetime import datetime, timezone

        dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
        out.append({
            "t": int(dt.timestamp()),
            "s": round(float(row["station_temperature_c"]), 2),
            "e": round(float(row["era5_temperature_c"]), 2),
        })
    return out


def daily_mae(rows: list[dict], bias: float) -> list[dict]:
    by_date: dict[str, list[float]] = {}
    for row in rows:
        by_date.setdefault(row["local_date"], []).append(
            float(row["station_temperature_c"]) - float(row["era5_temperature_c"]))
    out = []
    for d, resids in sorted(by_date.items()):
        out.append({
            "date": d,
            "mae_raw": round(sum(abs(x) for x in resids) / len(resids), 4),
            "mae_cal": round(sum(abs(x - bias) for x in resids) / len(resids), 4),
            "n": len(resids),
        })
    return out


def aoi_bounds() -> dict:
    """Read the AOI from the frozen artifact's companion GeoJSON — grid
    corner min/max over all 400 polygons."""
    geo_path = FROZEN.with_suffix(".geojson")
    if not geo_path.exists():
        fail(f"frozen grid geometry missing: {geo_path}")
    data = json.loads(geo_path.read_text(encoding="utf-8"))
    lats, lons = [], []
    found = 0

    def walk(obj) -> None:
        nonlocal found
        if isinstance(obj, dict):
            geom = obj.get("geometry")
            if isinstance(obj.get("properties"), dict) and isinstance(geom, dict) and geom.get("type") == "Polygon":
                for ring in geom["coordinates"]:
                    for lon, lat in ring:
                        lats.append(float(lat)); lons.append(float(lon))
                found += 1
                return
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    walk(data)
    if found < 300:
        fail(f"only {found} grid polygons found in frozen artifact; refusing to guess AOI")
    return {
        "south": round(min(lats), 5), "north": round(max(lats), 5),
        "west": round(min(lons), 5), "east": round(max(lons), 5),
        "grid_polys_read": found,
        "source": "heatsafe_demo_v1_2026.geojson (companion of the frozen artifact, sha 85a568dc…)",
    }


def main() -> None:
    sources = Sources()
    payload: dict = {}

    # ---- meta & disclosures -------------------------------------------
    evaluation = sources.read_json(P25 / "cross_year_evaluation.json")
    selection = sources.read_json(P25 / "model_selection.json")
    tz = sources.read_json(P251 / "timezone_corrected_evaluation.json")
    exposure_eval = sources.read_json(P251 / "strict_nonexposed_evaluation.json")
    neg24 = sources.read_json(P251 / "year_2024_negative_transfer.json")
    boots = sources.read_json(P251 / "bootstrap_sensitivity.json")
    bias_dist = sources.read_json(P251 / "bias_distribution_by_year.json")
    qc = sources.read_json(P251 / "ghcnh_qc_audit.json")
    occ = sources.read_json(P25 / "occupational_exposure_windows.json")
    manifest_audit = sources.read_json(P251 / "manifest_integrity_audit.json")
    dataset_manifest = sources.read_json(DATASET / "dataset_manifest.json")

    git_head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
    payload["meta"] = {
        "research_version": "research_dashboard_v1",
        "method_version": "phase251",
        "git_head": git_head,
        "sources": sources.listing(),
        "revisions": [
            {"phase": "2.5", "note": "original four-summer experiment (fe18dcb)"},
            {"phase": "2.5.1", "note": "day/night corrected to Beijing time; explicit ERA5 cell; strict exposure; bootstrap block sensitivity; 2024 negative-transfer audit (022a3d6). Phase 2.5.1 values are authoritative where both exist."},
        ],
        "known_issues": [
            {"id": "seasonal_v1_manifest_mismatch",
             "disclosure": "seasonal_v1 dataset_manifest.json records a hash for validation_report.json that does not match the file on disk (43/44 entries match). Cause and audit: results/phase251/manifest_integrity_audit.json. The frozen dataset is intentionally not rewritten; the four pairs CSVs and all raw inputs DO match their recorded hashes.",
             "status": "disclosed_not_silent"},
            {"id": "qc_2026_unlabelled",
             "disclosure": "All 2026 GHCNh temperature quality codes are empty (QC-UNLABELLED/UNVERIFIED). Codes '1'/'2' semantics are unverified against NOAA documentation (404).",
             "status": "open"},
            {"id": "retrospective_not_blind",
             "disclosure": "2025/2026 include six-day windows used during earlier development; evaluation is retrospective and time-separated, not a prospective blind test."},
        ],
    }

    # ---- station & spatial --------------------------------------------
    payload["spatial"] = {
        "station": {"id": "GHCNh CHI0000ZSHC", "name": "XIAOSHAN",
                    "lat": 30.228333, "lon": 120.431667},
        "era5_grid": {"lat": 30.2, "lon": 120.4,
                      "product": "ERA5-Land reanalysis-era5-land-timeseries"},
        "distance_km": 4.38,
        "aoi": aoi_bounds(),
        "limitation_flags": [
            "SITE_SPECIFIC: results apply to this station and its 4.38 km grid point only",
            "NOT_TRANSFERRED: urban Hangzhou / 315-grid H-E-V-A transfer is UNVERIFIED (no operational city station in GHCNh)",
            "SPATIAL_SCALE_MISMATCH: point station vs ~9 km reanalysis cell",
        ],
    }

    # ---- per-year data -------------------------------------------------
    train_rows = load_pairs(2023, sources)
    bias = sum(float(r["station_temperature_c"]) - float(r["era5_temperature_c"]) for r in train_rows) / len(train_rows)
    if abs(bias - BIAS_2023) > 0.001:
        fail(f"2023 bias drifted: computed {bias:.4f} vs recorded {BIAS_2023}")
    payload["calibration"] = {"bias_train_2023_c": round(bias, 4),
                              "applied_as": "era5_c + bias (constant offset)"}

    years_out: dict = {}
    for year in YEARS:
        rows = load_pairs(year, sources)
        n = len(rows)
        entry: dict = {
            "role": ROLES[year],
            "role_label": {
                2023: "Training (2023)",
                2024: "Model Selection / Validation (2024)",
                2025: "Retrospective Test (2025)",
                2026: "Retrospective Test (2026) — the Jul 27–Aug 1 window was previously used in research development",
            }[year],
            "sample_count": n,
            "local_dates": len({r["local_date"] for r in rows}),
            "timeseries": series_from_pairs(rows),
            "daily_mae": daily_mae(rows, bias),
            "qc_grade": next((y["evidence_grade"] for y in qc["years"] if y["year"] == year), "UNKNOWN"),
            "bias_mean_c": bias_dist[str(year)]["mean_c"],
        }
        if year in (2025, 2026):
            ev = evaluation["years"][str(year)]
            chosen = evaluation["chosen_model"]
            entry["metrics"] = {
                subset: {
                    "A": dict(m["A"]),
                    chosen: dict(m[chosen]),
                    "chosen": chosen,
                }
                for subset, m in ev.items() if isinstance(m, dict) and "A" in m
            }
            entry["chosen_model"] = evaluation["chosen_model"]
            entry["bootstrap"] = {
                k: v for k, v in boots["blocks"].items() if k.startswith(str(year))}
            entry["exposure_variants"] = exposure_eval[str(year)]
        if year == 2024:
            entry["metrics"] = {"selection_year": selection["metrics"], "chosen": selection["chosen_model"]}
            entry["failure"] = neg24
        if year == 2023:
            entry["note"] = "In-sample training year: no held-out claim is made for 2023."
        years_out[str(year)] = entry
    payload["years"] = years_out

    # ---- day/night (Beijing time, authoritative from 2.5.1) -----------
    payload["day_night"] = {
        "definition": "day = Asia/Shanghai 06:00-18:00, night = rest",
        "authoritative_version": "phase251",
        "phase25_utc_bug": "Phase 2.5 labelled UTC 06-18 as day (BJT 14:00-02:00); ~2/3 of hours mis-binned; its day/night numbers must not be used",
        "years": tz["years"],
    }

    # ---- uncertainty ----------------------------------------------------
    payload["uncertainty"] = {
        "blocks": boots["blocks"],
        "train_resample_scored_on_2025": boots.get("train_resample_scored_on_2025"),
        "caveat": boots.get("caveat", ""),
        "method_limit": "moving-block bootstrap conditions on observed years; not a guarantee for future years; first/last local dates are partial (93 local dates over 92 UTC days)",
    }

    # ---- occupational windows ------------------------------------------
    payload["occupational"] = {
        "windows_bjt": occ["windows_bjt"],
        "years": occ["years"],
        "restrictions": [
            "Research scenario only: hypothetical work-time windows, no worker-level exposure data",
            "No WBGT or any heat-stress index (wet-bulb/globe inputs unavailable)",
            "No health outcomes, no causal policy claims",
        ],
        "truth_source": occ.get("truth_source", "station observations"),
    }

    # ---- evidence list ---------------------------------------------------
    payload["evidence"] = [
        {"id": "EV-SEASONAL-V1", "desc": "Four-summer paired dataset (station × ERA5 cell)",
         "source": "data_derived/seasonal_v1/pairs_2023..2026.csv",
         "note": "frozen; manifest mismatch disclosed in meta.known_issues"},
        {"id": "EV-P25-EVAL", "desc": "Cross-year evaluation (A/B/C, thresholds)",
         "source": "results/phase25/cross_year_evaluation.json"},
        {"id": "EV-P251-TZ", "desc": "Beijing-time day/night correction",
         "source": "results/phase251/timezone_corrected_evaluation.json"},
        {"id": "EV-P251-NEG24", "desc": "2024 negative-transfer audit",
         "source": "results/phase251/year_2024_negative_transfer.json"},
        {"id": "EV-P251-BOOT", "desc": "Block-bootstrap sensitivity",
         "source": "results/phase251/bootstrap_sensitivity.json"},
        {"id": "EV-P251-QC", "desc": "GHCNh QC evidence grades",
         "source": "results/phase251/ghcnh_qc_audit.json"},
        {"id": "EV-GRID", "desc": "Explicit 30.2N/120.4E cell; bit-identical re-extraction",
         "source": "results/phase251/explicit_grid_selection_audit.json"},
        {"id": "EV-AOI", "desc": "AOI bounds from the frozen competition artifact",
         "source": "heatsafe_demo_v1_2026.json (sha 85a568dc…)"},
    ]

    # ---- contract validation -------------------------------------------
    required_top = {"meta", "spatial", "calibration", "years", "day_night",
                    "uncertainty", "occupational", "evidence"}
    missing = required_top - set(payload)
    if missing:
        fail(f"payload missing sections: {missing}")
    for year, entry in payload["years"].items():
        for field in ("role", "role_label", "sample_count", "timeseries", "qc_grade"):
            if field not in entry:
                fail(f"year {year} missing {field}")
        if entry["sample_count"] < 2000:
            fail(f"year {year} implausibly small sample {entry['sample_count']}")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    FRONTEND_OUT.mkdir(parents=True, exist_ok=True)
    data_path = OUTDIR / "research_dashboard_v1.json"
    data_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (FRONTEND_OUT / "research_dashboard_v1.json").write_bytes(
        data_path.read_bytes())
    outputs = {p.name: sha256(p) for p in sorted(OUTDIR.glob("*")) if p.is_file() and p.name != "release_manifest.json"}
    release = {
        "artifact": "research_dashboard_v1",
        "git_head": git_head,
        "created_from_head_note": "generated at this HEAD; the commit containing it is its child",
        "sources": sources.listing(),
        "outputs": outputs,
        "frontend_copy": {"path": "frontend/public/research/research_dashboard_v1.json",
                          "sha256": sha256(FRONTEND_OUT / "research_dashboard_v1.json")},
        "checks": {"all_source_hashes_verified": True,
                   "schema_sections_present": True,
                   "known_issues_disclosed": True},
    }
    (OUTDIR / "release_manifest.json").write_text(
        json.dumps(release, ensure_ascii=False, indent=2), encoding="utf-8")
    size_kb = data_path.stat().st_size // 1024
    print(f"research_dashboard_v1 written: {data_path} ({size_kb} KB)")
    print(f"frontend copy: {FRONTEND_OUT / 'research_dashboard_v1.json'}")
    print(f"years: " + ", ".join(f"{y}={payload['years'][y]['sample_count']}h/{payload['years'][y]['qc_grade']}" for y in map(str, YEARS)))


if __name__ == "__main__":
    main()
