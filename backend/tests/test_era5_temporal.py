from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest

from app.tools.era5.climatology import hourly_july_p90, july_same_hour
from app.tools.era5.humidity import relative_humidity_percent
from app.tools.era5.percentile import empirical_percentile
from app.tools.era5.persistence import evaluate_persistence
from app.tools.era5.temperature import kelvin_to_celsius, nearest_hour
from app.tools.era5.temporal_score import temporal_severity


def test_nearest_hour_rounds_half_hour_later() -> None:
    assert nearest_hour(datetime(2026, 7, 31, 2, 29, tzinfo=UTC)).hour == 2
    assert nearest_hour(datetime(2026, 7, 31, 2, 30, tzinfo=UTC)).hour == 3
    assert nearest_hour(datetime(2026, 7, 31, 2, 31, 22, tzinfo=UTC)).hour == 3


def test_kelvin_and_relative_humidity() -> None:
    assert kelvin_to_celsius(273.15).item() == pytest.approx(0)
    assert relative_humidity_percent(25, 25) == pytest.approx(100)
    assert relative_humidity_percent(30, 20) < 100


def test_july_same_hour_filter_and_24_thresholds() -> None:
    index = pd.date_range("1991-07-01", "1992-08-01", freq="h", inclusive="left")
    series = pd.Series(index.hour.astype(float), index=index)
    selected = july_same_hour(series, 3)
    assert set(selected.index.month) == {7}
    assert set(selected.index.hour) == {3}
    thresholds = hourly_july_p90(series)
    assert len(thresholds) == 24
    assert thresholds[3]["temperature_p90_c"] == pytest.approx(3)


def test_empirical_percentile_ties_and_bounds() -> None:
    reference = np.array([1, 2, 2, 4], dtype=float)
    assert empirical_percentile(0, reference) == 0
    assert empirical_percentile(2, reference) == pytest.approx(0.5)
    assert empirical_percentile(5, reference) == 1


def test_persistence_and_missing_hour_fail_closed() -> None:
    end = pd.Timestamp("2026-07-31T03:00:00Z")
    index = pd.date_range(end=end, periods=72, freq="h")
    values = np.zeros(72)
    values[-2:] = 2
    values[-5:-3] = 2
    series = pd.Series(values, index=index)
    result = evaluate_persistence(series, end, {hour: 1 for hour in range(24)})
    assert result["consecutive_hot_hours_at_reference"] == 2
    assert result["max_consecutive_hot_hours_last_72h"] == 2
    assert result["hot_hours_last_72h"] == 4
    assert evaluate_persistence(series.drop(index[10]), end, {h: 1 for h in range(24)}) == {
        "event_window_complete": False
    }


def test_temporal_severity_formula() -> None:
    persistence, severity = temporal_severity(0.8, 12)
    assert persistence == pytest.approx(0.5)
    assert severity == pytest.approx(0.71)
