import numpy as np
import pandas as pd
import pytest

from baselines import fit_regressions, metrics, rule_forecasts


def test_signed_errors_and_percentages():
    # Errors +10 and -20 MW: both misses are 10% of their respective labels.
    assert metrics([100, 200], [110, 180]) == pytest.approx(
        dict(n=2, mae_mw=15, rmse_mw=np.sqrt(250), mape_pct=10, bias_mw=-5))
    with pytest.raises(ValueError):
        metrics([0], [10])


def test_daily_rule_boundaries_and_gaps():
    load = pd.Series(np.arange(12, dtype=float), index=pd.date_range("2020-01-01", periods=12))
    row = rule_forecasts(load).iloc[-1]
    assert row.tolist() == [9, 4, 6]
    load.iloc[9] = np.nan
    load.iloc[10:] = 999
    row = rule_forecasts(load).iloc[-1]
    assert row["Persistence"] == 8 and row["Seasonal naive"] == 4
    assert pd.isna(row["Moving average"])


def test_regression_against_closed_form():
    x = pd.DataFrame({"lag": [1., 2., 3.]})
    y = 10 + 2 * x.lag
    linear, ridge = fit_regressions(x, y).values()
    future = pd.DataFrame({"lag": [4.]})
    assert linear.predict(future)[0] == pytest.approx(18)
    # For one standardized predictor, sum(z²)=3. Ridge shrinks the OLS slope
    # by 3/(3+alpha), while both fitted lines pass through the training means.
    assert ridge.predict(future)[0] == pytest.approx(14 + (18 - 14) * 3/4)
