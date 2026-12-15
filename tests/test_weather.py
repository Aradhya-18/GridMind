"""Offline checks on a small CSV fixture and, when present, the collected files."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("weather", ROOT / "scripts/02_download_weather.py")
weather = module_from_spec(spec)
spec.loader.exec_module(weather)

# Deliberately incomplete test fixture, used only to exercise the reader.
EXAMPLE = """latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation
27.0,75.75,431,19800,Asia/Kolkata,IST

time,temperature_2m_max (°C),temperature_2m_min (°C),temperature_2m_mean (°C),relative_humidity_2m_mean (%),precipitation_sum (mm),shortwave_radiation_sum (MJ/m²)
2013-01-01,20,10,15,,0,12
"""


def test_blank_and_zero_are_distinct():
    frame = weather.parse_city(EXAMPLE.encode(), "jaipur", pd.date_range("2013-01-01", periods=1))
    assert pd.isna(frame.iloc[0]["jaipur_relative_humidity_mean_pct"])
    assert frame.iloc[0]["jaipur_precipitation_sum_mm"] == 0


@pytest.mark.parametrize(("old", "new"), [("2013-01-01", "2013-01-02"), ("(mm)", "(inch)"),
                                          ("Asia/Kolkata", "UTC"), ("75.75", "73.00")])
def test_invalid_cache_rejected(old, new):
    with pytest.raises(ValueError):
        weather.parse_city(EXAMPLE.replace(old, new).encode(), "jaipur",
                           pd.date_range("2013-01-01", periods=1))


def test_retries_are_bounded():
    with patch.object(weather, "urlopen", side_effect=URLError("offline")) as calls:
        with patch.object(weather.time, "sleep") as waits, pytest.raises(URLError):
            weather.download("https://example.invalid", 33)
        assert calls.call_count == 3
        assert waits.call_count == 2


def test_rate_limit_stops_requests():
    error = HTTPError("test", 429, "rate limit", {}, None)
    with patch.object(weather, "urlopen", side_effect=error) as calls, pytest.raises(RuntimeError):
        weather.download("https://example.invalid", 33)
    assert calls.call_count == 1


def test_saved_values_match_archive_and_electricity_calendar():
    path = ROOT / "data/processed/weather_combined.csv"
    if not path.exists():
        pytest.skip("Run the collector to check downloaded data")
    saved = pd.read_csv(path, parse_dates=["date"], index_col="date")
    electricity = pd.read_csv(ROOT / "data/processed/electricity_clean.csv", parse_dates=["date"])
    assert saved.index.equals(pd.DatetimeIndex(electricity.date))
    assert saved.index.is_unique and saved.index.is_monotonic_increasing
    assert len(saved.columns) == 36
    for city in weather.CITIES:
        raw, _ = weather.request_details(city, saved.index)
        expected = weather.parse_city(raw.read_bytes(), city, saved.index)
        pd.testing.assert_frame_equal(saved[expected.columns], expected, check_names=False)
        humidity = saved[f"{city}_relative_humidity_mean_pct"].dropna()
        assert humidity.between(0, 100).all()
        assert (saved[f"{city}_precipitation_sum_mm"].dropna() >= 0).all()
        assert (saved[f"{city}_shortwave_radiation_sum_mj_m2"].dropna() >= 0).all()
        for low, high in (("min", "mean"), ("mean", "max")):
            assert not (saved[f"{city}_temp_{low}_c"] > saved[f"{city}_temp_{high}_c"]).any()
