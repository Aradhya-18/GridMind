"""Calibrate sequentially and evaluate only 2021–2022 interval forecasts."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, development
from uncertainty import persistence_intervals, summarize


def main():
    data = ROOT / "data/processed"
    raw = development(data / "electricity_clean.csv", ["peak_met_raw_mw"]).iloc[:, 0]
    scores = development(data / "gridmind_dataset.csv", ["peak_load_mw", *FEATURES])
    daily = persistence_intervals(raw).loc["2021":"2022"].copy()
    daily["peak_load_mw"] = scores.peak_load_mw
    daily["common_baseline_date"] = scores.notna().all(axis=1)
    rows = []
    for sample, frame in [("all labelled days", daily),
                          ("common baseline dates", daily[daily.common_baseline_date])]:
        for period, group in [("2021–2022", frame), *frame.groupby(frame.index.year)]:
            for level in (80, 95):
                rows.append(dict(sample=sample, period=period, nominal_pct=level, **summarize(group, level)))
    results = pd.DataFrame(rows)
    daily.to_csv(data / "persistence_intervals_validation.csv")
    reports = ROOT / "reports"
    results.to_csv(reports / "persistence_interval_results.csv", index=False)
    lines = ["# How uncertain is the next-day persistence forecast?", "",
             "At 6 PM IST on D−1, persistence predicts the latest original peak available through D−2. "
             "For each past forecast, its absolute error is the distance in MW between that forecast and its original reported peak. "
             "On day D we use only errors for D−366 through D−2 (365 calendar days). "
             "This assumes D−2 reports have arrived by issuance. Historical publication times are unavailable.", "",
             "Sort the available errors from smallest to largest. For nominal coverage p and n errors, take error number "
             "ceil((n+1) × p), counting from one. Add and subtract that error from the point forecast. "
             "This one-year window was fixed before scoring. It adapts as new errors arrive and requires at least 30 observations. "
             "Missing reports contribute no error. Only original reports calibrate intervals; revised QC peaks are used for scoring.", "",
             "Coverage is the percentage of measured peaks between the two endpoints, including ties. Width is upper minus lower in MW. "
             "The reported width is averaged over the same scored days. The common-date subset allows comparison with the five-model baseline. "
             "Nominal levels are targets: dependence between days and changes in load can shift observed coverage.", "",
             "| Sample | Period | Target | Covered / scored | Coverage | Mean width (MW) |",
             "|---|---|---:|---:|---:|---:|"]
    for r in results.itertuples():
        lines.append(f"| {r.sample} | {r.period} | {r.nominal_pct}% | {r.covered}/{r.n} | {r.coverage_pct:.2f}% | {r.mean_width_mw:,.1f} |")
    (reports / "persistence_uncertainty.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
