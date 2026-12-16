import numpy as np
import pandas as pd
import pytest

from phase_iie import MEMBERS, combine, fit_weights


def test_convex_solution_and_alignment():
    x = pd.DataFrame({"low": [90, 180], "high": [130, 260]})
    y = pd.Series([100, 200])
    np.testing.assert_allclose(fit_weights(x, y), [.75, .25])
    with pytest.raises(ValueError):
        fit_weights(x, y.iloc[::-1])
    with pytest.raises(ValueError):
        fit_weights(x, y*0)


def test_relative_loss_prioritizes_larger_percentage_miss():
    x = pd.DataFrame({"a": [10, 200], "b": [30, 100]})
    np.testing.assert_allclose(fit_weights(x, pd.Series([10, 100])), [1, 0])


def test_no_future_labels_and_frozen_annual_weights():
    dates = pd.date_range("2018-01-01", "2022-12-31")
    x = pd.DataFrame(np.tile([10., 20., 30., 40., 50.], (len(dates), 1)), columns=MEMBERS, index=dates)
    y = pd.Series(50., index=dates)
    y.iloc[0] = np.nan
    day = pd.Timestamp("2018-12-31")
    y.loc[day:] = 10.
    result, weights = combine(x, y)
    assert weights.n.tolist()[:2] == [0, 363]
    assert weights.last_report_date.iloc[1] == pd.Timestamp("2018-12-30")
    np.testing.assert_allclose(result.loc["2018", "Learned"], 30)
    np.testing.assert_allclose(result.loc["2019", "Learned"], 50)
    np.testing.assert_allclose(result.loc["2020", "Learned"], 10)
    np.testing.assert_allclose(weights[MEMBERS].sum(axis=1), 1)
    assert (weights[MEMBERS] >= 0).all().all()
    with pytest.raises(ValueError):
        combine(x.iloc[1:], y)
    x.iloc[1, 1] = np.nan
    with pytest.raises(ValueError):
        combine(x, y)
