from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT / "scripts/03_build_dataset.py"))
build = module["build"]
CITIES = module["CITIES"]


@pytest.fixture
def inputs():
    dates = pd.date_range("2020-01-25", periods=45)
    n = np.arange(len(dates))
    load = pd.DataFrame(dict(date=dates, peak_met_qc_mw=n + 200, peak_met_raw_mw=n + 100))
    weather = pd.DataFrame({"date": dates})
    for i, city in enumerate(CITIES):
        for col in ("temp_mean_c", "temp_min_c", "temp_max_c", "relative_humidity_mean_pct",
                    "precipitation_sum_mm"):
            weather[f"{city}_{col}"] = n + i
    return load, weather


def test_alignment_and_calendar(inputs):
    load, weather = inputs
    result = build(load.iloc[::-1], weather.iloc[::-1])
    assert result.index.equals(pd.DatetimeIndex(load.date))
    assert result.iloc[1].safe_is_fixed_national_holiday == 1
    assert result.iloc[1].safe_day_of_week == 6
    leap = result.loc["2020-02-29"]
    assert leap.safe_day_of_year == 60 and leap.safe_is_weekend == 1
    assert leap.safe_annual_cos == pytest.approx(np.cos(2 * np.pi * 59 / 366))
    row = result.iloc[23]
    assert row.retro_six_city_temp_mean_c == 25.5
    assert row.retro_six_city_temp_max_c == 28
    assert row.retro_cooling_degree_days_25c == 1
    assert row.safe_trend_days == 23


def test_calendar_lags_and_windows(inputs):
    row = build(*inputs).iloc[35]
    assert row.peak_load_mw == 235
    assert row.diagnostic_load_lag_1d_mw == 134
    for k in (2, 7, 14, 28):
        assert row[f"safe_load_lag_{k}d_mw"] == 135 - k
    for n in (7, 28):
        expected = np.arange(134 - n, 134)
        assert row[f"safe_load_mean_{n}d_mw"] == expected.mean()
        assert row[f"safe_load_std_{n}d_mw"] == pytest.approx(expected.std(ddof=1))


def test_missing_dates_and_measurements(inputs):
    load, weather = inputs
    weather.loc[20, "ajmer_temp_mean_c"] = np.nan
    result = build(load.drop(13), weather.drop(10))
    assert len(result) == len(load)
    assert pd.isna(result.iloc[13].peak_load_mw)
    assert pd.isna(result.iloc[20].safe_load_lag_7d_mw)
    assert pd.isna(result.iloc[15].safe_load_mean_7d_mw)
    assert pd.notna(result.iloc[22].safe_load_mean_7d_mw)
    assert result.filter(regex="^retro_").iloc[10].isna().all()
    assert pd.isna(result.iloc[20].retro_six_city_temp_mean_c)


def test_cutoff_invariance(inputs):
    load, weather = inputs
    before = build(load, weather)
    load.loc[34:, "peak_met_raw_mw"] += 50000  # D-1, D and later
    load["peak_met_qc_mw"] += 30000  # even historical QC may know the future
    weather.loc[:, weather.columns != "date"] = -50
    after = build(load, weather)
    pd.testing.assert_series_equal(before.filter(regex="^safe_").iloc[35],
                                   after.filter(regex="^safe_").iloc[35])
    assert before.iloc[35].diagnostic_load_lag_1d_mw != after.iloc[35].diagnostic_load_lag_1d_mw


def test_saved_dataset():
    data = ROOT / "data/processed"
    saved = pd.read_csv(data / "gridmind_dataset.csv", index_col="date")
    elec = pd.read_csv(data / "electricity_clean.csv", index_col="date")
    wx = pd.read_csv(data / "weather_combined.csv", index_col="date")
    assert saved.index.is_unique and saved.index.is_monotonic_increasing
    pd.testing.assert_series_equal(saved.peak_load_mw, elec.peak_met_qc_mw, check_names=False)
    for city in CITIES:
        for stat in ("max", "min", "mean"):
            field = f"{city}_temp_{stat}_c"
            pd.testing.assert_series_equal(saved[f"retro_{field}"], wx[field], check_names=False)
