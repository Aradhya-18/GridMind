from pathlib import Path
import runpy

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EDA = runpy.run_path(str(ROOT / "scripts/04_explore_data.py"))


def test_period_filter_precedes_numeric_parsing(tmp_path):
    dates = pd.date_range("2013-12-31", "2023-01-01")
    fixture = pd.DataFrame({"date": dates.strftime("%Y-%m-%d")})
    for col in [EDA["Y"], *EDA["WEATHER"], EDA["LAG"]]:
        fixture[col] = "1"
        fixture.loc[[0, len(fixture) - 1], col] = "out-of-scope"
    path = tmp_path / "dates.csv"
    fixture.to_csv(path, index=False)
    dev = EDA["read_dev"](path)
    assert len(dev) == 3287 and dev.index.min().year == 2014 and dev.index.max().year == 2022
    assert dev[EDA["LAG"]].iloc[:2].isna().all()


def test_exported_counts_and_nested_comparisons():
    dev = EDA["read_dev"](ROOT / "data/processed/gridmind_dataset.csv")
    summary = pd.read_csv(ROOT / "reports/eda_summary.csv")
    annual = summary[summary.section == "annual"]
    windows = summary[summary.section.str.startswith("seasonal_window_")]
    assert len(windows) == 12
    assert set(summary.loc[summary.period == "COVID", "group"].astype(int)) == {2020, 2021}
    assert (windows.period.eq("COVID") == windows.group.astype(int).isin([2020, 2021])).all()
    assert not summary.section.str.startswith("covid_").any()
    assert annual.n.sum() == dev.peak_load_mw.count()
    assert np.isclose(np.average(annual.value, weights=annual.n), dev.peak_load_mw.mean())
    fits = summary[(summary.section == "temperature_fit") & (summary.metric == "r2")]
    assert fits.n.nunique() == 1
    for name in ["Raw", "Adjusted"]:
        scores = fits[fits.group.str.startswith(name)].set_index("group").value
        assert scores[name+"_baseline"] <= scores[name+"_straight"] <= scores[name+"_bent"]
