import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from phase_iid import WINDOWS, fit_model, training_window


@pytest.mark.parametrize("year", [2018, 2019, 2020, 2021, 2022])
def test_windows_use_calendar_and_exclude_late_labels(year):
    idx = pd.date_range("2014-01-01", "2022-12-31")
    labels = pd.Series(1., index=idx)
    labels.loc["2017-01-05"] = np.nan
    end = pd.Timestamp(year-1, 12, 30)
    for window, length in zip(WINDOWS, [None, 3, 5, None]):
        sample, _ = training_window(labels, end, window)
        first = max(idx[0], pd.Timestamp(year-1-length, 12, 31)) if length else idx[0]
        pd.testing.assert_series_equal(sample, labels.loc[first:end].dropna(), check_freq=False)


def test_recency_weights_use_elapsed_days_and_mean_one():
    end = pd.Timestamp("2021-12-30")
    labels = pd.Series([1., np.nan, 2., 3.], index=[end-pd.Timedelta(days=k) for k in [730, 2, 0, -1]])
    sample, weights = training_window(labels, end, "Weighted")
    assert sample.tolist() == [1., 2.]
    assert weights.mean() == pytest.approx(1)
    assert weights[1] == pytest.approx(2*weights[0])
    with pytest.raises(ValueError):
        training_window(labels, end, "other")


@pytest.mark.parametrize("nested", [False, True])
def test_weighted_loss_and_unweighted_training_median(nested):
    x = pd.DataFrame({"x": [1., 2., 10., np.nan]})
    y = pd.Series([0., 0., 0., 10.])
    reg = DummyRegressor()
    if nested:
        reg = make_pipeline(StandardScaler(), reg)
    fitted = fit_model(reg, x, y, np.array([1., 1., 1., 3.]), named=nested)
    assert fitted[0].statistics_[0] == 2
    np.testing.assert_allclose(fitted.predict(x), 5)
