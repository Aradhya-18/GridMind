"""Rolling absolute-error intervals for GridMind's persistence forecast."""

from math import ceil

import numpy as np
import pandas as pd

from baselines import rule_forecasts


WINDOW = 365
MIN_ERRORS = 30


def persistence_history(raw):
    """Return the central forecast and signed errors observable at each issue."""
    if not isinstance(raw, pd.Series) or raw.empty or not isinstance(raw.index, pd.DatetimeIndex):
        raise ValueError("Expected a dated daily load series")
    if not raw.index.equals(pd.date_range(raw.index.min(), raw.index.max())):
        raise ValueError("Expected a complete, chronological daily calendar")
    values = raw.dropna()
    if (not pd.api.types.is_numeric_dtype(raw) or pd.api.types.is_bool_dtype(raw)
            or not np.isfinite(values).all()):
        raise ValueError("Observed loads must be finite numeric values")
    point = rule_forecasts(raw)["Persistence"]
    # On D the newest observable error belongs to D-2, by the same latency
    # assumption as the point forecast. Retain missing days on the calendar.
    return point, (raw - point).shift(2)


def persistence_intervals(raw, levels=(80, 95)):
    """Symmetric intervals around persistence. Keep the original trial defaults."""
    point, known = persistence_history(raw)
    window = known.abs().rolling(WINDOW, min_periods=MIN_ERRORS)
    result = pd.DataFrame({"persistence_mw": point,
                           "past_error_count": known.rolling(WINDOW, min_periods=0).count().astype(int)})
    for level in levels:
        if not isinstance(level, int) or not 0 < level < 100:
            raise ValueError("Interval level must be an integer percentage between 0 and 100")
        def radius(values):
            scores = values[np.isfinite(values)]
            rank = ceil((len(scores) + 1) * level / 100)
            if rank > len(scores):
                return np.nan
            return np.partition(scores, rank - 1)[rank - 1]

        half_width = window.apply(radius, raw=True)
        result[f"lower_{level}_mw"] = point - half_width
        result[f"upper_{level}_mw"] = point + half_width
    return result


def summarize(frame, level):
    valid = frame[["peak_load_mw", f"lower_{level}_mw", f"upper_{level}_mw"]].dropna()
    actual, low, high = (valid[c] for c in valid)
    hits = actual.between(low, high)
    return dict(n=len(valid), covered=int(hits.sum()), coverage_pct=100 * hits.mean(),
                mean_width_mw=(high - low).mean())
