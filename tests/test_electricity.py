"""Compare the saved daily CSV to independent reads of the archived inputs."""

from pathlib import Path
import runpy

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/electricity"


@pytest.fixture(scope="module")
def daily():
    return pd.read_csv(ROOT / "data/processed/electricity_clean.csv",
                       parse_dates=["date"], index_col="date")


def test_daily_calendar(daily):
    assert daily.index.is_unique
    assert daily.index.is_monotonic_increasing
    assert daily.index.equals(pd.date_range("2013-01-01", "2024-04-28"))


@pytest.mark.parametrize(("stem", "field"), [
    ("peak_met_MW", "peak_met_raw_mw"),
    ("corrected_peak_met_MW", "peak_met_qc_mw"),
    ("peak_unmet_MW", "peak_unmet_raw_mw"),
    ("daily_energy_met_MU", "energy_met_raw_mu"),
    ("corrected_daily_energy_met_MU", "energy_met_qc_mu"),
])
def test_units_and_values_from_source(daily, stem, field):
    # The source filename declares the unit. Compare independently for every date.
    assert field.rsplit("_", 1)[1] == stem.rsplit("_", 1)[1].lower()
    raw = pd.read_csv(RAW / f"{stem}.csv", parse_dates=["Date"])
    pairs = raw[["Date", "Rajasthan"]].drop_duplicates()
    consistent = pairs.drop_duplicates("Date", keep=False).set_index("Date").Rajasthan
    pd.testing.assert_series_equal(daily[field], consistent.reindex(daily.index),
                                   check_names=False, check_exact=True)


def test_target_is_corrected_supplied_peak(daily):
    module = runpy.run_path(str(ROOT / "scripts/01_clean_electricity.py"))
    target = module["TARGET"]
    assert target == "peak_met_qc_mw"
    assert daily.loc["2020-03-06", target] == 11424.5
    assert daily.loc["2020-03-06", "peak_met_raw_mw"] == 8918
    assert pd.isna(daily.loc["2013-01-08", target])  # absent date
    assert pd.isna(daily.loc["2014-04-28", target])  # conflicting reports
    assert daily.loc["2013-01-01", "peak_unmet_raw_mw"] == 0
