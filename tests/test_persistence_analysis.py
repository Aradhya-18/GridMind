from pathlib import Path
import runpy

import numpy as np
import pandas as pd

from baselines import FEATURES, rule_forecasts

ROOT = Path(__file__).resolve().parents[1]
analysis = runpy.run_path(str(ROOT / "scripts/05_analyze_persistence.py"))


def test_calendar_stops_before_reserved_rows(tmp_path):
    path = tmp_path / "calendar.csv"
    days = pd.date_range("2013-01-01", "2022-12-31")
    with path.open("w", encoding="utf-8") as stream:
        stream.write("date,value\n")
        for day in days:
            stream.write(f"{day.date()},1\n")
        stream.write("2023-01-01,invalid\n")
    data = analysis["read_calendar"](path, ["value"])
    assert data.index.equals(pd.date_range("2014-01-01", "2022-12-31"))


def test_issuance_and_missing_window_dates():
    days = pd.date_range("2021-03-01", periods=10)
    raw = pd.Series([1, 2, 3, np.nan, 5, 6, 7, np.nan, 90, 99], index=days)
    row = analysis["history_audit"](raw).iloc[-1]
    assert row.source_age_days == 3
    assert row.missing_history_dates == "2021-03-04 2021-03-08"
    assert raw.loc[row.source_date] == rule_forecasts(raw).Persistence.iloc[-1] == 7


def test_common_dates_and_point_in_time_replay():
    read = analysis["read_calendar"]
    data = ROOT / "data/processed"
    frame = read(data / "gridmind_dataset.csv", ["peak_load_mw", *FEATURES, analysis["TEMP"], analysis["RAIN"]])
    raw = read(data / "electricity_clean.csv", ["peak_met_raw_mw"]).peak_met_raw_mw
    audit, train, _, x = analysis["reconstruct"](frame, raw)
    assert len(train) == 2016 and train.index.max() <= pd.Timestamp("2020-12-30")
    assert audit.exclusion.value_counts().to_dict() == {
        "included": 628, "missing target": 17, "missing D-2": 14,
        "missing D-7": 16, "other missing window day": 55,
    }
    assert audit.loc[x.index].source_age_days.eq(2).all()
    for day, row in audit.iterrows():
        available = raw.loc[:day - pd.Timedelta(days=2)].dropna()
        assert row.source_date == available.index[-1]
        assert row.Persistence == available.iloc[-1]
