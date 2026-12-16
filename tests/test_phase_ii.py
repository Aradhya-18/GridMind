import numpy as np
import pandas as pd
import pytest

import phase_ii as phase


def history():
    dates = pd.date_range("2014-01-01", "2022-12-31")
    return pd.Series(1000. + np.arange(len(dates)), index=dates)


def test_exact_history_and_cutoff():
    raw = history()
    point, features = phase.feature_sets(raw)
    row = features["Extended"].iloc[50]
    assert point.iloc[50] == 1048
    assert (row.change1, row.change2, row.change3, row.slope7) == (1, 2, 3, 1)
    assert (row.mean7, row.mean_gap, row.weekday_mean, row.median_gap) == (1045, 10.5, 1032.5, 3.5)
    assert (row.error, row.error_mean, row.age) == (2, 2, 2)
    assert row.volatility == pytest.approx(np.std(np.arange(7), ddof=1)/1045)
    raw.iloc[49:] = 50000
    changed, later = phase.feature_sets(raw)
    assert changed.iloc[50] == point.iloc[50]
    pd.testing.assert_frame_equal(features["Extended"].iloc[:51], later["Extended"].iloc[:51])


def test_gap_keeps_calendar_and_latest_eligible_label():
    raw = history()
    raw.iloc[48] = np.nan
    point, features = phase.feature_sets(raw)
    row = features["Extended"].iloc[50]
    assert point.iloc[50] == 1047 and row.age == 3 and row.lag7 == 1043
    assert row[["mean7", "error", "slope7", "change1"]].isna().all()
    with pytest.raises(ValueError):
        phase.feature_sets(raw.drop(raw.index[48]))
    with pytest.raises(ValueError):
        phase.split(raw, 2023)
    for year in phase.YEARS:
        train, days = phase.split(raw-point, year)
        assert train.index.max() == days.min()-pd.Timedelta(days=2)
        assert train.index.min() == raw.index[2]
        assert days.max() == pd.Timestamp(year, 12, 31)


def test_residual_reconstruction_and_training_only_imputation(monkeypatch):
    from sklearn.dummy import DummyRegressor
    fitted = []
    class AuditImputer(phase.SimpleImputer):
        def fit(self, X, y=None):
            fitted.append(X.index.max())
            return super().fit(X, y)
    monkeypatch.setattr(phase, "SimpleImputer", AuditImputer)
    monkeypatch.setattr(phase, "candidates", lambda: {"Mean": DummyRegressor()})
    raw = history()
    daily, folds, _ = phase.forecast(raw)
    assert fitted == [pd.Timestamp(y-1, 12, 30) for y in phase.YEARS for _ in range(2)]
    assert folds.year.tolist() == list(phase.YEARS)
    assert (daily["Mean / Extended"] == daily.Persistence + 2).all()
    raw.loc["2017-12-31":] = 99999
    changed, _, _ = phase.forecast(raw)
    pd.testing.assert_series_equal(changed.iloc[0], daily.iloc[0])


def test_common_dates_and_percentage_errors():
    days = pd.to_datetime(["2021-05-01", "2022-03-01", "2022-03-02"])
    pred = pd.DataFrame({"Persistence": [90, 220, 300], "Model": [100, 210, 400]}, index=days)
    actual = pd.Series([100, 200, np.nan], index=days)
    complete = pd.Series([True, False, True], index=days)
    scores = phase.evaluate(pred, actual, complete)
    first, second = scores.iloc[0], scores.iloc[1]
    assert (first.n, first.mae_mw, first.mape_pct) == (2, 15, 10)
    assert (second.n, second.mae_mw, second.mape_pct) == (2, 5, 2.5)
    assert scores.iloc[-1].n == 1
    pred.iloc[0, 1] = np.nan
    with pytest.raises(ValueError):
        phase.evaluate(pred, actual, complete)
