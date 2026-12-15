"""Rolling absolute-error intervals for GridMind's persistence forecast."""

from math import ceil

import numpy as np
import pandas as pd

from baselines import rule_forecasts


def persistence_intervals(raw):
    if raw.empty or not raw.index.equals(pd.date_range(raw.index.min(), raw.index.max())):
        raise ValueError("Expected a complete, chronological daily calendar")
    point = rule_forecasts(raw)["Persistence"]
    # On D the newest observable error belongs to D-2, by the same latency
    # assumption as the point forecast. Retain missing days on the calendar.
    known = (raw - point).abs().shift(2)
    window = known.rolling(365, min_periods=30)
    result = pd.DataFrame({"persistence_mw": point,
                           "past_error_count": known.rolling(365, min_periods=0).count().astype(int)})
    for level in (80, 95):
        def radius(values):
            scores = values[np.isfinite(values)]
            rank = ceil((len(scores) + 1) * level / 100)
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
