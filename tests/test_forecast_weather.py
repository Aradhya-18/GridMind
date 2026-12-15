from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from forecast_weather import CITIES, SINGLE, cutoff, daily_means, design, eligible_temperature, issue_prediction

DAY = date(2022, 7, 2)


def fixture():
    # Only test values; deliberately includes hours either side of the local day.
    times = pd.date_range("2022-07-01T18:00", periods=26, freq="h")
    lat, lon = CITIES["jaipur"]
    return dict(endpoint=SINGLE, params=dict(models="gfs_global", run="2022-07-01T00:00",
                                             latitude=lat, longitude=lon),
                received_utc="2022-07-01T12:29:59+00:00", response=dict(
                    utc_offset_seconds=0, hourly_units={"temperature_2m": "°C"},
                    hourly=dict(time=times.strftime("%Y-%m-%dT%H:%M").tolist(),
                                temperature_2m=list(range(26)))))


def test_cutoff_and_local_day():
    assert cutoff(DAY) == datetime(2022, 7, 1, 12, 30, tzinfo=timezone.utc)
    assert eligible_temperature(fixture(), "jaipur", DAY) == np.mean(range(1, 25))
    rec = fixture()
    rec["response"]["hourly"]["temperature_2m"][12] = None
    assert pd.isna(daily_means(rec).at[pd.Timestamp(DAY)])
    with pytest.raises(ValueError):
        eligible_temperature(rec, "jaipur", DAY)


def test_late_receipt_and_mixed_runs_rejected():
    for delay in (0, 1):
        rec = fixture()
        rec["received_utc"] = (cutoff(DAY) + timedelta(seconds=delay)).isoformat()
        with pytest.raises(ValueError):
            eligible_temperature(rec, "jaipur", DAY)
    rec = fixture()
    rec["endpoint"] = "https://previous-runs-api.open-meteo.com/v1/forecast"
    with pytest.raises(ValueError):
        eligible_temperature(rec, "jaipur", DAY)


def test_identical_hinge_schema():
    x = design(pd.Series([7000, 7100]), pd.Series([20, 30]))
    assert x.above_25_c.tolist() == [0, 5]


def test_live_prediction_requires_timely_complete_load():
    from unittest.mock import Mock
    model = Mock()
    model.predict.return_value = [4321.0]
    d2 = DAY - timedelta(days=2)
    when = cutoff(DAY) - timedelta(minutes=1)
    assert issue_prediction(model, fixture(), DAY, d2, 4100, when) == 4321.0
    pd.testing.assert_frame_equal(model.predict.call_args.args[0],
                                  design(pd.Series([4100]), pd.Series([12.5])))
    for day, receipt in [(d2, cutoff(DAY)), (d2, when - timedelta(days=2)),
                         (d2 + timedelta(days=1), when)]:
        with pytest.raises(ValueError):
            issue_prediction(model, fixture(), DAY, day, 4100, receipt)


def test_capture_uses_older_cached_run_during_outage(tmp_path, monkeypatch):
    import importlib.util
    import json
    from pathlib import Path
    from urllib.error import URLError
    from urllib.parse import urlencode

    script = Path(__file__).resolve().parents[1] / "scripts/07_download_archived_forecasts.py"
    spec = importlib.util.spec_from_file_location("collector", script)
    collector = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(collector)

    class Clock(datetime):
        @classmethod
        def now(cls, tz):
            return datetime(2022, 7, 1, 12, 29, 59, tzinfo=tz)

    monkeypatch.setattr(collector, "datetime", Clock)
    monkeypatch.setattr(collector, "RAW", tmp_path)
    run = "2022-06-30T00:00"
    for city in CITIES:
        params = dict(collector.params(city, "gfs_global", "temperature_2m"), run=run, forecast_days=5)
        record = dict(fixture(), params=params, url=SINGLE + "?" + urlencode(params))
        path = tmp_path / f"trial_{DAY}_{city}_2022-06-30.json"
        path.write_text(json.dumps(record), encoding="utf-8")

    def offline(url, timeout):
        raise URLError("offline")

    monkeypatch.setattr("forecast_weather.urlopen", offline)
    monkeypatch.setattr("forecast_weather.sleep", lambda _: None)
    collector.capture(DAY)
