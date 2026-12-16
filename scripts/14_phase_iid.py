"""Run the development-only Phase II-D comparison after Phase II-B and II-C."""
from pathlib import Path
import sys

import pandas as pd
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import read_calendar
from phase_ii import evaluate
from phase_iid import forecast


def main():
    data = ROOT / "data/processed"
    reports = ROOT / "reports"
    loads = read_calendar(data / "electricity_clean.csv", ["peak_met_raw_mw", "peak_met_qc_mw"])
    with threadpool_limits(limits=2):
        daily, folds, complete = forecast(loads.peak_met_raw_mw)
    prior_folds = pd.read_csv(reports / "phase_ii_folds.csv", parse_dates=["first_label", "last_label"])
    expanding = folds.loc[folds.window == "Expanding", prior_folds.columns].reset_index(drop=True)
    pd.testing.assert_frame_equal(expanding, prior_folds, check_dtype=False)
    audit = daily.assign(observed_mw=loads.peak_met_qc_mw, complete_core=complete)
    shared = ["Persistence", "observed_mw", "complete_core"]
    for stage in ("phase_ii", "phase_iic"):
        prior = pd.read_csv(data / f"{stage}_predictions.csv", index_col="date", parse_dates=["date"])
        pd.testing.assert_frame_equal(audit[shared], prior[shared], check_freq=False, check_exact=True)
        for col in prior.filter(regex=" / Extended$"):
            new = col.replace(" / Extended", " / Expanding")
            pd.testing.assert_series_equal(daily[new], prior[col], check_names=False,
                                           check_freq=False, rtol=0, atol=1e-5)
    scores = evaluate(daily, loads.peak_met_qc_mw, complete)
    scores[["learner", "window"]] = scores.model.str.split(" / ", expand=True)
    scores["window"] = scores.window.fillna("Reference")
    audit.to_csv(data / "phase_iid_predictions.csv")
    scores.to_csv(reports / "phase_iid_results.csv", index=False)
    folds.to_csv(reports / "phase_iid_folds.csv", index=False)
    print(scores.loc[scores.period == "Pooled", ["model","n","mape_pct","mae_mw"]]
          .sort_values("mape_pct").round(4).to_string(index=False))


if __name__ == "__main__":
    main()
