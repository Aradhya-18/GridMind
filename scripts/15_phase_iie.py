"""Run Phase II-E using the previously saved Phase II-D development forecasts."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import metrics, read_calendar
from phase_ii import evaluate
from phase_iie import MEMBERS, combine


def main():
    data, reports = ROOT / "data/processed", ROOT / "reports"
    raw = read_calendar(data / "electricity_clean.csv", ["peak_met_raw_mw", "peak_met_qc_mw"])
    prior = pd.read_csv(data / "phase_iid_predictions.csv", index_col="date", parse_dates=["date"],
                        usecols=["date", *MEMBERS, "observed_mw", "complete_core"])
    qc = raw.peak_met_qc_mw.loc["2018":]
    pd.testing.assert_series_equal(qc, prior.observed_mw, check_names=False, check_freq=False)
    errors = prior.loc[qc.gt(0), MEMBERS].sub(qc[qc.gt(0)], axis=0)
    correlations = errors.corr()
    print(correlations.round(4).to_string())
    daily, weights = combine(prior, raw.peak_met_raw_mw)
    results = evaluate(daily, qc, prior.complete_core)
    later = daily.loc[(daily.index.year >= 2019) & qc.gt(0)]
    extra = []
    for model, values in later.items():
        extra.append(dict(period="2019-22", model=model, **metrics(qc.loc[later.index], values)))
    for row in extra:
        row["mae_gain_mw"] = extra[0]["mae_mw"] - row["mae_mw"]
    results = pd.concat([results, pd.DataFrame(extra)], ignore_index=True)
    previous = pd.read_csv(reports / "phase_iid_results.csv")
    for model in MEMBERS:
        cols = ["n", "mae_mw", "mape_pct"]
        base = previous.loc[previous.model == model].set_index("period")[cols]
        check = results.loc[results.model == model].set_index("period").loc[base.index, cols]
        np.testing.assert_allclose(check, base, rtol=1e-10)
    daily.assign(observed_mw=qc, complete_core=prior.complete_core).to_csv(data / "phase_iie_predictions.csv")
    weights.to_csv(reports / "phase_iie_weights.csv", index=False)
    correlations.to_csv(reports / "phase_iie_correlations.csv")
    results.to_csv(reports / "phase_iie_results.csv", index=False)
    print(results.loc[results.period.isin(["Pooled","2019-22"]), ["period","model","n","mape_pct","mae_mw"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
