"""Phase 2.4.1 P0-A — CDS request construction with programmatic guards.

Root cause being corrected (confirmed in source, scripts/phase22/
fetch_era5_2026_airport.py:18):

    "area": [30.30, 120.50, 30.15, 120.35]

Per the ECMWF CDS API convention area = [North, West, South, East], this
sets West=120.50 > East=120.35 — the E/W boundaries are swapped. The CDS
queue then returned an anomalous near-full longitude ring (3599 values),
which is why the "nearest grid point" selection in Phase 2.3.1 Exp2 /
Phase 2.4 operated on a corrupted extraction. The 2025 download
(fetch_era5_2025_window.py) used the correct order, so the two YEARS of
the Phase 2.4 experiment may have been collocated on DIFFERENT grid
points — this is exactly what the corrected re-download must resolve.

Guards implemented here (A1):
  North > South; West < East (explicit dateline exception); lat/lon in
  legal ranges; box proximity to an expected region; and a structural
  ban on accidental near-global longitude spans.
Window splitting (A2):
  month/day lists are NEVER crossed; each calendar month gets its own
  request with only that month's real days (fixes the 07/08 ×
  [27..31,01] cartesian product that silently downloaded 12 days).
"""
from __future__ import annotations

import datetime as dt
from typing import Iterable, Optional

LAT_MIN, LAT_MAX = -90.0, 90.0
# CDS accepts either [-180, 180] or [0, 360]; we normalize to [-180, 180].
LON_MIN, LON_MAX = -180.0, 180.0
# A legitimate regional request is far below this span; CDS's anomalous
# 3599-longitude return (~full globe) would be rejected outright.
MAX_LONGITUDE_SPAN_DEG = 30.0


class CdsAreaError(ValueError):
    """Raised when an area/window request violates the CDS contract."""


def normalize_lon(lon: float) -> float:
    """Normalize any CDS longitude convention (−180..180, 0..360, or
    negative-convention values beyond −180) into [-180, 180)."""
    value = float(lon)
    while value < LON_MIN:
        value += 360.0
    while value >= LON_MAX:
        value -= 360.0
    return value


def validate_area(
    area: Iterable[float],
    expect: Optional[dict] = None,
    proximity_tol_deg: float = 2.0,
) -> dict:
    """Validate a CDS `area` = [North, West, South, East].

    expect: optional {"lat": .., "lon": ..} reference point (station/AOI);
    every corner must lie within proximity_tol_deg of it, so a typo'd or
    swapped box can never be submitted silently.

    Returns the validated box dict; raises CdsAreaError otherwise.
    """
    values = [float(v) for v in area]
    if len(values) != 4:
        raise CdsAreaError(f"area must have exactly 4 values [N, W, S, E], got {values}")
    north, west, south, east = values
    for name, lat in (("north", north), ("south", south)):
        if not LAT_MIN <= lat <= LAT_MAX:
            raise CdsAreaError(f"{name} latitude {lat} outside [{LAT_MIN}, {LAT_MAX}]")
    if north <= south:
        raise CdsAreaError(
            f"North ({north}) must be strictly greater than South ({south}) — "
            "got a degenerate or inverted latitude span"
        )
    w_norm, e_norm = normalize_lon(west), normalize_lon(east)
    crosses_dateline = w_norm > e_norm
    if crosses_dateline:
        # legal only as an EXPLICIT near-antimeridian box, never for Hangzhou
        if not (w_norm > 170.0 and e_norm < -170.0):
            raise CdsAreaError(
                f"West ({west}) > East ({east}): E/W boundaries appear SWAPPED. "
                "CDS area order is [North, West, South, East]; only an explicit "
                "antimeridian box may have West > East after normalization "
                f"(got W={w_norm}, E={e_norm})"
            )
    else:
        span = e_norm - w_norm
        if span > MAX_LONGITUDE_SPAN_DEG:
            raise CdsAreaError(
                f"longitude span {span:.2f}° exceeds the regional-request guard "
                f"({MAX_LONGITUDE_SPAN_DEG}°) — refusing an accidental near-global ring"
            )
        if span <= 0:
            raise CdsAreaError(f"degenerate longitude span ({span})")
    box = {"north": north, "west": w_norm, "south": south, "east": e_norm,
           "crosses_dateline": crosses_dateline}
    if expect is not None:
        ref_lat, ref_lon = float(expect["lat"]), normalize_lon(float(expect["lon"]))
        corners = [(north, w_norm), (north, e_norm), (south, w_norm), (south, e_norm)]
        for clat, clon in corners:
            if abs(clat - ref_lat) > proximity_tol_deg or abs(clon - ref_lon) > proximity_tol_deg:
                raise CdsAreaError(
                    f"corner ({clat}, {clon}) is farther than {proximity_tol_deg}° from the "
                    f"expected reference ({ref_lat}, {ref_lon}) — wrong box for this target"
                )
    return box


def split_window_requests(start: dt.date, end: dt.date) -> list[dict]:
    """Split [start, end] into per-(year, month) day lists.

    Guarantees: each request's day list contains ONLY days belonging to
    that (year, month) — the cartesian month×day bug (month=["07","08"] ×
    day=["27","28","29","30","31","01"] → 12 phantom dates) is structurally
    impossible here.
    """
    if end < start:
        raise CdsAreaError(f"window end {end} before start {start}")
    buckets: dict[tuple[int, int], list[int]] = {}
    cursor = start
    while cursor <= end:
        buckets.setdefault((cursor.year, cursor.month), []).append(cursor.day)
        cursor += dt.timedelta(days=1)
    return [
        {"year": year, "month": month, "days": days, "n_days": len(days)}
        for (year, month), days in buckets.items()
    ]


def hourly_targets(start: dt.datetime, end: dt.datetime) -> list[dt.datetime]:
    """Inclusive hourly UTC axis [start, end] — the requested window must
    map 1:1 onto this axis (144 values for 2026-07-27T00:00Z..08-01T23:00Z)."""
    if end < start:
        raise CdsAreaError("window end before start")
    axis, cursor = [], start
    while cursor <= end:
        axis.append(cursor)
        cursor += dt.timedelta(hours=1)
    return axis


# Frozen experiment windows (Phase 2.3.1/2.4 protocol, unchanged).
STATION = {"lat": 30.228333, "lon": 120.431667, "name": "XIAOSHAN (GHCNh CHI0000ZSHC)"}
EXPECTED_BOX_CENTER = {"lat": 30.225, "lon": 120.425}
WINDOW_2025 = (dt.date(2025, 7, 27), dt.date(2025, 8, 1))
WINDOW_2026 = (dt.date(2026, 7, 27), dt.date(2026, 8, 1))
# The corrected airport box: same corners as before, E/W in the right slots.
CORRECT_AREA = [30.30, 120.35, 30.15, 120.50]  # [N, W, S, E]


def build_year_requests(year_window: tuple[dt.date, dt.date]) -> list[dict]:
    """Validated, split CDS request fragments for one experiment year."""
    start, end = year_window
    for _piece in (  # every fragment is validated with the same guards
        {"area": CORRECT_AREA, "expect": EXPECTED_BOX_CENTER},
    ):
        validate_area(_piece["area"], expect=_piece["expect"])
    return split_window_requests(start, end)
