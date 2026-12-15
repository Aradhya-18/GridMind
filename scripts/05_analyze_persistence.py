"""Reproduce the five baseline forecasts and audit 2021–22 errors by date."""

from pathlib import Path
import sys

import holidays
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, fit_regressions, metrics, read_calendar, rule_forecasts

DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
TARGET = "peak_load_mw"
TEMP = "retro_six_city_temp_mean_c"
RAIN = "retro_six_city_precipitation_sum_mm"
LAG = "safe_load_lag_2d_mw"
LAST_TRAIN = "2020-12-30"
MODELS = ["Persistence", "Seasonal naive", "Moving average", "Linear Regression", "Ridge"]


def history_audit(raw):
    history = pd.DataFrame(index=raw.index)
    history["source_date"] = raw.index.to_series().where(raw.notna()).shift(2).ffill()
    history["source_age_days"] = (raw.index - history.source_date).dt.days
    missing = pd.DataFrame({lag: raw.shift(lag).isna() for lag in range(8, 1, -1)})
    history["missing_history_dates"] = [
        " ".join(str((day - pd.Timedelta(days=lag)).date()) for lag in missing.columns[row])
        for day, row in zip(raw.index, missing.to_numpy())
    ]
    return history


def calendar_context(index):
    calendar = holidays.India(years=[2021, 2022], subdiv="RJ", language="en_US")
    boundaries = pd.DatetimeIndex([pd.Timestamp(y, m, 1)
                                   for y in (2021, 2022) for m in (3, 6, 10, 12)])
    context = pd.DataFrame(index=index)
    context["season"] = np.select([index.month.isin([12, 1, 2]), index.month.isin([3, 4, 5]),
                                   index.month.isin([6, 7, 8, 9])],
                                  ["Winter", "Pre-monsoon", "Monsoon"], default="Post-monsoon")
    context["day_type"] = np.where(index.day_of_week < 5, "Weekday", "Weekend")
    context["holiday"] = [calendar.get(day.date(), "") for day in index]
    context["near_transition"] = [abs(boundaries-day).min().days <= 7 for day in index]
    return context


def reconstruct(frame, raw):
    train = frame.loc["2014-01-09":LAST_TRAIN, FEATURES].dropna()
    train = train.loc[raw.loc[train.index].notna()]
    labels = raw.loc[train.index]
    valid = frame.loc["2021":"2022"]
    x = valid[FEATURES].dropna()
    audit = history_audit(raw).loc[valid.index].join(valid[[TARGET, TEMP, RAIN]])
    audit = audit.join(rule_forecasts(raw)).join(calendar_context(valid.index))
    np.testing.assert_allclose(audit.Persistence, raw.reindex(audit.source_date), equal_nan=True)
    np.testing.assert_allclose(valid[LAG], raw.shift(2).loc[valid.index], equal_nan=True)
    for col, name in zip(FEATURES[-2:], MODELS[1:3]):
        np.testing.assert_allclose(valid[col], audit[name], equal_nan=True)
    for name, model in fit_regressions(train, labels).items():
        audit.loc[x.index, name] = model.predict(x)
    audit["matched"] = audit[[TARGET, *MODELS]].notna().all(axis=1)
    audit["exclusion"] = np.select(
        [audit[TARGET].isna(), valid[LAG].isna(), valid.safe_load_lag_7d_mw.isna(),
         audit["Moving average"].isna()],
        ["missing target", "missing D-2", "missing D-7", "other missing window day"],
        default="included")
    if not audit.matched.equals(audit.exclusion.eq("included")):
        raise ValueError("Unexplained exclusion")
    for name in MODELS:
        audit[name + "_error_mw"] = audit[name] - audit[TARGET]
    audit["absolute_error_mw"] = audit.Persistence_error_mw.abs()
    audit["error_rank_matched"] = audit.absolute_error_mw.where(audit.matched).rank(
        ascending=False, method="first").astype("Int64")
    audit["error_rank_all"] = audit.absolute_error_mw.rank(ascending=False, method="first").astype("Int64")
    return audit, train, labels, x.loc[audit.index[audit.matched]]


