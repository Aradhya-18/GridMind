"""Experiments D and E: direct and residual trees on the 06A validation dates."""

from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.base import clone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, metrics, read_calendar, rule_forecasts
from train import CITIES, SEED, candidates, tree_pipeline

DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
LAST_TRAIN = "2020-12-30"
TARGET = "peak_load_mw"
LAG = "safe_load_lag_2d_mw"
STATS = ("max", "min", "mean")
TEMPS = {stat: [f"retro_{city}_temp_{stat}_c" for city in CITIES] for stat in STATS}
# Hold the earlier Set A development-CV choices fixed across both responses.
DEPTH = {"Random Forest": 5, "XGBoost": 2}


def load_features(raw):
    """Every change and slope ends on D-2. A missing calendar day stays missing."""
    latest = raw.shift(2)
    days = np.arange(-3, 4)
    slope = latest.rolling(7).apply(lambda values: days @ values / (days @ days), raw=True)
    return pd.DataFrame({
        "safe_change_1d_mw": latest.diff(),
        "safe_change_2d_mw": latest.diff(2),
        "safe_trend_7d_mw_per_day": slope,
        "safe_deviation_from_prior_6d_median_mw": latest - latest.shift().rolling(6).median(),
    })


def feature_sets(frame, raw):
    base = frame[FEATURES]
    history = base.join(load_features(raw))
    levels = pd.DataFrame({
        f"retro_{stat}_c": frame[columns].mean(axis=1, skipna=False)
        for stat, columns in TEMPS.items()
    })
    changes = levels.diff(2).add_suffix("_change_2d")
    past = levels.loc[:LAST_TRAIN, "retro_mean_c"]
    monthly = past.groupby(past.index.month).mean()
    anomaly = levels.retro_mean_c - levels.index.month.map(monthly).to_numpy()
    return {
        "D": base,
        "E_load": history,
        "E_levels": history.join(levels),
        "E_changes": history.join(changes),
        "E_full": history.join(changes).assign(retro_mean_anomaly_c=anomaly),
    }


def event_groups(frame, labels, dates):
    temperature = frame["retro_six_city_temp_mean_c"]
    daily_move = frame[TARGET].diff()
    heat = round(temperature.loc[:LAST_TRAIN].quantile(.95), 8)
    high = labels.quantile(.90)
    jump = daily_move.loc[:LAST_TRAIN].abs().quantile(.90)
    print(f"Training thresholds: {heat:.4f} C, {high:.1f} MW high load, {jump:.1f} MW change")
    move = daily_move.loc[dates]
    groups = pd.DataFrame(index=dates)
    groups["all"] = True
    groups["extreme_heat"] = temperature.loc[dates].round(8) >= heat
    groups["high_load"] = frame.loc[dates, TARGET] >= high
    groups["large_change"] = move.abs() >= jump
    groups["large_rise"] = move >= jump
    groups["large_fall"] = move <= -jump
    groups["smaller_change"] = move.abs() < jump
    groups["change_unknown"] = move.isna()
    return groups


def fit_predict(pipeline, train, labels, valid, residual):
    response = labels - train[LAG] if residual else labels
    pipeline.fit(train, response)
    prediction = pd.Series(pipeline.predict(valid), index=valid.index, dtype=float)
    if residual:
        prediction += valid[LAG]
    return prediction


def verify_sample(frame, raw, train, dates, groups):
    rules = rule_forecasts(raw)
    for name, expected in [(LAG, raw.shift(2)), ("safe_load_lag_7d_mw", rules["Seasonal naive"]),
                           ("safe_load_mean_7d_mw", rules["Moving average"])]:
        np.testing.assert_allclose(frame.loc[train.union(dates), name],
                                   expected.loc[train.union(dates)], equal_nan=True)
    audit = pd.read_csv(REPORTS / "persistence_error_analysis.csv", parse_dates=["date"], index_col="date")
    matched = audit.loc[audit.matched]
    pd.testing.assert_index_equal(matched.index, dates)
    np.testing.assert_allclose(matched.Persistence, rules.loc[dates, "Persistence"])
    np.testing.assert_array_equal(groups.extreme_heat, matched.temperature_band.eq("Hot"))
    np.testing.assert_array_equal(groups.high_load, matched.high_load)
    np.testing.assert_array_equal(groups.large_change, matched.large_change.eq(True))
    np.testing.assert_array_equal(groups.change_unknown, matched.large_change.isna())


