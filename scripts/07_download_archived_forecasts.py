"""Audit fixed-lead coverage, or capture a named run before a future issue cutoff."""

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path
import sys
from time import sleep
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from forecast_weather import (ARCHIVE, CITIES, PREVIOUS, RAW, SINGLE, UTC, cutoff,
                             daily_means, eligible_temperature, snapshot)


def params(city, model, variables):
    lat, lon = CITIES[city]
    return dict(latitude=lat, longitude=lon, models=model, hourly=variables, timezone="GMT")


def audit():
    # Sample other variables and earlier archive dates before expanding temperature.
    fields = ",".join(f"{v}_previous_day2" for v in (
        "temperature_2m", "relative_humidity_2m", "precipitation", "shortwave_radiation"))
    for model in ("gfs_seamless", "jma_gsm"):
        for day in ("2018-06-01", "2022-06-01"):
            p = dict(params("jaipur", model, fields), start_date=day, end_date=day)
            try:
                rec = snapshot(RAW / f"probe_{model}_{day}.json", PREVIOUS, p)
                print(model, day, {k: sum(v is not None for v in rec["response"]["hourly"][k])
                                   for k in fields.split(",")}, flush=True)
            except HTTPError as exc:
                if exc.code != 400:
                    raise
                print(model, day, exc.read().decode(), flush=True)
    field = "temperature_2m_previous_day2"
    for city in CITIES:
        path = RAW / f"coverage_{city}_2021_2022.json"
        if not path.exists():
            sleep(6)
        p = dict(params(city, "gfs_seamless", field), start_date="2020-12-31", end_date="2022-12-31")
        rec = snapshot(path, PREVIOUS, p)
        complete = daily_means(rec, field).loc["2021":"2022"].dropna()
        print(city, len(complete), complete.index.min(), complete.index.max(), flush=True)
    # Keep reanalysis inputs physically separate from archived forecast snapshots.
    path = ROOT / "data/raw/weather/jaipur_era5_hourly_training.json"
    rec = snapshot(path, ARCHIVE, dict(params("jaipur", "era5", "temperature_2m"),
                                       start_date="2013-12-31", end_date="2020-12-30"))
    print("ERA5 training days", daily_means(rec).loc["2014":"2020"].count())


def capture(day):
    if datetime.now(UTC) >= cutoff(day):
        raise ValueError("Cutoff passed; a new download cannot prove timely receipt")
    for age in (1, 2):
        run = (day - timedelta(days=age)).isoformat() + "T00:00"
        if datetime.fromisoformat(run).replace(tzinfo=UTC) > datetime.now(UTC):
            continue
        for city in CITIES:
            p = dict(params(city, "gfs_global", "temperature_2m"), run=run, forecast_days=5)
            path = RAW / f"trial_{day}_{city}_{run[:10]}.json"
            try:
                rec = snapshot(path, SINGLE, p)
            except HTTPError as exc:
                unavailable = exc.code == 400 and "not available" in exc.read().decode().lower()
                if age == 1 and (unavailable or exc.code in (500, 502, 503, 504)):
                    print(f"Preferred run unavailable for {city}. Trying the older run.", flush=True)
                    break
                raise
            except (TimeoutError, URLError) as exc:
                if age == 1:
                    print(f"Preferred run could not be retrieved for {city}: {exc}. Trying the older run.", flush=True)
                    break
                raise
            print(day, city, run, rec["received_utc"], eligible_temperature(rec, city, day), flush=True)
        else:
            return
    raise ValueError("No timely named run available")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=date.fromisoformat, metavar="TARGET_DATE")
    args = parser.parse_args()
    if args.capture:
        capture(args.capture)
    else:
        audit()
