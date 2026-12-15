"""Score the existing rolling intervals against the frozen final-test predictions."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from uncertainty import persistence_intervals, summarize


def main():
    reports = ROOT / "reports"
    predictions = pd.read_csv(reports / "test_predictions.csv", parse_dates=["date"],
                              index_col="date", usecols=["date", "Persistence", "peak_load_mw",
                                                        "matched", "high_load"])
    raw = pd.read_csv(ROOT / "data/processed/electricity_clean.csv", parse_dates=["date"],
                      index_col="date", usecols=["date", "peak_met_raw_mw"])
    intervals = persistence_intervals(raw.peak_met_raw_mw.loc["2014":predictions.index.max()])
    daily = predictions.join(intervals, validate="one_to_one")
    pd.testing.assert_series_equal(daily.Persistence, daily.persistence_mw, check_names=False)
    rows = []
    for sample, frame in [("Matched final dates", daily.loc[daily.matched]),
                          ("All measured dates", daily.dropna(subset=["peak_load_mw"]))]:
        for group, subset in [("Overall", frame), ("High load", frame.loc[frame.high_load.eq(True)])]:
            for level in (80, 95):
                rows.append(dict(sample=sample, group=group, nominal_pct=level, **summarize(subset, level)))
    results = pd.DataFrame(rows)
    results.to_csv(reports / "final_persistence_interval_results.csv", index=False)
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