def add_diagnostics(audit, frame, raw, labels):
    delta = frame[TARGET].diff()
    weather_change = frame[TEMP].diff(2).round(8)
    deviation = raw.shift(2) - raw.shift(3).rolling(6).median()
    low, hot = frame.loc[:LAST_TRAIN, TEMP].quantile([.05, .95]).round(8)
    jump = delta.loc[:LAST_TRAIN].abs().quantile(.9)
    sudden = weather_change.loc[:LAST_TRAIN].abs().quantile(.9)
    unusual = deviation.loc[:LAST_TRAIN].abs().quantile(.9)
    high = labels.quantile(.90)
    print("Cutoffs: cold, hot, high load, daily jump, temperature swing, history deviation",
          low, hot, high, jump, sudden, unusual)
    audit["change_1d_mw"] = delta
    audit["change_from_forecast_mw"] = audit[TARGET] - audit.Persistence
    audit["retro_change_2d_c"] = weather_change
    audit["retro_change_1d_c"] = frame[TEMP].diff()
    audit["source_minus_prior_median_mw"] = deviation
    audit["large_change"] = delta.abs().astype("Float64").ge(jump)
    audit["high_load"] = audit[TARGET].astype("Float64").ge(high)
    audit["temperature_band"] = np.select([audit[TEMP].round(8) <= low, audit[TEMP].round(8) >= hot],
                                          ["Cold", "Hot"], default="Middle")
    audit["sudden_temperature"] = weather_change.abs() >= sudden
    audit["wet"] = audit[RAIN].round(8) >= 1
    audit["unusual_history"] = deviation.abs().astype("Float64").ge(unusual)
    audit["source_qc_difference_mw"] = (frame[TARGET]-raw).reindex(audit.source_date).to_numpy()
    audit["target_qc_difference_mw"] = frame[TARGET]-raw


def comparisons(audit):
    common = audit.loc[audit.matched]
    saved = pd.read_csv(REPORTS / "baseline_results.csv")
    saved_dates = pd.read_csv(DATA / "persistence_intervals_validation.csv", parse_dates=["date"],
                              index_col="date")
    pd.testing.assert_series_equal(saved_dates.common_baseline_date, audit.matched, check_names=False)
    np.testing.assert_allclose(saved_dates.persistence_mw, audit.Persistence)
    print(pd.crosstab(audit.exclusion, audit.index.year))
    for period, subset in [("2021-2022", common), *common.groupby(common.index.year)]:
        for name in MODELS:
            record = saved[(saved.period == str(period)) & (saved.model == name)].iloc[0]
            for key, value in metrics(subset[TARGET], subset[name]).items():
                np.testing.assert_allclose(value, record[key], rtol=1e-10)
    errors = common[MODELS].sub(common[TARGET], axis=0).abs()
    groups = [("All", common), *common.groupby(common.index.month_name().str[:3], sort=False)]
    for field in ["season", "day_type", "temperature_band", "high_load", "large_change"]:
        for label, group in common.groupby(field, dropna=False):
            groups.append((f"{field} {label}", group))
    for label, group in groups:
        scores = errors.loc[group.index].mean()
        print(f"| {label} | {len(group)} | " + " | ".join(f"{v:,.1f}" for v in scores) + " |")
    top = common.error_rank_matched <= 20
    for flag in ["sudden_temperature", "wet", "near_transition", "unusual_history", "holiday"]:
        mask = common[flag].ne("") if flag == "holiday" else common[flag]
        print(flag, mask[top].sum(), mask[~top].sum())
    print("Top 20 versus remaining MAE", errors.groupby(top).mean().to_string())
    print("Days persistence beats linear", (errors.Persistence < errors["Linear Regression"]).sum())
    # Keep both models paired and preserve calendar gaps within sampled fortnights.
    advantage = (errors["Linear Regression"] - errors.Persistence).reindex(audit.index)
    blocks = np.lib.stride_tricks.sliding_window_view(advantage.to_numpy(), 14)
    rng = np.random.default_rng(42)
    starts = rng.integers(len(blocks), size=(5000, 53))
    samples = blocks[starts].reshape(len(starts), -1)[:, :len(audit)]
    print("Paired 14-day bootstrap", np.percentile(np.nanmean(samples, axis=1), [2.5, 97.5]))
    print("Daily change correlations", common.change_1d_mw.corr(common[TEMP]),
          common.change_1d_mw.corr(common.retro_change_1d_c))
    print("High-load bias", common.loc[common.high_load, ["Linear Regression_error_mw",
                                                        "Persistence_error_mw"]].mean())
    print("Labelled outside common MAE", audit.loc[~audit.matched, "absolute_error_mw"].mean())
    print("All labelled MAE", audit.absolute_error_mw.mean(), "fallback count",
          (audit.source_age_days > 2).sum(), "labelled fallback",
          ((audit.source_age_days > 2) & audit[TARGET].notna()).sum())
    print("Missing window and missing target", (audit[TARGET].isna() & audit["Moving average"].isna()).sum())
    print("Source or target revised", common[["source_qc_difference_mw","target_qc_difference_mw"]]
          .abs().gt(0).sum().to_dict())
    print("Additional top errors outside common", audit.index[(audit.error_rank_all <= 20) & ~audit.matched])
    print("Top errors by date, signed error, temperature change, rain and context")
    for day, row in audit.sort_values("error_rank_all").iterrows():
        if pd.isna(row.error_rank_all) or row.error_rank_all > 20:
            break
        flags = []
        if row.holiday:
            flags.append(row.holiday)
        if row.near_transition:
            flags.append("transition")
        if pd.isna(row.unusual_history):
            flags.append("history incomplete")
        elif row.unusual_history:
            flags.append("unusual history")
        rank = int(row.error_rank_matched) if row.matched else "—"
        print(f"| {day.date()} | {rank} | {row.Persistence:,.0f} | {row.peak_load_mw:,.0f} | "
              f"{row.Persistence_error_mw:+,.0f} | {row.retro_change_2d_c:+.2f} | "
              f"{row[RAIN]:.2f} | {', '.join(flags) or '—'} |")


