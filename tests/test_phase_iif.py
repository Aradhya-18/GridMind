from datetime import date, timedelta
import numpy as np
import pandas as pd
import pytest

from forecast_weather import CITIES, PREVIOUS, SINGLE, cutoff
from phase_iif import features, replay, verified_features


def test_feature_changes_are_calendar_based():
    idx = pd.date_range("2019-01-01", periods=4)
    weather = pd.DataFrame({city: [23., 31., 29., 24.] for city in CITIES}, index=idx)
    assert features(weather).iloc[2].tolist() == [29, 4, 6, 4]
    weather.loc[idx[0], "jaipur"] = np.nan
    assert pd.isna(features(weather).change_c.iloc[2])
    with pytest.raises(ValueError):
        features(weather.drop(idx[1]))


def test_named_runs_and_deadline():
    day = date(2021, 6, 3)
    old = day-timedelta(days=2)
    records = {}
    for d in (day, old):
        times = pd.date_range(str(d), periods=24, freq="h")-pd.Timedelta(hours=5)
        records[d] = {city: dict(endpoint=SINGLE, received_utc=(cutoff(d)-timedelta(hours=1)).isoformat(),
            params=dict(models="gfs_global", latitude=lat, longitude=lon,
                        run=str(d-timedelta(days=1))+"T00:00"),
            response=dict(utc_offset_seconds=0, hourly_units={"temperature_2m":"°C"},
                          hourly=dict(time=times.astype(str).tolist(),
                                      temperature_2m=[27 if d == day else 23]*24)))
            for city, (lat, lon) in CITIES.items()}
    assert verified_features(day, records).iloc[0].tolist() == [27, 2, 4, 2]
    rec = records[day]["jaipur"]
    rec["endpoint"] = PREVIOUS
    with pytest.raises(ValueError):
        verified_features(day, records)
    rec["endpoint"] = SINGLE
    rec["params"]["run"] = "2021-06-02T06:00"
    with pytest.raises(ValueError, match="same run"):
        verified_features(day, records)
    rec["params"]["run"] = "2021-06-02T00:00"
    records[old]["jaipur"]["received_utc"] = cutoff(old).isoformat()
    with pytest.raises(ValueError, match="receipt"):
        verified_features(day, records)


def test_no_future_training_and_no_era_substitution():
    dates = pd.date_range("2018-01-01", "2022-12-31")
    base = pd.Series(10000., index=dates)
    raw = base + 20
    era = pd.DataFrame({city: np.arange(len(dates)) % 30 for city in CITIES}, index=dates)
    archived = era.copy()
    archived.loc["2019-01-02", "ajmer"] = np.nan
    before, folds = replay(base, raw, era, archived)
    assert (folds.last_label <= folds.cutoff).all()
    assert pd.isna(before.loc["2019-01-04", "GFS unverified"])
    raw.loc["2018-12-31":] = 999999
    era.loc["2019":] = 50
    after, _ = replay(base, raw, era, archived)
    pd.testing.assert_series_equal(before.loc["2019", "GFS unverified"],
                                   after.loc["2019", "GFS unverified"])
