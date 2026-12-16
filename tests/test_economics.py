import numpy as np
import pandas as pd
import pytest

from economics import cost, optimal_quantile, plans, quantile_plan


def test_loss_signs_ties_and_units():
    assert cost(105, 100, 2, 7) == 10
    assert cost(95, 100, 2, 7) == 35
    assert cost(0, 0, 2, 7) == 0
    np.testing.assert_equal(cost([0, 5, 10], 5, 2, 7), [35, 0, 10])


@pytest.mark.parametrize("args", [
    (-1, 2, 1, 1), (5, -2, 1, 1), (np.nan, 1, 1, 1), (1, 2, np.inf, 1),
    (1, 2, 0, 0), (0, 2, 1, -1), (True, 1, 1, 1), ([], [], 1, 2),
    ([1, 2], [1], 1, 2),
])
def test_bad_inputs(args):
    with pytest.raises(ValueError):
        cost(*args)


@pytest.mark.parametrize("co,cu", [(1, 0), (0, 1), (1, 1), (1, 2), (1, 5), (1, 10)])
def test_quantile_minimizes_empirical_loss(co, cu):
    scenarios = np.array([5, 7, 7, 10, 13, 20])
    chosen = quantile_plan(10, scenarios-10, co, cu)
    assert optimal_quantile(co, cu) == pytest.approx(cu/(cu+co))
    assert cost(chosen, scenarios, co, cu).sum() == min(
        cost(q, scenarios, co, cu).sum() for q in range(22))


def test_quantile_edges():
    assert quantile_plan(1, [-10, -5], 1, 1) == 0
    assert quantile_plan(10, [-1, 5], 1, 1) == 9
    for errors in ([], [1, np.nan], [[1, 2]]):
        with pytest.raises(ValueError):
            quantile_plan(10, errors, 1, 2)


def test_cutoff_missing_day_and_warmup():
    raw = pd.Series(np.arange(50.) + 100, index=pd.date_range("2020-01-01", periods=50))
    raw.iloc[10] = np.nan
    issued = plans(raw, 1, 5)
    assert issued.Quantile.iloc[:34].isna().all()
    assert issued.Quantile.iloc[34] == 134
    assert issued.Central.iloc[12] == 109
    assert issued.Reserve.iloc[34] == pytest.approx(132*1.05)
    raw.iloc[33:] = 90000
    pd.testing.assert_frame_equal(issued.iloc[:35], plans(raw, 1, 5).iloc[:35])
    with pytest.raises(ValueError):
        plans(raw, 1, 1, margin=-.1)


def test_economic_sample_intersects_all_strategies_and_aligns_by_date():
    from pathlib import Path
    from runpy import run_path

    script = Path(__file__).resolve().parents[1] / "scripts/11_economic_simulation.py"
    summarize = run_path(str(script))["summarize"]
    days = pd.date_range("2023-01-01", periods=4)
    paths = pd.concat({r: pd.DataFrame({"Central": [100]*4, "Reserve": [105]*4,
                                        "Quantile": [110]*4}, index=days, dtype=float)
                       for r in (1, 2, 5, 10)}, axis=1)
    paths.loc[days[1], (10, "Quantile")] = np.nan
    measured = pd.Series([100, 500, np.nan, 110], index=days)
    scores = summarize(paths, measured.iloc[::-1])
    assert len(scores) == 12 and scores.n.eq(2).all()
    central = scores.loc[scores.strategy == "Central"]
    assert central.total_cost_units.tolist() == [10, 20, 50, 100]
    assert central.exceedance_pct.eq(50).all()
    assert scores.loc[scores.strategy == "Quantile", "exceedances"].eq(0).all()
    with pytest.raises(ValueError, match="No common"):
        summarize(paths, measured * np.nan)
