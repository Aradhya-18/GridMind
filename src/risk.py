"""Empirical scenarios for supplied peak power, with all quantities in MW."""

from math import isfinite
from numbers import Real

import numpy as np
import pandas as pd

from uncertainty import MIN_ERRORS, WINDOW, persistence_history


def positive_mw(value):
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value) or value <= 0:
        raise ValueError("Expected a finite positive MW value")
    return float(value)


def exceedance_fraction(point, residuals, threshold):
    """Fraction of signed historical errors that push the point above the threshold."""
    point = positive_mw(point)
    threshold = positive_mw(threshold)
    errors = np.asarray(residuals, dtype=float)
    if errors.ndim != 1 or not errors.size or not np.isfinite(errors).all():
        raise ValueError("Expected a nonempty vector of finite signed errors")
    return float(np.mean(point + errors > threshold))


def seasonal_thresholds(raw, dates):
    """90th percentile for each season using the last three years through D-2."""
    season = {12: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 2, 10: 3, 11: 3}
    result = pd.Series(index=dates, dtype=float)
    for day in dates:
        end = day - pd.Timedelta(days=2)
        start = end - pd.DateOffset(years=3) + pd.Timedelta(days=1)
        past = raw.loc[start:end]
        same_season = past.index.month.map(season) == season[day.month]
        result.at[day] = past[same_season].quantile(.90)
    return result


def scenario_shares(raw, thresholds):
    """Thresholds are date-indexed columns. Retain missing days in the lookback."""
    point, known = persistence_history(raw)
    if not thresholds.index.isin(raw.index).all() or not thresholds.index.is_unique:
        raise ValueError("Each scenario date must occur once in the load calendar")
    result = pd.DataFrame(index=thresholds.index, columns=thresholds.columns, dtype=float)
    for day, limits in thresholds.iterrows():
        start = day - pd.Timedelta(days=WINDOW - 1)
        errors = known.loc[start:day].dropna().to_numpy()
        if len(errors) >= MIN_ERRORS:
            result.loc[day] = [exceedance_fraction(point.at[day], errors, limit) for limit in limits]
    return result
