"""Run Phase II-A/B without reading beyond December 2022."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import read_calendar
from phase_ii import evaluate, forecast


def main():
    data = ROOT / "data/processed"
    reports = ROOT / "reports"
    loads = read_calendar(data / "electricity_clean.csv", ["peak_met_raw_mw", "peak_met_qc_mw"])
    daily, folds, complete = forecast(loads.peak_met_raw_mw)
    results = evaluate(daily, loads.peak_met_qc_mw, complete)
    daily["observed_mw"] = loads.peak_met_qc_mw
    daily["complete_core"] = complete
    daily.to_csv(data / "phase_ii_predictions.csv")
    folds.to_csv(reports / "phase_ii_folds.csv", index=False)
    results.to_csv(reports / "phase_ii_results.csv", index=False)
    print(folds.to_string(index=False))
    print(results.loc[results.period == "Pooled"].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
