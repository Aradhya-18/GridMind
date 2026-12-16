"""Compare residual learners using only Phase II development dates."""
from pathlib import Path
import sys

import pandas as pd
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import read_calendar
from phase_ii import evaluate, forecast
from phase_iic import candidates


def main():
    data = ROOT / "data/processed"
    reports = ROOT / "reports"
    loads = read_calendar(data / "electricity_clean.csv", ["peak_met_raw_mw", "peak_met_qc_mw"])
    with threadpool_limits(limits=2):
        daily, folds, complete = forecast(loads.peak_met_raw_mw, candidates)
    daily["observed_mw"] = loads.peak_met_qc_mw
    daily["complete_core"] = complete
    # Check the archived Phase II-B population before scoring any candidate.
    prior = pd.read_csv(data / "phase_ii_predictions.csv", parse_dates=["date"], index_col="date")
    prior_folds = pd.read_csv(reports / "phase_ii_folds.csv", parse_dates=["first_label", "last_label"])
    pd.testing.assert_frame_equal(folds, prior_folds, check_dtype=False)
    shared = ["Persistence", "observed_mw", "complete_core"]
    pd.testing.assert_frame_equal(daily[shared], prior[shared], check_freq=False, check_exact=True)
    daily["Elastic Net / Extended"] = prior["Elastic Net / Extended"]
    results = evaluate(daily.drop(columns=shared[1:]), loads.peak_met_qc_mw, complete)
    daily.to_csv(data / "phase_iic_predictions.csv")
    results.to_csv(reports / "phase_iic_results.csv", index=False)
    print(results.loc[results.period == "Pooled"].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
