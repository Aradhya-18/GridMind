"""Daily rolling-origin evaluation of three fixed Set A forecasting rules."""

import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIRST = pd.Timestamp("2014-01-01")
LAST = pd.Timestamp("2022-12-31")
TARGET = "peak_load_mw"
# (Set A input, age in days of oldest required observation)
RULES = {
    "Two-day lag": ("safe_load_lag_2d_mw", 2),
    "Seven-day lag": ("safe_load_lag_7d_mw", 7),
    "Seven-day rolling mean": ("safe_load_mean_7d_mw", 8),
}


def forecasts(path):
    rows = []
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if not "2014-01-01" <= row["date"] <= "2022-12-31":
                continue
            day = pd.Timestamp(row["date"])
            issue = day.tz_localize("Asia/Kolkata") - pd.Timedelta(hours=6)
            result = {"date": day, "issued_at_ist": issue}
            for rule, (field, oldest) in RULES.items():
                eligible = day - pd.Timedelta(days=oldest) >= FIRST
                result[rule] = float(row[field]) if eligible and row[field] else None
            result[TARGET] = float(row[TARGET]) if row[TARGET] else None
            rows.append(result)
    daily = pd.DataFrame(rows).set_index("date")
    if not daily.index.equals(pd.date_range(FIRST, LAST)):
        raise ValueError("Expected one chronological row for every development date")
    return daily


def scores(frame):
    matched = frame.dropna(subset=[TARGET, *RULES])
    result = []
    for rule in RULES:
        errors = matched[rule] - matched[TARGET]
        result.append(dict(rule=rule, scored=len(errors),
                           available=int((frame[rule].notna() & frame[TARGET].notna()).sum()),
                           mae_mw=errors.abs().mean(), rmse_mw=(errors**2).mean()**0.5))
    return pd.DataFrame(result)


def main():
    daily = forecasts(ROOT / "data/processed/gridmind_dataset.csv")
    daily["common_score_day"] = daily[[TARGET, *RULES]].notna().all(axis=1)
    daily.to_csv(ROOT / "data/processed/baseline_forecasts_dev.csv")
    pooled = scores(daily)
    lines = ["# Next-day peak-load baselines", "",
             f"Daily walk-forward evaluation across {len(daily):,} target dates in 2014–2022. "
             f"{daily[TARGET].count():,} had a QC peak-load label. "
             f"All three methods could be scored on {pooled.scored.iloc[0]:,} of these dates.", "",
             "At 6 PM IST on D−1 each rule copies its named Set A value for D. The lag rules use the original reported peak on D−2 or D−7. "
             "The rolling rule averages seven consecutive daily peaks, D−8 through D−2 inclusive. "
             "These rules have no coefficients to fit. The issue date advances one day at a time and eligible history updates at each step. "
             "Availability of the D−2 report by issuance is assumed because publication timestamps are missing. "
             "Only history from 2014 onward is eligible. Missing inputs and targets stay blank. The 2023–2024 holdout is reserved.", "",
             "MAE is the average size of a miss, ignoring its direction. RMSE squares each miss, averages the squares, then takes the square root. "
             "That gives larger misses more weight. Both are in MW and smaller is better. The pooled scores weight each common date equally. "
             "The available column also counts individual scorable days outside the common sample.", "",
             "| Period | Rule | Available | Common scored | MAE (MW) | RMSE (MW) |",
             "|---|---|---:|---:|---:|---:|"]
    def append(period, stats):
        for row in stats.itertuples():
            lines.append(f"| {period} | {row.rule} | {row.available} | {row.scored} | {row.mae_mw:.2f} | {row.rmse_mw:.2f} |")
    append("2014–2022", pooled)
    for year, group in daily.groupby(daily.index.year):
        append(year, scores(group))
    (ROOT / "reports/baseline_validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(pooled.to_string(index=False))


if __name__ == "__main__":
    main()
