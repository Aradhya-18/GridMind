"""Replay frozen plans on development dates or, with --final, the final calendar."""

import argparse
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import read_calendar
from economics import cost, optimal_quantile, plans

RATIOS = (1, 2, 5, 10)
MARGIN = .05


def decisions(raw):
    return pd.concat({r: plans(raw, 1, r, MARGIN) for r in RATIOS}, axis=1)


def summarize(choices, outcomes):
    measured = outcomes.reindex(choices.index)
    days = choices.dropna().index.intersection(measured.dropna().index)
    if days.empty:
        raise ValueError("No common evaluation dates")
    peak = measured.loc[days].to_numpy()
    results = []
    for r in RATIOS:
        frame = choices.loc[days, r]
        base = cost(frame.Central, peak, 1, r).sum()
        for name, series in frame.items():
            planned = series.to_numpy()
            total = cost(planned, peak, 1, r).sum()
            results.append(dict(strategy=name, co_cu_per_mw_event=1, cu_cu_per_mw_event=r,
                                ratio=r, quantile=optimal_quantile(1, r) if name=="Quantile" else None,
                                margin=MARGIN if name=="Reserve" else None,
                                n=len(days), total_cost_units=total,
                                mean_excess_mw=(series-peak).clip(lower=0).mean(),
                                mean_insufficient_mw=(peak-series).clip(lower=0).mean(),
                                exceedances=int((peak > planned).sum()),
                                exceedance_pct=100*(peak > planned).mean(),
                                relative_cost_pct=100*total/base if base else None))
    return pd.DataFrame(results)


def simulate(history):
    choices = decisions(history.peak_met_raw_mw).loc["2021":"2022"]
    return summarize(choices, history.peak_met_qc_mw)


def final_simulation(source):
    test = pd.read_csv(ROOT / "reports/test_predictions.csv", parse_dates=["date"],
                       index_col="date", usecols=["date", "Persistence", "peak_load_mw", "matched"])
    if not test.index.equals(pd.date_range("2023-01-01", "2024-04-28")):
        raise ValueError("Unexpected final calendar")
    raw = pd.read_csv(source, parse_dates=["date"], index_col="date",
                      usecols=["date", "peak_met_raw_mw"]).peak_met_raw_mw
    choices = decisions(raw.loc["2014":test.index.max()]).loc[test.index]
    pd.testing.assert_series_equal(choices[1, "Central"], test.Persistence, check_names=False)
    all_days = summarize(choices, test.peak_load_mw)
    matched = summarize(choices.loc[test.matched], test.peak_load_mw)
    return pd.concat([all_days.assign(sample="Eligible"), matched.assign(sample="Matched")],
                     ignore_index=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="Score the archived final dates")
    source = ROOT / "data/processed/electricity_clean.csv"
    if parser.parse_args().final:
        result = final_simulation(source)
        output = "final_economic_simulation.csv"
    else:
        result = simulate(read_calendar(source, ["peak_met_raw_mw", "peak_met_qc_mw"]))
        output = "economic_simulation.csv"
    result.to_csv(ROOT / "reports" / output, index=False)
    print(result.round(3).to_string(index=False))
