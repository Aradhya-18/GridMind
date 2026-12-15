"""Collect daily ERA5 weather for GridMind. Use --urls for manual downloads."""

import argparse
import csv
import io
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://archive-api.open-meteo.com/v1/archive"
CITIES = {
    "jaipur": (26.9124, 75.7873), "jodhpur": (26.2389, 73.0243),
    "kota": (25.2138, 75.8648), "bikaner": (28.0229, 73.3119),
    "udaipur": (24.5854, 73.7125), "ajmer": (26.4499, 74.6399),
}
# API key -> (unit in archive CSV, readable output column)
FIELDS = {
    "temperature_2m_max": ("°C", "temp_max_c"),
    "temperature_2m_min": ("°C", "temp_min_c"),
    "temperature_2m_mean": ("°C", "temp_mean_c"),
    "relative_humidity_2m_mean": ("%", "relative_humidity_mean_pct"),
    "precipitation_sum": ("mm", "precipitation_sum_mm"),
    "shortwave_radiation_sum": ("MJ/m²", "shortwave_radiation_sum_mj_m2"),
}


def request_details(city, dates):
    start, end = dates[0].date(), dates[-1].date()
    lat, lon = CITIES[city]
    url = ENDPOINT + "?" + urlencode(dict(latitude=lat, longitude=lon, start_date=start,
        end_date=end, timezone="Asia/Kolkata", models="era5", daily=",".join(FIELDS), format="csv"))
    return ROOT / "data/raw/weather" / f"{city}_era5_{start}_{end}.csv", url


def parse_city(content, city, dates):
    stream = io.StringIO(content.decode("utf-8-sig"))
    meta = next(csv.DictReader(stream))
    lat, lon = CITIES[city]
    if (meta["timezone"] not in {"Asia/Kolkata", "Asia/Calcutta"}
            or int(meta["utc_offset_seconds"]) != 19800
            or not abs(float(meta["latitude"]) - lat) <= 0.3
            or not abs(float(meta["longitude"]) - lon) <= 0.3):
        raise ValueError(f"Unexpected grid location or timezone for {city}")
    frame = pd.read_csv(stream, skip_blank_lines=True)
    headers = {f"{key} ({unit})": f"{city}_{name}" for key, (unit, name) in FIELDS.items()}
    if list(frame) != ["time", *headers]:
        raise ValueError(f"Unexpected variables or units for {city}: {list(frame)}")
    frame.index = pd.to_datetime(frame.pop("time"), format="%Y-%m-%d")
    if not frame.index.equals(dates):
        raise ValueError(f"Incomplete, duplicated or unordered dates for {city}")
    frame = frame.rename(columns=headers).apply(pd.to_numeric, errors="raise")
    if frame.isin([float("inf"), float("-inf")]).any().any():
        raise ValueError(f"Non-finite value for {city}")
    return frame


def download(url, interval):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response:
                return response.read()
        except HTTPError as exc:
            if exc.code == 429:
                raise RuntimeError(f"Quota reached. Resume later. Retry-After: {exc.headers.get('Retry-After')}") from exc
            if exc.code not in (408, 500, 502, 503, 504) or attempt == 2:
                raise
        except (TimeoutError, URLError, ConnectionError):
            if attempt == 2:
                raise
        time.sleep(interval * (attempt + 1))


def atomic_write(path, content, *, new_raw=False):
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temp = Path(file.name)
        file.write(content)
    try:
        if new_raw:
            os.link(temp, path)  # Atomic creation, refusing to overwrite raw data.
        else:
            temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main(urls_only=False):
    electricity = pd.read_csv(ROOT / "data/processed/electricity_clean.csv", usecols=["date"])
    days = pd.to_datetime(electricity.date, format="%Y-%m-%d")
    dates = pd.date_range(days.min(), days.max(), name="date")
    requests = {city: request_details(city, dates) for city in CITIES}
    if urls_only:
        for path, url in requests.values():
            print(f"{path.relative_to(ROOT)}\n{url}")
        return
    # The free service weights long ranges in two-week units (600 units/minute).
    interval = max(2, math.ceil(len(dates) / 14) / 10 + 3)
    frames, sources = [], []
    last_call = -float("inf")
    for city, (path, url) in requests.items():
        if path.exists():
            frame = parse_city(path.read_bytes(), city, dates)
            print(f"Validated cache: {path.name}", flush=True)
        else:
            time.sleep(max(0, last_call + interval - time.monotonic()))
            content = download(url, interval)
            last_call = time.monotonic()
            frame = parse_city(content, city, dates)
            atomic_write(path, content, new_raw=True)
            print(f"Downloaded: {path.name}", flush=True)
        frames.append(frame)
        sources.append(f"- [{city.title()}]({url}), requested at {CITIES[city]}.")
    combined = pd.concat(frames, axis=1).rename_axis("date")
    report = ["# Rajasthan daily weather audit", "",
        f"{len(dates):,} local calendar days from {dates[0].date()} through {dates[-1].date()}, inclusive. "
        f"Six locations, {len(combined.columns)} weather columns and {int(combined.isna().sum().sum())} missing cells.",
        "", "Source: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), "
        "ECMWF ERA5 reanalysis, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). "
        "ERA5 combines observations with a weather model to estimate conditions on a grid. "
        "Each CSV preserves the API's selected grid coordinates and local timezone (Asia/Kolkata). "
        "The combined file aligns the daily values by date and labels columns by city. "
        "Dates with missing electricity targets are included. Missing weather values stay blank.",
        "", "All six variables are daily API aggregates. Temperatures and humidity are at 2 m. "
        "Temperature is in degrees Celsius, humidity is a percentage, precipitation is daily depth in mm, "
        "and shortwave radiation is daily solar energy in megajoules per square metre. "
        "For a next-day forecast, use forecasts issued by the prediction cutoff. Tomorrow's archive values describe weather realized afterward.",
        "", "## Coverage by city and variable", "",
        "| Column | Available days | Missing days |", "|---|---:|---:|"]
    for field, values in combined.items():
        report.append(f"| {field} | {values.count()} | {values.isna().sum()} |")
    report += ["", "## Source variables and browser downloads", "",
               *[f"- `{key}` ({unit}) becomes `<city>_{name}`." for key, (unit, name) in FIELDS.items()],
               "", *sources, "", "Run the collector with `--urls` for the matching local filenames.", ""]
    atomic_write(ROOT / "data/processed/weather_combined.csv", combined.to_csv().encode())
    atomic_write(ROOT / "reports/weather_data_audit.md", "\n".join(report).encode())
    print(report[2])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--urls", action="store_true", help="Print browser URLs and required raw filenames.")
    try:
        main(parser.parse_args().urls)
    except (OSError, ValueError, RuntimeError, KeyError, StopIteration) as exc:
        raise SystemExit(f"Weather collection stopped: {exc}. Use --urls for manual download and rerun.") from exc
