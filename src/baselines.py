"""GridMind's day-ahead baseline formulas and validation metrics."""

import csv
from itertools import islice

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


FEATURES = [
    "safe_annual_sin", "safe_annual_cos", "safe_trend_days", "safe_is_weekend",
    "safe_is_fixed_national_holiday", "safe_load_lag_2d_mw", "safe_load_lag_7d_mw",
    "safe_load_mean_7d_mw",
]


def read_calendar(path, fields):
    """Read only development rows of a processed daily calendar starting in 2013."""
    dates = pd.date_range("2014-01-01", "2022-12-31", name="date")
    with path.open(encoding="utf-8", newline="") as stream:
        rows = islice(csv.DictReader(stream), 365, 365 + len(dates))
        data = pd.DataFrame(rows, columns=["date", *fields]).set_index("date")
    data.index = pd.to_datetime(data.index, format="%Y-%m-%d")
    if not data.index.equals(dates):
        raise ValueError("Expected a complete 2014–2022 calendar")
    return data.apply(pd.to_numeric, errors="raise")


def development(path, fields):
    """Select dates before numeric conversion. Never admit a holdout record."""
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [(row["date"], *(row[f] for f in fields)) for row in csv.DictReader(stream)
                if "2014-01-01" <= row["date"] <= "2022-12-31"]
    frame = pd.DataFrame(rows, columns=["date", *fields]).set_index("date")
    frame.index = pd.to_datetime(frame.index, format="%Y-%m-%d")
    if not frame.index.equals(pd.date_range("2014-01-01", "2022-12-31")):
        raise ValueError("Unexpected development calendar. Review coverage before evaluation.")
    return frame.apply(pd.to_numeric, errors="raise")


def rule_forecasts(original_peak):
    """Input must be on a complete calendar. D−2 is the newest eligible date."""
    history = original_peak.shift(2)
    return pd.DataFrame({
        "Persistence": history.ffill(),
        "Seasonal naive": original_peak.shift(7),
        "Moving average": history.rolling(7, min_periods=7).mean(),
    })


def fit_regressions(x, y):
    models = {}
    for name, reg in [("Linear Regression", LinearRegression()), ("Ridge", Ridge(alpha=1.0))]:
        models[name] = make_pipeline(StandardScaler(), reg).fit(x, y)
    return models


def persistence_from_history(history):
    """Return MW for each target date on a gap-free daily calendar of original reports."""
    if history.empty or not history.index.equals(pd.date_range(history.index[0], periods=len(history))):
        raise ValueError("Persistence requires a complete, ordered daily calendar")
    return rule_forecasts(history["peak_met_raw_mw"])["Persistence"]


def metrics(actual, prediction):
    y = np.asarray(actual, dtype=float)
    p = np.asarray(prediction, dtype=float)
    if y.ndim != 1 or y.shape != p.shape or not y.size:
        raise ValueError("Expected matching nonempty vectors")
    if not np.isfinite(y).all() or not np.isfinite(p).all() or (y == 0).any():
        raise ValueError("Common dates require finite values and nonzero actuals for MAPE")
    error = p - y
    return dict(n=y.size, mae_mw=np.abs(error).mean(), rmse_mw=np.sqrt(np.mean(error**2)),
                mape_pct=100 * np.mean(np.abs(error / y)), bias_mw=error.mean())
