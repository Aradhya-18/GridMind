"""Phase II-F offline replay with development-only inputs."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import metrics, read_calendar
from forecast_weather import CITIES
from phase_iif import archived_temperatures, replay


def main():
    data = ROOT / "data/processed"
    reports = ROOT / "reports"
    load = read_calendar(data / "electricity_clean.csv", ["peak_met_raw_mw", "peak_met_qc_mw"])
    prior = pd.read_csv(data / "phase_iie_predictions.csv", index_col="date", parse_dates=["date"],
                        usecols=["date", "Equal", "observed_mw"])
    pd.testing.assert_series_equal(prior.observed_mw, load.peak_met_qc_mw.loc["2018":],
                                   check_names=False, check_freq=False)
    names = {f"{city}_temp_mean_c": city for city in CITIES}
    era = read_calendar(data / "weather_combined.csv", list(names)).rename(columns=names)
    archive = archived_temperatures(ROOT / "data/raw/forecasts")
    daily, audit = replay(prior.Equal, load.peak_met_raw_mw, era, archive)
    daily["observed_mw"] = load.peak_met_qc_mw
    eligible = daily.loc[daily.observed_mw > 0]
    samples = {"Archive overlap": eligible.dropna(),
               "Retrospective": eligible.drop(columns="GFS unverified").dropna()}
    rows = []
    for group, sample in samples.items():
        for period, frame in [("Pooled", sample), *sample.groupby(sample.index.year)]:
            for name in frame.columns.drop("observed_mw"):
                rows.append(dict(sample=group, period=period, model=name,
                                 **metrics(frame.observed_mw, frame[name])))
    scores = pd.DataFrame(rows)
    daily.to_csv(data / "phase_iif_predictions.csv")
    audit.to_csv(reports / "phase_iif_folds.csv", index=False)
    scores.to_csv(reports / "phase_iif_results.csv", index=False)
    print("GFS complete days", len(archive.dropna()), "first", archive.dropna().index.min())
    print(pd.crosstab(daily.index.year, [daily["GFS unverified"].notna(),daily.observed_mw.notna()]))
    print(audit.to_string(index=False))
    print(scores[["sample","period","model","n","mape_pct","mae_mw"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
