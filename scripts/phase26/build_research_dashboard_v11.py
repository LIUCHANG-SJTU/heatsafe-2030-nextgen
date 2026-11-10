#!/usr/bin/env python3
"""Phase 2.6.1 — research_dashboard_v1.1 data artifact.

Revision of research_dashboard_v1 (a932993) fixing the source-provenance
and model-coverage defects found in external review:

  P0-A  Sources are now CHECKED against a trusted baseline, not merely
        recorded. Baseline: the committed seasonal_v1 dataset_manifest,
        the committed research_dashboard_v1 release_manifest, and the
        frozen competition artifact (full SHA, prefix asserted). Statuses:
        VERIFIED / KNOWN_MISMATCH (validation_report.json, disclosed) /
        HASH_RECORDED_ONLY (no trusted expectation exists). Any other
        mismatch aborts the build. SHA and parsing consume the SAME bytes.
  P0-B  meta.sources is built AFTER every load, so the four pairs_*.csv
        files appear in the frontend evidence chain (18 sources).
  P0-E  Model C (diurnal harmonic) is added for 2025/2026 by DETERMINISTIC
        recomputation with coefficients fitted on the 2023 training year
        only (closed-form least squares — no test-year fitting). 2023
        carries honest in-sample descriptive metrics; 2024 keeps its
        committed selection-year A/B/C.
  Task I  New artifact research_dashboard_v1.1 in its own directory; the
        committed v1 artifact is left untouched.

Writes ONLY to data_derived/research_dashboard_v1_1/ and
frontend/public/research/research_dashboard_v1_1.json.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys  # subprocess imported above for git_show_json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESEARCH = REPO / "research" / "occupational_heat"
DATASET = RESEARCH / "data_derived" / "seasonal_v1"
P25 = RESEARCH / "results" / "phase25"
P251 = RESEARCH / "results" / "phase251"
OLD_ARTIFACT = RESEARCH / "data_derived" / "research_dashboard_v1"
OUTDIR = RESEARCH / "data_derived" / "research_dashboard_v1_1"
FRONTEND_OUT = REPO / "frontend" / "public" / "research"
FROZEN = Path("/home/liuchang/Projects/heatsafe-2030/data/processed/analysis/heatsafe_demo_v1_2026.json")
FROZEN_GEO = FROZEN.with_suffix(".geojson")
YEARS = (2023, 2024, 2025, 2026)
ROLES = {
    2023: "training",
    2024: "model_selection_validation",
    2025: "retrospective_test",
    2026: "retrospective_test_partial_window_previously_used",
}
VERSION = "research_dashboard_v1.1"
FROZEN_PREFIX = "85a568dc"

sys.path.insert(0, str(RESEARCH.parent))
from occupational_heat.correlation import pearson_r  # noqa: E402  (pure python, tested vs scipy)


def fail(message: str) -> None:
    print(f"BUILD BLOCKED: {message}", file=sys.stderr)
    sys.exit(6)


def git_show_json(commit: str, path: str):
    """Read a JSON blob from an immutable commit. Refuses the working tree."""
    result = subprocess.run(
        ["git", "-C", str(REPO), "show", f"{commit}:{path}"],
        capture_output=True,
    )
    if result.returncode != 0:
        fail(f"git show {commit}:{path} failed — baseline commit/path unverifiable: {result.stderr.decode()[:200]}")
    try:
        return json.loads(result.stdout.decode("utf-8"))
    except json.JSONDecodeError as error:
        fail(f"git show {commit}:{path} is not valid JSON: {error}")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Sources:
    """Register, verify and list every consumed file.

    Files are read ONCE; the SHA is computed from exactly the bytes that
    are parsed, eliminating TOCTOU between hashing and reading.
    """

    def __init__(self) -> None:
        self._entries: dict[str, dict] = {}
        self._expected: dict[str, str] = {}

    def load_expected_baseline(self) -> None:
        """Trusted expectations pinned to IMMUTABLE git objects.

        Baselines are read with `git show <commit>:<path>` — never from the
        working tree — so a source file and its manifest being edited
        together cannot launder a change. Keys are repo-relative paths,
        never basenames (two files may share a name).
        """
        # seasonal_v1 manifest as committed in the Phase 2.5 commit
        pinned = git_show_json("fe18dcb", "research/occupational_heat/data_derived/seasonal_v1/dataset_manifest.json")
        section_dirs = {
            "inputs": "research/occupational_heat/data/external/ghcnh_multirun",
            "era5_raw": "research/occupational_heat/data_derived/seasonal_v1/raw_era5",
            "outputs": "research/occupational_heat/data_derived/seasonal_v1",
        }
        for section, sha_map in ((s, pinned.get(s, {})) for s in section_dirs):
            for name, sha in sha_map.items():
                self._expected[f"{section_dirs[section]}/{name}"] = sha
        # v1 release manifest as committed in the Phase 2.6 commit
        v1 = git_show_json("a932993", "research/occupational_heat/data_derived/research_dashboard_v1/release_manifest.json")
        for rel, entry in v1.get("sources", {}).items():
            self._expected[rel] = entry["sha256"]
        # the frozen artifact's FULL sha (64 hex), pinned by constant
        self._expected[str(FROZEN)] = (
            "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da"
        )

    def read_json(self, path: Path, role: str, evidence_refs: list[str]):
        data = path.read_bytes()
        digest = sha_bytes(data)
        self._register(path, role, digest, evidence_refs)
        return json.loads(data.decode("utf-8"))

    def read_csv_rows(self, path: Path, role: str, evidence_refs: list[str]) -> list[dict]:
        data = path.read_bytes()
        digest = sha_bytes(data)
        self._register(path, role, digest, evidence_refs)
        import csv
        import io

        return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))

    def _register(self, path: Path, role: str, digest: str, evidence_refs: list[str]) -> None:
        try:
            key = str(path.relative_to(REPO))
        except ValueError:
            key = str(path)  # external file (e.g. the frozen artifact in the original repo)
        rel_key = key if key.startswith("/") else key
        expected = self._expected.get(rel_key)
        if expected is None:
            status = "HASH_RECORDED_ONLY"
        elif digest == expected:
            status = "VERIFIED"
        elif path.name == "validation_report.json":
            # disclosed known mismatch from Phase 2.5.1 — never silent
            status = "KNOWN_MISMATCH"
        else:
            fail(f"source {key} sha {digest[:12]} != trusted baseline {expected[:12]} (refusing to overwrite the expectation)")
        if key in self._entries and self._entries[key]["sha256"] != digest:
            fail(f"source {key} registered twice with different content")
        self._entries[key] = {
            "source_path": key,
            "source_role": role,
            "sha256": digest,
            "verification_status": status,
            "evidence_refs": evidence_refs,
        }

    def register_read_only(self, path: Path, role: str, evidence_refs: list[str]) -> str:
        data = path.read_bytes()
        digest = sha_bytes(data)
        self._register(path, role, digest, evidence_refs)
        return digest

    def listing(self) -> dict:
        return dict(sorted(self._entries.items()))


# ---- model C: closed-form harmonic least squares on the TRAIN year ----

def fit_harmonic(rows: list[dict]) -> tuple[float, float, float]:
    """Return (a0, a_sin, a_cos) via 3x3 normal equations on 2023 residuals.

    Deterministic and identical to Phase 2.5's lstsq fit (same design
    matrix [1, sin(2πh/24), cos(2πh/24)], same training-year-only data);
    verified against the committed select-year C metric in tests.
    """
    n = len(rows)
    s_x = s_sin = s_cos = 0.0
    s_sin2 = s_cos2 = s_sincos = 0.0
    s_y = s_ysin = s_ycos = 0.0
    for row in rows:
        hour = datetime.fromisoformat(row["era5_valid_time_utc"].replace("Z", "+00:00")).hour
        resid = float(row["station_temperature_c"]) - float(row["era5_temperature_c"])
        sin_h = math.sin(2 * math.pi * hour / 24)
        cos_h = math.cos(2 * math.pi * hour / 24)
        s_x += 1.0; s_sin += sin_h; s_cos += cos_h
        s_sin2 += sin_h * sin_h; s_cos2 += cos_h * cos_h; s_sincos += sin_h * cos_h
        s_y += resid; s_ysin += resid * sin_h; s_ycos += resid * cos_h
    matrix = [[n, s_sin, s_cos], [s_sin, s_sin2, s_sincos], [s_cos, s_sincos, s_cos2]]
    rhs = [s_y, s_ysin, s_ycos]
    # Cramer's rule for the fixed 3x3 system
    def det3(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    d = det3(matrix)
    if abs(d) < 1e-9:
        fail("harmonic design matrix singular")
    coef = []
    for col in range(3):
        m = [row[:] for row in matrix]
        for r in range(3):
            m[r][col] = rhs[r]
        coef.append(det3(m) / d)
    return coef[0], coef[1], coef[2]


def predict_c(rows: list[dict], coef: tuple[float, float, float]) -> list[float]:
    out = []
    for row in rows:
        hour = datetime.fromisoformat(row["era5_valid_time_utc"].replace("Z", "+00:00")).hour
        era5 = float(row["era5_temperature_c"])
        out.append(era5 + coef[0] + coef[1] * math.sin(2 * math.pi * hour / 24) + coef[2] * math.cos(2 * math.pi * hour / 24))
    return out


def metrics_block(obs: list[float], pred: list[float]) -> dict:
    if len(obs) != len(pred) or not obs:
        fail("metrics: length mismatch or empty")
    resid = [o - p for o, p in zip(obs, pred)]
    mae = sum(abs(r) for r in resid) / len(resid)
    rmse = math.sqrt(sum(r * r for r in resid) / len(resid))
    mbe = sum(resid) / len(resid)
    r = pearson_r(obs, pred)
    return {
        "n_hours": len(obs),
        "mae_c": round(mae, 4),
        "rmse_c": round(rmse, 4),
        "mbe_c": round(mbe, 4),
        "pearson_r": round(r, 4) if r is not None else None,
    }


# ---- payload helpers --------------------------------------------------

def series_from_pairs(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        dt = datetime.fromisoformat(row["era5_valid_time_utc"].replace("Z", "+00:00")).replace(tzinfo=timezone.utc)
        out.append({"t": int(dt.timestamp()), "s": round(float(row["station_temperature_c"]), 2),
                    "e": round(float(row["era5_temperature_c"]), 2)})
    return out


def daily_mae(rows: list[dict], bias: float) -> list[dict]:
    by_date: dict[str, list[float]] = {}
    for row in rows:
        by_date.setdefault(row["local_date"], []).append(
            float(row["station_temperature_c"]) - float(row["era5_temperature_c"]))
    return [{"date": d, "mae_raw": round(sum(abs(x) for x in r) / len(r), 4),
             "mae_cal": round(sum(abs(x - bias) for x in r) / len(r), 4), "n": len(r)}
            for d, r in sorted(by_date.items())]


def aoi_bounds() -> dict:
    if not FROZEN_GEO.exists():
        fail(f"frozen grid geometry missing: {FROZEN_GEO}")
    data = json.loads(FROZEN_GEO.read_text(encoding="utf-8"))
    lats, lons, found = [], [], 0
    for feature in data.get("features", []):
        geom = feature.get("geometry", {})
        if geom.get("type") == "Polygon":
            for ring in geom["coordinates"]:
                for lon, lat in ring:
                    lats.append(float(lat)); lons.append(float(lon))
            found += 1
    if found < 300:
        fail(f"only {found} grid polygons found; refusing to guess AOI")
    return {"south": round(min(lats), 5), "north": round(max(lats), 5),
            "west": round(min(lons), 5), "east": round(max(lons), 5),
            "grid_polys_read": found,
            "source": "heatsafe_demo_v1_2026.geojson (companion of the frozen artifact)"}


def main() -> None:
    sources = Sources()
    sources.load_expected_baseline()

    # frozen artifact: full SHA must match the audited prefix
    frozen_sha = sources.register_read_only(
        FROZEN, "frozen_competition_artifact", ["EV-AOI"])
    if not frozen_sha.startswith(FROZEN_PREFIX):
        fail(f"frozen artifact sha {frozen_sha[:12]} does not start with {FROZEN_PREFIX}")

    pairs_geo_ref = sources.register_read_only(
        FROZEN_GEO, "frozen_aoi_geometry", ["EV-AOI"])

    dataset_manifest = sources.read_json(
        DATASET / "dataset_manifest.json", "dataset_manifest", ["EV-SEASONAL-V1"])
    old_release = sources.read_json(
        OLD_ARTIFACT / "release_manifest.json", "prior_release_manifest", ["EV-SEASONAL-V1"])

    # ---- pairs FIRST (P0-B: they must appear in meta.sources) ----------
    pair_rows = {}
    for year in YEARS:
        pair_rows[year] = sources.read_csv_rows(
            DATASET / f"pairs_{year}.csv", "frozen_pairs", ["EV-SEASONAL-V1"])

    evaluation = sources.read_json(P25 / "cross_year_evaluation.json", "phase25_evaluation", ["EV-P25-EVAL"])
    selection = sources.read_json(P25 / "model_selection.json", "phase25_model_selection", ["EV-P25-EVAL"])
    tz = sources.read_json(P251 / "timezone_corrected_evaluation.json", "phase251_timezone", ["EV-P251-TZ"])
    exposure_eval = sources.read_json(P251 / "strict_nonexposed_evaluation.json", "phase251_exposure", ["EV-P25-EVAL"])
    neg24 = sources.read_json(P251 / "year_2024_negative_transfer.json", "phase251_negative_transfer", ["EV-P251-NEG24"])
    boots = sources.read_json(P251 / "bootstrap_sensitivity.json", "phase251_bootstrap", ["EV-P251-BOOT"])
    bias_dist = sources.read_json(P251 / "bias_distribution_by_year.json", "phase251_bias_distribution", ["EV-P251-NEG24"])
    qc = sources.read_json(P251 / "ghcnh_qc_audit.json", "phase251_qc", ["EV-P251-QC"])
    occ = sources.read_json(P25 / "occupational_exposure_windows.json", "phase25_occupational", ["EV-EXPOSURE"])
    manifest_audit = sources.read_json(P251 / "manifest_integrity_audit.json", "phase251_manifest_audit", ["EV-SEASONAL-V1"])
    # registered explicitly so its KNOWN_MISMATCH status is visible in the
    # published sources (Phase 2.5.1 audit: manifest hash ≠ disk hash)
    sources.read_json(DATASET / "validation_report.json", "seasonal_v1_validation_report", ["EV-SEASONAL-V1"])

    git_head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()

    # ---- calibration ---------------------------------------------------
    train_rows = pair_rows[2023]
    bias = sum(float(r["station_temperature_c"]) - float(r["era5_temperature_c"]) for r in train_rows) / len(train_rows)
    if abs(bias - 1.2475) > 0.001:
        fail(f"2023 bias drifted: {bias:.4f}")
    harmonic = fit_harmonic(train_rows)

    # ---- per-year payload ----------------------------------------------
    years_out: dict = {}
    for year in YEARS:
        rows = pair_rows[year]
        obs = [float(r["station_temperature_c"]) for r in rows]
        era5 = [float(r["era5_temperature_c"]) for r in rows]
        entry: dict = {
            "role": ROLES[year],
            "role_label": {
                2023: "Training (2023)",
                2024: "Model Selection / Validation (2024)",
                2025: "Retrospective Test (2025)",
                2026: "Retrospective Test (2026) — the Jul 27–Aug 1 window was previously used in research development",
            }[year],
            "sample_count": len(rows),
            "local_dates": len({r["local_date"] for r in rows}),
            "timeseries": series_from_pairs(rows),
            "daily_mae": daily_mae(rows, bias),
            "qc_grade": next((y["evidence_grade"] for y in qc["years"] if y["year"] == year), "UNKNOWN"),
            "bias_mean_c": bias_dist[str(year)]["mean_c"],
        }
        # A and B on this year's own pairs (descriptive for 2023/2024,
        # held-out for 2025/2026); C uses TRAIN-ONLY coefficients everywhere.
        pred_a = era5
        pred_b = [e + bias for e in era5]
        pred_c = predict_c(rows, harmonic)
        if year == 2023:
            entry["metrics"] = {"in_sample_training_descriptive": {
                "A": metrics_block(obs, pred_a),
                "B": metrics_block(obs, pred_b),
                "C": metrics_block(obs, pred_c),
            }}
            entry["note"] = "In-sample training year: descriptive only, no held-out claim. Model parameters (bias, harmonic) come from this year."
        elif year == 2024:
            entry["metrics"] = {"selection_year_committed": selection["metrics"]}
            entry["metrics"]["C_from_train_coefficients"] = metrics_block(obs, pred_c)
            entry["chosen_model"] = selection["chosen_model"]
            entry["failure"] = neg24
        else:
            ev = evaluation["years"][str(year)]
            committed = {
                subset: {"A": dict(m["A"]), "B": dict(m[evaluation["chosen_model"]])}
                for subset, m in ev.items() if isinstance(m, dict) and "A" in m
            }
            committed["full_summer"]["C"] = metrics_block(obs, pred_c)
            entry["metrics"] = committed
            entry["chosen_model"] = evaluation["chosen_model"]
            entry["bootstrap"] = {k: v for k, v in boots["blocks"].items() if k.startswith(str(year))}
            entry["exposure_variants"] = exposure_eval[str(year)]
        years_out[str(year)] = entry

    # guard: recomputed C must not beat B into implausibility on select year
    sel_c = years_out["2024"]["metrics"]["C_from_train_coefficients"]
    if sel_c["mae_c"] < 0.5:
        fail(f"2024 recomputed C MAE {sel_c['mae_c']} implausibly low — check coefficient fit")

    payload: dict = {
        "meta": {
            "research_version": VERSION,
            "schema_version": "2",
            "data_version": "seasonal_v1 (frozen) + phase25 + phase251",
            "code_commit": git_head,
            "method_version": "phase251",
            "git_head": git_head,
            "sources": sources.listing(),  # built AFTER every load (P0-B)
            "revisions": [
                {"phase": "2.6", "commit": "a932993", "artifact": "research_dashboard_v1",
                 "note": "superseded for provenance/chart-correctness reasons; file retained"},
                {"phase": "2.6.1", "artifact": VERSION,
                 "note": "sources verified against committed baselines (VERIFIED / KNOWN_MISMATCH / HASH_RECORDED_ONLY); four pairs CSVs in the evidence chain; model C recomputed from train-only coefficients; strict runtime contract."},
            ],
            "known_issues": [
                {"id": "seasonal_v1_manifest_mismatch",
                 "disclosure": "seasonal_v1 dataset_manifest.json records a hash for validation_report.json that does not match the file on disk (43/44 entries match). Audit: results/phase251/manifest_integrity_audit.json. Status KNOWN_MISMATCH in meta.sources — disclosed, not silently passed.",
                 "status": "disclosed_not_silent"},
                {"id": "qc_2026_unlabelled",
                 "disclosure": "All 2026 GHCNh temperature quality codes are empty (QC-UNLABELLED/UNVERIFIED); NOAA code semantics unverified (documentation 404).",
                 "status": "open"},
                {"id": "retrospective_not_blind",
                 "disclosure": "2025/2026 include six-day windows used during earlier development; evaluation is retrospective and time-separated, not a prospective blind test."},
                {"id": "model_c_recomputed",
                 "disclosure": "Phase 2.5 committed C only for the 2024 selection year. For 2025/2026, C is recomputed here from 2023-only harmonic coefficients (closed-form, deterministic). Not a refit on test years; C remains NOT AVAILABLE as a 'chosen' candidate.",
                 "status": "recomputed_disclosed"},
            ],
        },
        "calibration": {"bias_train_2023_c": round(bias, 4),
                        "harmonic_coefficients_train2023": [round(c, 5) for c in harmonic],
                        "applied_as": "era5_c + bias (constant); C = era5_c + a0 + a1*sin + a2*cos"},
        "spatial": {
            "station": {"id": "GHCNh CHI0000ZSHC", "name": "XIAOSHAN", "lat": 30.228333, "lon": 120.431667},
            "era5_grid": {"lat": 30.2, "lon": 120.4, "product": "ERA5-Land reanalysis-era5-land-timeseries"},
            "distance_km": 4.38,
            "aoi": aoi_bounds(),
            "limitation_flags": [
                "SITE_SPECIFIC: results apply to this station and its 4.38 km grid point only",
                "NOT_TRANSFERRED: urban Hangzhou / 315-grid H-E-V-A transfer is UNVERIFIED (no operational city station in GHCNh)",
                "SPATIAL_SCALE_MISMATCH: point station vs ~9 km reanalysis cell",
            ],
        },
        "years": years_out,
        "day_night": {
            "definition": "day = Asia/Shanghai 06:00-18:00, night = rest",
            "authoritative_version": "phase251",
            "phase25_utc_bug": "Phase 2.5 labelled UTC 06-18 as day (BJT 14:00-02:00); ~2/3 of hours mis-binned; its day/night numbers are withdrawn",
            "years": tz["years"],
        },
        "uncertainty": {
            "blocks": boots["blocks"],
            "train_resample_scored_on_2025": boots.get("train_resample_scored_on_2025"),
            "caveat": boots.get("caveat", ""),
            "method_limit": "moving-block bootstrap conditions on observed years; not a guarantee for future years; first/last local dates are partial (93 local dates over 92 UTC days)",
        },
        "occupational": {
            "windows_bjt": occ["windows_bjt"],
            "years": occ["years"],
            "restrictions": [
                "Research scenario only: hypothetical work-time windows, no worker-level exposure data",
                "No WBGT or any heat-stress index (wet-bulb/globe inputs unavailable)",
                "No health outcomes, no causal policy claims",
            ],
            "truth_source": occ.get("truth_source", "station observations"),
        },
        "evidence": [
            {"id": "EV-SEASONAL-V1", "desc": "Four-summer paired dataset (station × ERA5 cell)",
             "source": "data_derived/seasonal_v1/pairs_2023..2026.csv (registered in meta.sources)",
             "upstream_provenance": "per-file hashes recorded in data_derived/seasonal_v1/dataset_manifest.json (validation_report.json entry KNOWN_MISMATCH, disclosed)"},
            {"id": "EV-P25-EVAL", "desc": "Cross-year evaluation and model selection (A/B/C committed scope)",
             "source": "results/phase25/cross_year_evaluation.json, model_selection.json"},
            {"id": "EV-P251-TZ", "desc": "Beijing-time day/night correction",
             "source": "results/phase251/timezone_corrected_evaluation.json"},
            {"id": "EV-P251-NEG24", "desc": "2024 negative-transfer audit and yearly bias distribution",
             "source": "results/phase251/year_2024_negative_transfer.json, bias_distribution_by_year.json"},
            {"id": "EV-P251-BOOT", "desc": "Block-bootstrap sensitivity",
             "source": "results/phase251/bootstrap_sensitivity.json"},
            {"id": "EV-P251-QC", "desc": "GHCNh QC evidence grades",
             "source": "results/phase251/ghcnh_qc_audit.json"},
            {"id": "EV-GRID", "desc": "Explicit 30.2N/120.4E cell; bit-identical re-extraction",
             "source": "results/phase251/explicit_grid_selection_audit.json"},
            {"id": "EV-EXPOSURE", "desc": "Work-window occupational statistics",
             "source": "results/phase25/occupational_exposure_windows.json"},
            {"id": "EV-AOI", "desc": "AOI bounds from the frozen competition artifact geometry",
             "source": "heatsafe_demo_v1_2026.geojson"},
            {"id": "EV-C-RECOMPUTE", "desc": "Model C for 2025/2026 recomputed from 2023-only coefficients",
             "source": "this build (deterministic closed-form; fit guarded in tests)"},
        ],
    }

    # ---- contract validation before publishing -------------------------
    statuses = {e["verification_status"] for e in payload["meta"]["sources"].values()}
    if "HASH_RECORDED_ONLY" in statuses:
        n_only = sum(1 for e in payload["meta"]["sources"].values() if e["verification_status"] == "HASH_RECORDED_ONLY")
        payload["meta"]["known_issues"].append({
            "id": "hash_recorded_only_sources",
            "disclosure": f"{n_only} source file(s) have no trusted expected SHA in any committed baseline (e.g. the frozen geojson companion) — recorded, not VERIFIED.",
            "status": "open",
        })
    for year, entry in payload["years"].items():
        for field in ("role", "role_label", "sample_count", "timeseries", "qc_grade", "metrics"):
            if field not in entry:
                fail(f"year {year} missing {field}")
        if entry["sample_count"] != len(entry["timeseries"]):
            fail(f"year {year} sample_count/timeseries mismatch")
        ts = entry["timeseries"]
        if any(ts[i]["t"] >= ts[i + 1]["t"] for i in range(len(ts) - 1)):
            fail(f"year {year} timeseries not strictly increasing")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    FRONTEND_OUT.mkdir(parents=True, exist_ok=True)
    data_path = OUTDIR / "research_dashboard_v1_1.json"
    data_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (FRONTEND_OUT / "research_dashboard_v1_1.json").write_bytes(data_path.read_bytes())

    outputs = {
        p.name: sha_bytes(p.read_bytes()) for p in sorted(OUTDIR.glob("*")) if p.is_file() and p.name != "release_manifest.json"}
    release = {
        "artifact": VERSION,
        "schema_version": "2",
        "data_version": "seasonal_v1 (frozen) + phase25 + phase251",
        "code_commit": git_head,
        "git_head": git_head,
        "git_head_note": "generated at this HEAD; the commit containing the artifact is its child",
        "supersedes": {"artifact": "research_dashboard_v1", "commit": "a932993",
                       "retained_for_revision_tracking": True},
        "sources": sources.listing(),
        "verification_summary": {
            "VERIFIED": sum(1 for e in sources.listing().values() if e["verification_status"] == "VERIFIED"),
            "KNOWN_MISMATCH": sum(1 for e in sources.listing().values() if e["verification_status"] == "KNOWN_MISMATCH"),
            "HASH_RECORDED_ONLY": sum(1 for e in sources.listing().values() if e["verification_status"] == "HASH_RECORDED_ONLY"),
            "all_source_hashes_verified": None,  # intentionally absent: see verification_summary counts
        },
        "outputs": outputs,
        "frontend_copy": {"path": "frontend/public/research/research_dashboard_v1_1.json",
                          "sha256": sha_bytes((FRONTEND_OUT / "research_dashboard_v1_1.json").read_bytes())},
        "display_limits": ["RESEARCH ONLY", "historical analysis", "not real-time",
                           "site-specific validation", "not transferable to city-wide scores"],
    }
    (OUTDIR / "release_manifest.json").write_text(
        json.dumps(release, ensure_ascii=False, indent=2), encoding="utf-8")

    counts = release["verification_summary"]
    print(f"{VERSION} written: {data_path} ({data_path.stat().st_size // 1024} KB)")
    print(f"sources: {len(sources.listing())} = {counts['VERIFIED']} VERIFIED / "
          f"{counts['KNOWN_MISMATCH']} KNOWN_MISMATCH / {counts['HASH_RECORDED_ONLY']} RECORDED_ONLY")
    print(f"C 2025 full-summer MAE: {years_out['2025']['metrics']['full_summer']['C']['mae_c']} "
          f"(train-only coefficients {harmonic})")
    for year in YEARS:
        e = years_out[str(year)]
        print(f"{year}: {e['sample_count']}h {e['qc_grade']} metrics={list(e['metrics'].keys())}")


if __name__ == "__main__":
    main()
