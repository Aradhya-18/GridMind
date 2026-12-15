"""Score the frozen persistence bands and risk scenarios without fitting."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from risk import scenario_shares, seasonal_thresholds
from uncertainty import persistence_intervals, summarize

REPORTS = ROOT / "reports"
DATA = ROOT / "data/processed"
LEVELS = (80, 90)


def calibration(shares, observed):
    rows = []
    for key in shares:
        pair = pd.concat([shares[key], observed[key]], axis=1, keys=["share", "event"]).dropna()
        for i in range(-1, 5):
            band = "Overall" if i == -1 else f"{20*i}-{20*(i+1)}%"
            group = pair if i == -1 else pair[pair.share.between(
                i/5, (i+1)/5, inclusive="both" if i == 4 else "left")]
            mean = group.share.mean()
            rate = group.event.mean() if len(group) else float("nan")
            rows.append(dict(line=key, band=band, n=len(group), hits=int(group.event.sum()),
                             mean_share_pct=100*mean, observed_pct=100*rate, gap_pp=100*(mean-rate)))
    return pd.DataFrame(rows)


def evaluate():
    test = pd.read_csv(REPORTS / "test_predictions.csv", parse_dates=["date"], index_col="date",
                       usecols=["date", "Persistence", "peak_load_mw", "matched", "high_load"])
    pd.testing.assert_index_equal(test.index, pd.date_range("2023-01-01", "2024-04-28", name="date"), check_freq=False)
    raw = pd.read_csv(DATA / "electricity_clean.csv", parse_dates=["date"], index_col="date",
                      usecols=["date", "peak_met_raw_mw"]).peak_met_raw_mw.loc["2014":test.index.max()]
    bands = persistence_intervals(raw, LEVELS).loc[test.index]
    pd.testing.assert_series_equal(bands.persistence_mw, test.Persistence, check_names=False)
    limits = pd.DataFrame(dict(protocol=13784., fixed=11840.5,
                               seasonal=seasonal_thresholds(raw, test.index), capacity=15000.),
                          index=test.index)
    shares = scenario_shares(raw, limits)
    if shares.isna().any().any() or bands.isna().any().any():
        raise ValueError("Incomplete forecasts")
    actual = test.peak_load_mw.astype("Float64")
    events = limits.lt(actual, axis=0).astype("boolean")
    events.loc[actual.isna()] = pd.NA
    high = actual.ge(limits.protocol)
    pd.testing.assert_series_equal(high.dropna(), test.high_load.dropna().astype("boolean"), check_names=False)
    daily = test.join(bands).join(limits.add_suffix("_mw")).join(shares.add_suffix("_share"))
    daily = daily.join(events.add_suffix("_exceeded"))
    rows, tables = [], []
    for name, mask in [("Matched", test.matched), ("Measured", actual.notna()),
                       ("Protocol high", high), ("Validation high", actual.ge(limits.fixed)),
                       ("2023", test.index.year == 2023), ("2024 partial", test.index.year == 2024)]:
        for level in LEVELS:
            row = summarize(daily.loc[mask], level)
            rows.append(dict(sample=name, level=level, **row, gap_pp=row["coverage_pct"]-level))
        if name in ("Matched", "Measured"):
            tables.append(calibration(shares.loc[mask], events.loc[mask]).assign(sample=name))
    return daily, pd.DataFrame(rows), pd.concat(tables, ignore_index=True)


if __name__ == "__main__":
    daily, intervals, risk = evaluate()
    daily.to_csv(DATA / "uncertainty_final.csv")
    intervals.to_csv(REPORTS / "final_uncertainty_results.csv", index=False)
    risk.to_csv(REPORTS / "final_risk_calibration.csv", index=False)
    print(intervals.round(3).to_string(index=False))
    print(risk.loc[(risk["sample"] == "Matched") | (risk.band == "Overall")].round(3).to_string(index=False))
