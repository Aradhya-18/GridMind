"""Fit the frozen proxy-weather challenger or issue an immutable shadow prediction."""

import argparse
from datetime import date, datetime, timedelta
import hashlib
import json
from pathlib import Path
import sys

import joblib
import pandas as pd
from sklearn.linear_model import LinearRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import development
from forecast_weather import UTC, cutoff, daily_means, design, issue_prediction

MODEL = ROOT / "models/experimental_jaipur_temperature.joblib"


def train():
    raw = development(ROOT / "data/processed/electricity_clean.csv", ["peak_met_raw_mw"]).iloc[:, 0]
    record = json.loads((ROOT / "data/raw/weather/jaipur_era5_hourly_training.json").read_text())
    temp = daily_means(record)
    x = design(raw.shift(2), temp).loc["2014-01-03":"2020-12-30"].dropna()
    x = x.loc[raw.reindex(x.index).notna()]
    model = LinearRegression().fit(x, raw.loc[x.index])
    bundle = dict(model=model, inputs=list(x), training_start=str(x.index.min().date()),
                  training_end=str(x.index.max().date()), n=len(x), temperature_source="ERA5 proxy")
    joblib.dump(bundle, MODEL)
    print(f"Proxy training only: {len(x)} days, {bundle['training_start']} to {bundle['training_end']}.")
    print("Columns:", list(x), "coefficients:", model.coef_)


def issue(day, snapshot_file, load_csv):
    if datetime.now(UTC) >= cutoff(day):
        raise ValueError("Issue cutoff has passed")
    # Supply a timestamped source ledger, including any revisions, from the trial.
    load = pd.read_csv(load_csv)
    load["available_at_utc"] = load.available_at_utc.map(datetime.fromisoformat)
    if any(x.tzinfo is None for x in load.available_at_utc):
        raise ValueError("Load availability requires a timestamp with UTC offset")
    received = datetime.now(UTC)
    load_day = day - timedelta(days=2)
    eligible = load[(load.date == load_day.isoformat()) &
                    (load.available_at_utc <= received)].sort_values("available_at_utc")
    if eligible.empty or eligible.available_at_utc.duplicated().any():
        raise ValueError("Missing or ambiguous D−2 report")
    row = eligible.iloc[-1]
    record = json.loads(snapshot_file.read_text())
    if datetime.fromisoformat(record["received_utc"]) > received:
        raise ValueError("Weather receipt is in the future")
    bundle = joblib.load(MODEL)
    forecast = issue_prediction(bundle["model"], record, day, load_day, row.peak_met_raw_mw,
                                row.available_at_utc)
    now = datetime.now(UTC)
    if now >= cutoff(day):
        raise ValueError("Cutoff crossed during inference")
    path = ROOT / "data/processed/shadow_trial" / f"{day}.json"
    path.parent.mkdir(exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(dict(target=str(day), issued_utc=now.isoformat(), cutoff_utc=cutoff(day).isoformat(),
                       forecast_mw=float(forecast), persistence_mw=float(row.peak_met_raw_mw),
                       load_day=str(load_day), load_available_utc=row.available_at_utc.isoformat(),
                       weather_url=record["url"], weather_received_utc=record["received_utc"],
                       model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest()), stream, indent=2)
    print(path.relative_to(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue", type=date.fromisoformat, metavar="TARGET_DATE")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--load-csv", type=Path)
    args = parser.parse_args()
    if args.issue:
        if not (args.snapshot and args.load_csv):
            parser.error("--issue requires --snapshot and --load-csv")
        issue(args.issue, args.snapshot, args.load_csv)
    else:
        train()