def paired_range(gain):
    """Resample 14-day stretches of paired MAE differences, retaining calendar gaps."""
    values = gain.reindex(pd.date_range("2021-01-01", "2022-12-31")).to_numpy()
    blocks = np.lib.stride_tricks.sliding_window_view(values, 14)
    rng = np.random.default_rng(SEED)
    starts = rng.integers(len(blocks), size=(5000, 53))
    samples = blocks[starts].reshape(len(starts), -1)[:, :len(values)]
    return np.percentile(np.nanmean(samples, axis=1), [2.5, 97.5])


def summarize(predictions, actual, groups, specs):
    rows = []
    for subset, mask in groups.items():
        observed = actual[mask]
        reference = (predictions.loc[mask, "persistence_mw"] - observed).abs()
        for column, experiment, usage, model, method in specs:
            predicted = predictions.loc[mask, column]
            gain = reference - (predicted - observed).abs()
            low, high = (np.nan, np.nan)
            if method == "residual" and subset in ("all", "large_change"):
                low, high = paired_range(gain)
            rows.append(dict(experiment=experiment, usage=usage, model=model, method=method,
                             subset=subset, **metrics(observed, predicted),
                             mae_gain_mw=gain.mean(), mae_gain_pct=100 * gain.mean() / reference.mean(),
                             closer_days=int(gain.gt(0).sum()), gain_p025_mw=low, gain_p975_mw=high))
    return pd.DataFrame(rows)


def main():
    start = perf_counter()
    fields = [TARGET, *FEATURES, "retro_six_city_temp_mean_c",
              *[column for columns in TEMPS.values() for column in columns]]
    frame = read_calendar(DATA / "gridmind_dataset.csv", fields)
    raw = read_calendar(DATA / "electricity_clean.csv", ["peak_met_raw_mw"]).peak_met_raw_mw
    train = frame.loc["2014-01-09":LAST_TRAIN, FEATURES].dropna().index
    train = train[raw.loc[train].notna()]
    labels = raw.loc[train]
    dates = frame.loc["2021":"2022"].dropna(subset=[TARGET, *FEATURES]).index
    groups = event_groups(frame, labels, dates)
    verify_sample(frame, raw, train, dates, groups)
    actual = frame.loc[dates, TARGET]
    print(f"{len(train)} training dates, {len(dates)} matched validation dates")
    predictions = groups.drop(columns="all").copy()
    predictions[TARGET] = actual
    predictions["persistence_mw"] = frame.loc[dates, LAG]
    specs = [("persistence_mw", "reference", "operational", "Persistence", "rule")]
    models = {name: tree_pipeline(estimator.set_params(max_depth=DEPTH[name]))
              for name, estimator, _ in candidates() if name in DEPTH}
    for experiment, features in feature_sets(frame, raw).items():
        usage = "retrospective" if any(c.startswith("retro_") for c in features) else "operational"
        for name, template in models.items():
            for method in ("direct", "residual"):
                column = f"{experiment}_{name.replace(' ', '_')}_{method}_mw"
                predictions[column] = fit_predict(clone(template), features.loc[train], labels,
                                                  features.loc[dates], method == "residual")
                specs.append((column, experiment, usage, name, method))
    scores = summarize(predictions, actual, groups, specs)
    previous = pd.read_csv(REPORTS / "ml_validation_results.csv")
    for name in models:
        for subset in ("all", "high_load"):
            old = previous.query("experiment == 'A' and model == @name and subset == @subset")
            new = scores.query("experiment == 'D' and method == 'direct' and model == @name and subset == @subset")
            cols = ["n", "mae_mw", "rmse_mw", "mape_pct", "bias_mw"]
            np.testing.assert_allclose(new[cols], old[cols], rtol=1e-6)
    scores.to_csv(REPORTS / "ml_change_results.csv", index=False)
    predictions.to_csv(DATA / "ml_change_validation.csv")
    print(scores.pivot(index=["experiment", "model", "method"], columns="subset",
                       values="mae_mw").round(2).to_string())
    print(f"Runtime {perf_counter()-start:.2f} s")


if __name__ == "__main__":
    main()
