"""Compare training histories with the same residual learners and annual origins."""
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline

import phase_ii
import phase_iic

WINDOWS = ("Expanding", "Rolling 3y", "Rolling 5y", "Weighted")
HALF_LIFE_DAYS = 730


def training_window(labels, cutoff, window):
    if window not in WINDOWS:
        raise ValueError("Unknown training strategy")
    selected = labels.loc[:cutoff].dropna()
    if window in WINDOWS[1:3]:
        years = {"Rolling 3y": 3, "Rolling 5y": 5}[window]
        selected = selected.loc[selected.index > cutoff - pd.DateOffset(years=years)]
    if selected.empty:
        raise ValueError("No eligible training labels")
    weights = None
    if window == "Weighted":
        age = (cutoff - selected.index).days.to_numpy()
        weights = np.exp2(-age / HALF_LIFE_DAYS)
        weights /= weights.mean()
    return selected, weights


def fit_model(model, x, y, weights, named):
    imputer = SimpleImputer(strategy="median")
    if named:
        imputer.set_output(transform="pandas")
    pipe = make_pipeline(imputer, model)
    params = {}
    if weights is not None:
        # Route through the outer imputer and any inner scaler or spline pipeline.
        path = []
        step = pipe
        while isinstance(step, Pipeline):
            name, step = step.steps[-1]
            path.append(name)
        params["__".join(path + ["sample_weight"])] = weights
    return pipe.fit(x, y, **params)


def forecast(raw):
    point, sets = phase_ii.feature_sets(raw)
    x = sets["Extended"]
    labels = raw - point
    forecasts, folds = [], []
    for year in phase_ii.YEARS:
        available, days = phase_ii.split(labels, year)
        cutoff = days[0] - pd.Timedelta(days=2)
        fold = pd.DataFrame({"Persistence": point.loc[days]})
        for window in WINDOWS:
            train, weights = training_window(available, cutoff, window)
            folds.append(dict(year=year, window=window, cutoff=cutoff, first_label=train.index.min(),
                              last_label=train.index.max(), train_n=len(train), calendar_n=len(days),
                              oldest_weight=1. if weights is None else weights[0],
                              newest_weight=1. if weights is None else weights[-1]))
            for named, models in [(False, phase_ii.candidates()), (True, phase_iic.candidates(x.columns))]:
                for name, model in models.items():
                    fitted = fit_model(model, x.loc[train.index], train, weights, named)
                    fold[f"{name} / {window}"] = fold.Persistence + fitted.predict(x.loc[days])
        forecasts.append(fold)
    return pd.concat(forecasts), pd.DataFrame(folds), sets["Core"].notna().all(axis=1)
