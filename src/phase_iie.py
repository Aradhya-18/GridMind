"""Convex day-ahead forecast combinations fitted on earlier walk-forward errors."""
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import eye, hstack, vstack

MEMBERS = ["Persistence", "Elastic Net / Rolling 3y", "Ridge / Rolling 3y",
           "CatBoost / Rolling 5y", "XGBoost / Rolling 5y"]


def fit_weights(predictions, observed):
    """Minimize absolute percentage loss on paired original observations."""
    if not predictions.index.equals(observed.index):
        raise ValueError("Training dates must match")
    x, y = predictions.to_numpy(dtype=float), observed.to_numpy(dtype=float)
    n, k = x.shape
    if not n or not k or not np.isfinite(x).all() or not np.isfinite(y).all() or (y <= 0).any():
        raise ValueError("Expected finite predictions and positive observations")
    # Since weights sum to one, weighted relative errors equal ensemble relative error.
    # Each auxiliary variable bounds both signs of one day's percentage error.
    errors = 100 * (x / y[:, None] - 1)
    negative_identity = -eye(n, format="csr")
    bounds = vstack([hstack([sign * errors, negative_identity]) for sign in (1, -1)])
    solution = linprog(np.r_[np.zeros(k), np.ones(n)], A_ub=bounds, b_ub=np.zeros(2*n),
                       A_eq=np.r_[np.ones(k), np.zeros(n)][None, :], b_eq=[1.],
                       bounds=(0, None), method="highs")
    if not solution.success:
        raise RuntimeError(solution.message)
    w = solution.x[:k]
    if w.min() < -1e-9 or not np.isclose(w.sum(), 1):
        raise ValueError("Invalid ensemble weights")
    return w


def combine(predictions, original):
    x = predictions[MEMBERS]
    if not x.index.equals(pd.date_range("2018-01-01", "2022-12-31")):
        raise ValueError("Expected complete Phase II-D prediction calendar")
    if not np.isfinite(x.to_numpy()).all():
        raise ValueError("Missing candidate prediction")
    raw = original.reindex(x.index)
    result = x.copy()
    result["Equal"] = x.mean(axis=1)
    result["Learned"] = np.nan
    audit = []
    for year in range(2018, 2023):
        cutoff = pd.Timestamp(year-1, 12, 30)
        dates = x.index[(x.index <= cutoff) & raw.gt(0)]
        if year == 2018:
            weights = np.full(len(MEMBERS), 1/len(MEMBERS))
        else:
            weights = fit_weights(x.loc[dates], raw.loc[dates])
        target = x.index.year == year
        result.loc[target, "Learned"] = x.loc[target].to_numpy() @ weights
        audit.append(dict(year=year, n=len(dates), cutoff=cutoff, last_report_date=dates.max(),
                          **dict(zip(MEMBERS, weights))))
    return result, pd.DataFrame(audit)
