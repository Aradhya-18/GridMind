import csv
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT / "scripts/05_baseline_forecasts.py"))


def test_forecasts_match_independent_calendar_history():
    data = ROOT / "data/processed"
    daily = module["forecasts"](data / "gridmind_dataset.csv")
    with (data / "electricity_clean.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if "2014-01-01" <= r["date"] <= "2022-12-31"]
    raw = pd.Series([float(r["peak_met_raw_mw"] or "nan") for r in rows],
                    index=pd.to_datetime([r["date"] for r in rows]))
    for name, expected in [("Two-day lag", raw.shift(2)), ("Seven-day lag", raw.shift(7)),
                           ("Seven-day rolling mean", raw.shift(2).rolling(7).mean())]:
        pd.testing.assert_series_equal(daily[name], expected, check_names=False)
    assert daily.issued_at_ist.iloc[-1].isoformat() == "2022-12-30T18:00:00+05:30"


def test_scores_use_common_dates():
    sample = pd.DataFrame({"peak_load_mw": [10, 20, 500],
                           **{k: [7, 24, 0] for k in module["RULES"]}})
    sample.loc[2, "Seven-day rolling mean"] = np.nan
    out = module["scores"](sample)
    assert out.scored.tolist() == [2, 2, 2]
    assert out.available.tolist() == [3, 3, 2]
    assert out.mae_mw.tolist() == [3.5] * 3
    assert out.rmse_mw.tolist() == pytest.approx([np.sqrt(12.5)] * 3)
