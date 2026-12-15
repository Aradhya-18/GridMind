import numpy as np
import pandas as pd
import pytest

from uncertainty import persistence_intervals, summarize


def test_rank_window_latency_and_nesting():
    dates = pd.date_range("2016-01-01", periods=410)
    raw = pd.Series(np.arange(410, dtype=float) ** 2, index=dates)
    raw.iloc[200] = np.nan
    out = persistence_intervals(raw)
    i = 400
    # Independent walk over the 365 eligible target days and their older inputs.
    errors = sorted(abs(raw.iloc[j] - raw.iloc[:j-1].dropna().iloc[-1])
                    for j in range(i-366, i-1) if pd.notna(raw.iloc[j]))
    assert len(errors) == out.iloc[i].past_error_count == 364
    for pct in (80, 95):
        half = errors[int(np.ceil((len(errors)+1)*pct/100))-1]
        assert out.iloc[i][f"lower_{pct}_mw"] == raw.iloc[i-2] - half
        assert out.iloc[i][f"upper_{pct}_mw"] == raw.iloc[i-2] + half
    assert out.iloc[:32].lower_80_mw.isna().all()
    assert out.iloc[i].lower_95_mw <= out.iloc[i].lower_80_mw
    raw.iloc[i-1:] = -12345
    pd.testing.assert_series_equal(out.iloc[i], persistence_intervals(raw).iloc[i])


def test_coverage_counts_boundaries_and_ignores_missing():
    frame = pd.DataFrame({"peak_load_mw": [1, 4, 6, np.nan], "lower_80_mw": [1, 2, 1, 0],
                          "upper_80_mw": [3, 4, 5, 100]})
    assert summarize(frame, 80) == pytest.approx(dict(n=3, covered=2, coverage_pct=200/3, mean_width_mw=8/3))
