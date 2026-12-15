"""Cutoff checks and shared temperature features for the prospective trial."""

from datetime import date, datetime, time, timedelta, timezone
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/forecasts"
IST = ZoneInfo("Asia/Kolkata")
UTC = timezone.utc
CITIES = {"jaipur": (26.9124, 75.7873), "jodhpur": (26.2389, 73.0243),
          "kota": (25.2138, 75.8648), "bikaner": (28.0229, 73.3119),
          "udaipur": (24.5854, 73.7125), "ajmer": (26.4499, 74.6399)}
SINGLE = "https://single-runs-api.open-meteo.com/v1/forecast"
PREVIOUS = "https://previous-runs-api.open-meteo.com/v1/forecast"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
FEATURES = ["lag2_mw", "mean_temperature_c", "above_25_c"]


def cutoff(day):
    return datetime.combine(day - timedelta(days=1), time(18), IST).astimezone(UTC)


def snapshot(path, endpoint, params):
    """Cache query, actual local receipt timestamp and unmodified response fields together."""
    url = endpoint + "?" + urlencode(params)
    if path.exists():
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["url"] != url:
            raise ValueError(f"Cached query mismatch: {path}")
        return record
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response:
                payload = json.load(response)
            received = datetime.now(UTC)
            break
        except HTTPError as error:
            if error.code not in (500, 502, 503, 504) or attempt == 2:
                raise
        except (TimeoutError, URLError):
            if attempt == 2:
                raise
        sleep(5 * (attempt + 1))
    if payload.get("error") or not payload.get("hourly", {}).get("time"):
        raise ValueError("No hourly archive response")
    record = dict(url=url, params=params, endpoint=endpoint, received_utc=received.isoformat(),
                  response=payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        json.dump(record, tmp, allow_nan=False)
    try:
        os.link(tmp.name, path)
    finally:
        Path(tmp.name).unlink()
    return record


def hourly(record, field="temperature_2m"):
    p = record["response"]
    if p["utc_offset_seconds"] != 0 or p["hourly_units"][field] != "°C":
        raise ValueError("Expected UTC hourly temperatures in degrees Celsius")
    times = pd.to_datetime(p["hourly"]["time"], utc=True)
    if times.has_duplicates or not times.is_monotonic_increasing:
        raise ValueError("Invalid hourly clock")
    return pd.Series(p["hourly"][field], index=times, dtype=float)


def daily_means(record, field="temperature_2m"):
    """24 hourly samples on the UTC grid, at 00:30 through 23:30 IST."""
    series = hourly(record, field)
    if (series.index != series.index.floor("h")).any():
        raise ValueError("Expected exact UTC hours")
    local = series.tz_convert(IST).resample("D")
    values = local.mean().where(local.count() == 24)
    values.index = values.index.tz_localize(None)
    return values


def eligible_temperature(record, city, day):
    params = record["params"]
    if record["endpoint"] != SINGLE or params["models"] != "gfs_global":
        raise ValueError("A named GFS run is required")
    if (params["latitude"], params["longitude"]) != CITIES[city]:
        raise ValueError("Wrong forecast location")
    run = datetime.fromisoformat(params["run"]).replace(tzinfo=UTC)
    received = datetime.fromisoformat(record["received_utc"])
    if not run <= received < cutoff(day):
        raise ValueError("Run receipt is not before the issue cutoff")
    value = daily_means(record).get(pd.Timestamp(day), float("nan"))
    if not math.isfinite(value):
        raise ValueError("Missing hours on the target local day")
    return value


def design(lag, temperature):
    """Identical predictors for ERA5 training and forecast-temperature inference."""
    return pd.DataFrame({"lag2_mw": lag, "mean_temperature_c": temperature,
                         "above_25_c": (temperature - 25).clip(lower=0)})


def issue_prediction(model, record, day, load_day, load_mw, load_available_at):
    if load_day != day - timedelta(days=2) or load_available_at >= cutoff(day):
        raise ValueError("Need a verified D−2 report available before issuance")
    if load_available_at < datetime.combine(load_day + timedelta(days=1), time(), IST):
        raise ValueError("Load receipt predates completion of the load day")
    if not math.isfinite(load_mw) or load_mw <= 0:
        raise ValueError("Invalid peak load")
    temp = eligible_temperature(record, "jaipur", day)
    return model.predict(design(pd.Series([load_mw]), pd.Series([temp])))[0]
