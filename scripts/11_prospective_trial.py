"""Collect a Grid-India daily report and issue one immutable trial forecast."""

import argparse
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

import joblib
import pandas as pd
import requests
import xlrd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trial_risk import calibration, issued_records, score, snapshot, summary
from forecast_weather import IST, UTC, cutoff, issue_prediction

START = date(2026, 12, 14)
END = START + timedelta(days=89)
RAW = ROOT / "data/raw/electricity/prospective"
TRIAL = ROOT / "data/processed/shadow_trial"
INDEX = "https://webapi.grid-india.in/api/v1/file"
CDN = "https://webcdn.grid-india.in/"
FROZEN_WEATHER_SHA256 = "b84b7600ce18b6ef3fd3a4abcead60155c9c8c00e7323525f2afaf2b9adf6707"
DELTA = timedelta(days=1)


def save(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)


def parse_report(payload, day):
    sheet = xlrd.open_workbook(file_contents=payload).sheet_by_name("MOP_E")
    rows = [sheet.row_values(i) for i in range(sheet.nrows)]
    header, = [r for r in rows if "Report for previous day" in r and "Date of Reporting:" in r]
    if datetime.strptime(header[-1], "%d-%b-%Y").date() != day + DELTA:
        raise ValueError("Reporting date does not identify the requested load day")
    start, = [i for i, r in enumerate(rows) if "C. Power Supply Position in States" in r]
    col, = [j for j, cell in enumerate(rows[start+1]) if str(cell).strip() == "Max. Demand"
            and str(rows[start+2][j]).startswith("Met during the day (MW)")]
    state = rows[start+2].index("States")
    value, = [r[col] for r in rows[start+3:] if r[state] == "Rajasthan"]
    if not isinstance(value, (float, int)) or not isfinite(value) or value <= 0:
        raise ValueError("Invalid Rajasthan peak")
    return value


def collect(day):
    year = day.year if day.month >= 4 else day.year - 1
    response = requests.post(INDEX, json=dict(_source="GRDW", _type="DAILY_PSP_REPORT",
                             _fileDate=f"{year}-{str(year+1)[2:]}", _month=f"{day.month:02}"), timeout=25)
    response.raise_for_status()
    matches = [r for r in response.json()["retData"] if r["Title_"].upper() == day.strftime("%d.%m.%y_NLDC_PSP")
               and r["FilePath"].lower().endswith(".xls")]
    if not matches:
        raise ValueError(f"No official XLS listed for {day}")
    url = CDN + max(matches, key=lambda r: int(r["Id"]))["FilePath"].lstrip("/")
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    received = datetime.now(UTC)
    content = response.content
    peak = parse_report(content, day)
    digest = sha256(content).hexdigest()
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{day}_{digest}.xls"
    # Reuse the earliest receipt for identical bytes, including the first manual capture.
    for meta in RAW.glob("*.xls.json"):
        record = json.loads(meta.read_text(encoding="utf-8-sig"))
        if record["sha256"].lower() == digest and sha256(meta.with_suffix("").read_bytes()).hexdigest() == digest:
            break
    else:
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(content)
        record = dict(url=url, received_utc=received.isoformat(), sha256=digest)
        save(path.with_suffix(".xls.json"), record)
    receipt = dict(**record, date=str(day), peak_met_raw_mw=peak)
    ledger = TRIAL / "receipts" / f"{day}_{digest}.json"
    if not ledger.exists():
        save(ledger, receipt)
    return receipt


def known_reports(now):
    known = {}
    for path in (TRIAL / "receipts").glob("*.json"):
        rec = json.loads(path.read_text())
        day = date.fromisoformat(rec["date"])
        received = datetime.fromisoformat(rec["received_utc"])
        if day < received.astimezone(IST).date() and received <= now:
            known.setdefault(day, []).append((received, rec))
    return known


def refresh():
    now = datetime.now(UTC)
    known = known_reports(now)
    records = dict(issued_records(TRIAL, START, END, now))
    rows = [score(day, item, known) for day, item in records.items()]
    missed = [str(START+i*DELTA) for i in range(90)
              if START+i*DELTA not in records and cutoff(START+i*DELTA) <= now]
    text = (f"As of {now.isoformat()}\nMissed issues: {', '.join(missed) or 'none'}\n"
            + summary(rows))
    TRIAL.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(TRIAL / "uncertainty_daily.csv", index=False)
    pd.DataFrame(calibration(rows)).to_csv(TRIAL / "risk_calibration.csv", index=False)
    (TRIAL / "uncertainty_summary.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


def issue(day):
    now = datetime.now(UTC)
    if not START <= day <= END or now.astimezone(IST).date() != day-DELTA or now >= cutoff(day):
        raise ValueError("Outside the trial issue window")
    path = TRIAL / f"{day}.json"
    if path.exists():
        print(path.read_text())
        return
    known = known_reports(now)
    load_day = max((d for d in known if d <= day-2*DELTA), default=None)
    if load_day is None:
        raise ValueError("No verified load available")
    receipt_time, receipt = max(known[load_day], key=lambda item: item[0])
    point = receipt["peak_met_raw_mw"]
    risk = snapshot(day, point, known, issued_records(TRIAL, START, END, now))
    result = dict(target=str(day), cutoff_utc=cutoff(day).isoformat(), persistence_mw=point,
                  load_age_days=(day-load_day).days, load=receipt, forecast_mw=None, **risk)
    if load_day == day-2*DELTA:
        for age in (1, 2):
            weather = ROOT / f"data/raw/forecasts/trial_{day}_jaipur_{day-age*DELTA}.json"
            if not weather.exists():
                continue
            rec = json.loads(weather.read_text())
            if datetime.fromisoformat(rec["received_utc"]) > now:
                continue
            model = ROOT / "models/experimental_jaipur_temperature.joblib"
            if sha256(model.read_bytes()).hexdigest() != FROZEN_WEATHER_SHA256:
                raise ValueError("Weather model differs from the frozen trial artifact")
            try:
                mw = issue_prediction(joblib.load(model)["model"], rec, day, load_day, point, receipt_time)
            except ValueError:
                continue
            result.update(forecast_mw=float(mw), weather_url=rec["url"], weather_received_utc=rec["received_utc"],
                          model_sha256=sha256(model.read_bytes()).hexdigest())
            break
    issued = datetime.now(UTC)
    if issued >= cutoff(day):
        raise ValueError("Deadline passed")
    result["issued_utc"] = issued.isoformat()
    save(path, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "issue", "score"])
    parser.add_argument("date", nargs="?", type=date.fromisoformat)
    args = parser.parse_args()
    if (args.action == "score") != (args.date is None):
        parser.error("Use collect DATE, issue DATE or score")
    if args.action == "collect":
        print(collect(args.date))
    elif args.action == "issue":
        issue(args.date)
    refresh()
