"""Phase II annual walk-forward forecasts from original load reports only."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from baselines import metrics, rule_forecasts

YEARS = range(2018, 2023)


def feature_sets(raw):
    dates = raw.index
    if not dates.equals(pd.date_range("2014-01-01", "2022-12-31")):
        raise ValueError("Expected only the complete 2014-2022 calendar")
    point = rule_forecasts(raw)["Persistence"]
    latest = raw.shift(2)
    week = latest.rolling(7)
    angle = 2*np.pi*(dates.day_of_year-1)/np.where(dates.is_leap_year, 366, 365)
    core = pd.DataFrame(dict(
        annual_sin=np.sin(angle), annual_cos=np.cos(angle), trend=(dates-dates[0]).days,
        weekend=(dates.day_of_week >= 5).astype(int),
        holiday=dates.strftime("%m-%d").isin(["01-26", "08-15", "10-02"]).astype(int),
        lag2=latest, lag7=raw.shift(7), mean7=week.mean()), index=dates)
    # At issue, the newest verifiable error belongs to D-2, never D-1.
    error = (raw-point).shift(2)
    last_date = dates.to_series().where(raw.notna()).shift(2).ffill()
    offsets = np.arange(-3, 4)
    extended = core.assign(
        change1=latest.diff(), change2=latest.diff(2), change3=latest.diff(3),
        slope7=week.apply(lambda x: x @ offsets / (offsets @ offsets), raw=True),
        median_gap=latest-latest.shift().rolling(6).median(),
        mean_gap=week.mean()-latest.rolling(28).mean(),
        volatility=week.std()/week.mean().replace(0, np.nan),
        weekday_mean=sum(raw.shift(k) for k in (7, 14, 21, 28))/4,
        error=error, error_mean=error.rolling(7).mean(),
        age=(dates.to_series()-last_date).dt.days)
    return point, {"Core": core, "Extended": extended}


def candidates():
    return {
        "Ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.)),
        "Elastic Net": make_pipeline(StandardScaler(), ElasticNet(alpha=1., l1_ratio=.5,
                                                                max_iter=20000)),
        "Random Forest": RandomForestRegressor(n_estimators=80, max_depth=5, min_samples_leaf=4,
                                               random_state=42, n_jobs=2),
        "XGBoost": XGBRegressor(n_estimators=80, max_depth=2, learning_rate=.06,
                                tree_method="hist", objective="reg:squarederror",
                                random_state=42, n_jobs=2),
    }


def split(residual, year):
    if year not in YEARS:
        raise ValueError("Outside development folds")
    start = pd.Timestamp(year, 1, 1)
    training = residual.loc[:start-pd.Timedelta(days=2)].dropna()
    return training, residual.index[residual.index.year == year]


def forecast(raw, model_factory=None):
    point, sets = feature_sets(raw)
    predictions, folds = [], []
    for year in YEARS:
        training, days = split(raw-point, year)
        fold = pd.DataFrame({"Persistence": point.loc[days]})
        for variant, features in sets.items():
            models = candidates() if model_factory is None else model_factory(features.columns)
            for name, model in models.items():
                imputer = SimpleImputer(strategy="median")
                if model_factory is not None:
                    imputer.set_output(transform="pandas")
                pipe = make_pipeline(imputer, model)
                pipe.fit(features.loc[training.index], training)
                change = pipe.predict(features.loc[days])
                fold[name+" / "+variant] = fold.Persistence + change
        predictions.append(fold)
        folds.append(dict(year=year, first_label=training.index.min(), last_label=training.index.max(),
                          train_n=len(training), calendar_n=len(days)))
    return pd.concat(predictions), pd.DataFrame(folds), sets["Core"].notna().all(axis=1)


def evaluate(predictions, qc, complete):
    actual = qc.reindex(predictions.index)
    eligible = actual.gt(0) & predictions.Persistence.notna()
    scores = predictions.loc[eligible]
    if not np.isfinite(scores.to_numpy()).all():
        raise ValueError("Missing prediction on a common date")
    samples = {"Pooled": scores, **{str(y): s for y, s in scores.groupby(scores.index.year)},
               "2021-22 complete": scores.loc[(scores.index.year >= 2021) & complete.loc[scores.index]]}
    rows = []
    for period, frame in samples.items():
        observed = actual.loc[frame.index]
        base = metrics(observed, frame.Persistence)["mae_mw"]
        for model, predicted in frame.items():
            m = metrics(observed, predicted)
            rows.append(dict(period=period, model=model, **m,
                             mae_gain_mw=base-m["mae_mw"]))
    return pd.DataFrame(rows)
