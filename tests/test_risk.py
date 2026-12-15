import numpy as np
import pandas as pd
import pytest

from risk import exceedance_fraction, scenario_shares, seasonal_thresholds
from uncertainty import persistence_intervals


def load_series():
    return pd.Series(1000. + np.arange(410) ** 2, index=pd.date_range("2019-01-01", periods=410))


def test_interval_order_and_exact_rank():
    raw = load_series()
    bands = persistence_intervals(raw, (80, 90))
    assert bands.lower_90_mw.iloc[:32].isna().all()
    values = bands.dropna()
    assert (values.lower_90_mw <= values.lower_80_mw).all()
    assert (values.lower_80_mw <= values.persistence_mw).all()
    assert (values.persistence_mw <= values.upper_80_mw).all()
    assert (values.upper_80_mw <= values.upper_90_mw).all()
    errors = sorted(raw.iloc[i] - raw.iloc[i-2] for i in range(409-366, 409-1))
    assert values.upper_90_mw.iloc[-1] == raw.iloc[-3] + errors[int(np.ceil(366*.9))-1]


def test_monotone_strict_exceedance():
    fractions = [exceedance_fraction(100, [-10, 0, 20, 20], limit)
                 for limit in [50, 90, 100, 120, 121]]
    assert fractions == [1, .75, .5, 0, 0]


def test_risk_and_reference_only_use_available_history():
    raw = load_series()
    day = raw.index[400]
    dates = pd.DatetimeIndex([day])
    limits = pd.DataFrame({"capacity": [raw.iloc[398] + 1000]}, index=dates)
    errors = [raw.iloc[i] - raw.iloc[i-2] for i in range(34, 399)]
    expected = sum(e > 1000 for e in errors) / 365
    before = seasonal_thresholds(raw, dates)
    raw.iloc[399:] = 1234567
    assert scenario_shares(raw, limits).at[day, "capacity"] == pytest.approx(expected)
    pd.testing.assert_series_equal(before, seasonal_thresholds(raw, dates))


@pytest.mark.parametrize("bad", [0, -1, np.inf, np.nan, True, "100"])
def test_invalid_limits_or_forecasts(bad):
    with pytest.raises(ValueError):
        exceedance_fraction(100, [1], bad)
    with pytest.raises(ValueError):
        exceedance_fraction(bad, [1], 100)


@pytest.mark.parametrize("errors", [[], [1, np.nan], [np.inf], [[0]]])
def test_invalid_errors(errors):
    with pytest.raises(ValueError):
        exceedance_fraction(100, errors, 100)


def test_invalid_interval_inputs():
    raw = load_series()
    for level in (0, 100, -10, .8):
        with pytest.raises(ValueError):
            persistence_intervals(raw, (level,))
    with pytest.raises(ValueError):
        persistence_intervals(raw.drop(raw.index[10]))
    raw.iloc[10] = np.inf
    with pytest.raises(ValueError):
        persistence_intervals(raw)
