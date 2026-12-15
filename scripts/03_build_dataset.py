"""Build one row per Rajasthan target date, with separate feature-set prefixes."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
CITIES = ("jaipur", "jodhpur", "kota", "bikaner", "udaipur", "ajmer")


def by_date(frame):
    dates = pd.to_datetime(frame["date"], format="%Y-%m-%d", errors="raise")
    if dates.isna().any() or dates.duplicated().any():
        raise ValueError("Each input needs one nonblank local date per row.")
    return frame.drop(columns="date").set_index(dates).sort_index()


def build(electricity, weather):
    electricity = by_date(electricity)
    dates = pd.date_range(electricity.index.min(), electricity.index.max(), name="date")
    electricity = electricity.reindex(dates)
    weather = by_date(weather).reindex(dates)
    raw = electricity["peak_met_raw_mw"]
    features = pd.DataFrame(index=dates)
    features["peak_load_mw"] = electricity["peak_met_qc_mw"]
    features["safe_day_of_week"] = dates.day_of_week
    features["safe_month"] = dates.month
    features["safe_day_of_year"] = dates.day_of_year
    features["safe_is_weekend"] = (dates.day_of_week >= 5).astype(int)
    features["safe_is_fixed_national_holiday"] = dates.strftime("%m-%d").isin(
        ["01-26", "08-15", "10-02"]).astype(int)
    angle = 2 * np.pi * (dates.day_of_year - 1) / np.where(dates.is_leap_year, 366, 365)
    features["safe_annual_sin"] = np.sin(angle)
    features["safe_annual_cos"] = np.cos(angle)
    features["safe_trend_days"] = (dates - dates[0]).days
    for lag in (2, 7, 14, 28):
        features[f"safe_load_lag_{lag}d_mw"] = raw.shift(lag)
    available = raw.shift(2)
    for days in (7, 28):
        window = available.rolling(days, min_periods=days)
        features[f"safe_load_mean_{days}d_mw"] = window.mean()
        features[f"safe_load_std_{days}d_mw"] = window.std(ddof=1)
    features["diagnostic_load_lag_1d_mw"] = raw.shift(1)

    for city in CITIES:
        for stat in ("max", "min", "mean"):
            col = f"{city}_temp_{stat}_c"
            features[f"retro_{col}"] = weather[col]

    def cities(field):
        return weather[[f"{city}_{field}" for city in CITIES]]

    means = cities("temp_mean_c")
    features["retro_six_city_temp_mean_c"] = means.mean(axis=1, skipna=False)
    features["retro_six_city_temp_max_c"] = cities("temp_max_c").max(axis=1, skipna=False)
    for field in ("relative_humidity_mean_pct", "precipitation_sum_mm"):
        features[f"retro_six_city_{field}"] = cities(field).mean(axis=1, skipna=False)
    for base in (25, 30, 35):
        excess = (means - base).clip(lower=0)
        features[f"retro_cooling_degree_days_{base}c"] = excess.mean(axis=1, skipna=False)
    return features


def main():
    daily = build(pd.read_csv(DATA / "electricity_clean.csv"),
                  pd.read_csv(DATA / "weather_combined.csv"))
    daily.to_csv(DATA / "gridmind_dataset.csv")
    safe = daily.filter(regex="^safe_")
    retro = daily.filter(regex="^retro_")
    labelled = daily.peak_load_mw.notna()
    ready = labelled & safe.notna().all(axis=1)
    rows = ["# GridMind feature summary", "",
            f"{len(daily):,} unique calendar days, {daily.index.min().date()} through "
            f"{daily.index.max().date()}. {labelled.sum():,} supplied-peak labels and "
            f"{(~labelled).sum():,} missing labels. All rows are retained.", "",
            f"Set A contains {safe.shape[1]} calendar and load predictors. "
            f"{ready.sum():,} rows have both a label and every A predictor. "
            f"Set B contains {retro.shape[1]} retrospective weather predictors with "
            f"{retro.isna().sum().sum():,} missing cells. One diagnostic column holds yesterday's full-day peak.",
            "", "For target date D the forecast is issued at 18:00 Asia/Kolkata on D−1. "
            "Set A assumes the original report for D−2 is available by then. The archive has no publication timestamps. "
            "Set B describes realized weather on D. See the [feature dictionary](../docs/feature_dictionary.md) "
            "for exact windows, units, holiday coverage and feature selection.", "",
            "| Field | Missing rows |", "|---|---:|"]
    rows.extend(f"| {col} | {n} |" for col, n in daily.isna().sum().items())
    (ROOT / "reports/feature_summary.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows[2:5]))


if __name__ == "__main__":
    main()
