"""Single-event peak-capacity decisions. All loads are MW and costs are CU."""

import numpy as np
import pandas as pd

from uncertainty import MIN_ERRORS, WINDOW, persistence_history


def _number(value):
    a = np.asarray(value)
    if a.dtype.kind not in "iuf" or not np.isfinite(a).all():
        raise ValueError("Expected finite real numbers")
    return a.astype(float)


def optimal_quantile(co, cu):
    """Both penalties are per MW per event. A single zero allows a boundary optimum."""
    co, cu = _number(co), _number(cu)
    if co.ndim or cu.ndim or co < 0 or cu < 0 or max(co, cu) == 0:
        raise ValueError("Use two nonnegative scalar penalties with a positive sum")
    scale = max(co, cu)
    return float((cu / scale) / (co / scale + cu / scale))


def cost(planned, peak, co, cu):
    """Loss per event for scalars or matching arrays. A scalar may be broadcast."""
    optimal_quantile(co, cu)
    q, d = _number(planned), _number(peak)
    if not q.size or not d.size or (q.ndim and d.ndim and q.shape != d.shape):
        raise ValueError("Use nonempty matching event arrays or scalars")
    if (q < 0).any() or (d < 0).any():
        raise ValueError("Capacity and peak must be nonnegative")
    return co * np.maximum(q - d, 0) + cu * np.maximum(d - q, 0)


def quantile_plan(point, errors, co, cu):
    """Empirical inverse CDF of point plus signed errors, restricted to Q >= 0."""
    point, errors = _number(point), _number(errors)
    if point.ndim or point < 0 or errors.ndim != 1 or not errors.size:
        raise ValueError("Expected a nonnegative point and a vector of signed errors")
    level = optimal_quantile(co, cu)
    change = np.quantile(errors, level, method="inverted_cdf")
    return max(0., float(point + change))


def plans(raw, co, cu, margin=.05):
    """Return decision paths without seeing any scoring labels."""
    margin = _number(margin)
    if margin.ndim or margin < 0:
        raise ValueError("Reserve margin must be a nonnegative fraction")
    optimal_quantile(co, cu)
    point, known = persistence_history(raw)
    if (raw < 0).any():
        raise ValueError("Negative original load")
    def decide(window):
        return quantile_plan(point.at[window.index[-1]], window.dropna().to_numpy(), co, cu)

    optimal = known.rolling(WINDOW, min_periods=MIN_ERRORS).apply(decide)
    return pd.DataFrame({"Central": point, "Reserve": point * (1 + margin),
                         "Quantile": optimal})
