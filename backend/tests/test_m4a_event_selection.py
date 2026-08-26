from datetime import UTC, datetime

import numpy as np
import pandas as pd

from app.models.landsat import SceneCandidate
from app.tools.era5.climatology import (
    month_hour_p90,
    month_hour_statistics,
    month_same_hour,
)
from app.tools.era5.persistence import evaluate_month_hour_persistence
from app.tools.era5.temperature import nearest_hour
from app.tools.event_selection import candidate_qa_rejection, rank_eligible_events


def _scene(
    scene_id: str,
    *,
    valid: float = 0.9,
    cloud: float = 10,
    day: int = 1,
    st: bool = True,
) -> SceneCandidate:
    return SceneCandidate(
        scene_id=scene_id,
        product_id=scene_id,
        platform="landsat-9",
        acquisition_datetime=datetime(2026, 7, day, 2, 31, tzinfo=UTC),
        scene_cloud_cover=cloud,
        pilot_valid_fraction=valid,
        st_asset_available=st,
        qa_asset_available=True,
        st_asset_key="lwir11" if st else None,
        qa_asset_key="qa_pixel",
    )


def _event(
    scene_id: str,
    severity: float,
    *,
    valid: float = 0.9,
    cloud: float = 10,
    offset: float = 29,
    date: str = "2026-07-01T02:31:00+00:00",
) -> dict:
    return {
        "eligible": True,
        "scene_id": scene_id,
        "temporal_severity_score": severity,
        "pilot_valid_fraction": valid,
        "scene_cloud_cover": cloud,
        "time_offset_minutes": offset,
        "landsat_acquisition_time": date,
    }


def test_month_hour_baseline_selection() -> None:
    index = pd.date_range("1991-05-31", "1991-09-01", freq="h", inclusive="left")
    series = pd.Series(index.month * 100 + index.hour, index=index)
    selected = month_same_hour(series, 6, 3)
    assert set(selected.index.month) == {6}
    assert set(selected.index.hour) == {3}
    assert set(selected) == {603}


def test_june_candidate_uses_june_baseline() -> None:
    index = pd.date_range("1991-06-01", "1991-08-01", freq="h", inclusive="left")
    series = pd.Series(index.month.astype(float), index=index)
    assert month_hour_statistics(series, 6, 3)["historical_median_c"] == 6


def test_august_candidate_uses_august_baseline() -> None:
    index = pd.date_range("1991-07-01", "1991-09-01", freq="h", inclusive="left")
    series = pd.Series(index.month.astype(float), index=index)
    assert month_hour_statistics(series, 8, 3)["historical_median_c"] == 8


def test_month_hour_p90_table_has_72_independent_thresholds() -> None:
    index = pd.date_range("1991-06-01", "1991-09-01", freq="h", inclusive="left")
    series = pd.Series(index.month * 100 + index.hour, index=index)
    thresholds = month_hour_p90(series)
    assert len(thresholds) == 72
    assert thresholds[(6, 3)]["temperature_p90_c"] == 603
    assert thresholds[(8, 23)]["temperature_p90_c"] == 823


def test_cross_month_persistence_thresholds() -> None:
    reference = pd.Timestamp("2026-07-01T01:00:00Z")
    index = pd.date_range(end=reference, periods=72, freq="h")
    temperatures = pd.Series(10.0, index=index)
    thresholds = {
        (month, hour): (5.0 if month == 6 else 15.0)
        for month in (6, 7)
        for hour in range(24)
    }
    result = evaluate_month_hour_persistence(temperatures, reference, thresholds)
    assert result["hot_hours_last_72h"] == 70
    assert result["consecutive_hot_hours_at_reference"] == 0
    assert result["max_consecutive_hot_hours_last_72h"] == 70


def test_candidate_nearest_era5_hour() -> None:
    acquisition = datetime(2026, 7, 1, 2, 31, 22, tzinfo=UTC)
    assert nearest_hour(acquisition) == datetime(2026, 7, 1, 3, tzinfo=UTC)


def test_event_candidate_qa_gate() -> None:
    assert candidate_qa_rejection(_scene("valid", valid=0.8)) is None
    assert candidate_qa_rejection(_scene("cloudy", valid=0.799)) == (
        "PILOT_VALID_FRACTION_BELOW_0.80"
    )


def test_event_candidate_missing_st_rejected() -> None:
    assert candidate_qa_rejection(_scene("missing", st=False)) == "MISSING_ST_ASSET"


def test_event_selection_max_temporal_severity() -> None:
    ranked = rank_eligible_events([_event("low", 0.5), _event("high", 0.8)])
    assert ranked[0]["scene_id"] == "high"


def test_event_selection_tiebreak_quality() -> None:
    ranked = rank_eligible_events(
        [_event("lower-quality", 0.8, valid=0.81), _event("higher-quality", 0.8, valid=0.95)]
    )
    assert ranked[0]["scene_id"] == "higher-quality"


def test_event_selection_is_independent_of_population_and_keeps_top5() -> None:
    events = [_event(f"scene-{index}", index / 10) for index in range(7)]
    baseline = [event["scene_id"] for event in rank_eligible_events(events)]
    for index, event in enumerate(events):
        event["population"] = 1_000_000 - index
        event["risk_score"] = index
    reranked = rank_eligible_events(events)
    assert [event["scene_id"] for event in reranked] == baseline
    assert len(reranked[:5]) == 5
