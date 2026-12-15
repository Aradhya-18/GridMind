from pathlib import Path
from runpy import run_path

import pandas as pd
import pytest

calibration = run_path(str(Path(__file__).resolve().parents[1] / "scripts/10_final_uncertainty.py"))["calibration"]


def test_calibration_edges_and_missing_outcomes():
    shares = pd.DataFrame({"limit": [0., .2, .4, .6, .8, 1., .5]})
    observed = pd.DataFrame({"limit": [False, False, True, True, True, True, None]}, dtype="boolean")
    table = calibration(shares, observed)
    assert table.n.tolist() == [6, 1, 1, 1, 1, 2]
    assert table.hits.tolist() == [4, 0, 0, 1, 1, 2]
    assert table.iloc[0].gap_pp == pytest.approx(50 - 400 / 6)


def test_empty_bands_are_undefined():
    result = calibration(pd.DataFrame({"x": [.1]}), pd.DataFrame({"x": [False]}))
    assert result.loc[result.n == 0, "observed_pct"].isna().all()