def change_experiments(frame, raw, train, labels, x):
    actual = frame.loc[x.index, TARGET]
    target_change = labels - train[LAG]
    for name, model in fit_regressions(train, target_change).items():
        pred = x[LAG] + model.predict(x)
        print(name, "change", metrics(actual, pred))
    temp = frame[TEMP]
    for name, weather in [("level", temp), ("change", temp.diff(2))]:
        for controls in (False, True):
            design = frame[FEATURES].copy() if controls else pd.DataFrame(index=frame.index)
            design["weather"] = weather
            model = LinearRegression().fit(design.loc[train.index], target_change)
            pred = x[LAG] + model.predict(design.loc[x.index])
            print(name, "controls", controls, metrics(actual, pred))
        print("Correlation with change from D−2", weather.loc[x.index].corr(actual - x[LAG]))
    print("D−3 fallback MAE", (raw.shift(3).ffill().loc[x.index]-actual).abs().mean())


def main():
    frame = read_calendar(DATA / "gridmind_dataset.csv", [TARGET, *FEATURES, TEMP, RAIN])
    raw = read_calendar(DATA / "electricity_clean.csv", ["peak_met_raw_mw"]).peak_met_raw_mw
    for name, series in [("2014–22", frame[TARGET]), ("2021–22", frame.loc["2021":, TARGET])]:
        change = series.diff().abs()
        print(name, "consecutive pairs, mean and median", change.count(), change.mean(), change.median())
        for lag in (1, 2, 3, 7, 14, 28):
            print(lag, (series.notna() & series.shift(lag).notna()).sum(), series.autocorr(lag))
    audit, train, labels, x = reconstruct(frame, raw)
    add_diagnostics(audit, frame, raw, labels)
    comparisons(audit)
    change_experiments(frame, raw, train, labels, x)
    audit.insert(0, "issue_ist", audit.index.tz_localize("Asia/Kolkata") - pd.Timedelta(hours=6))
    audit.to_csv(REPORTS / "persistence_error_analysis.csv", float_format="%.8f")


if __name__ == "__main__":
    main()
