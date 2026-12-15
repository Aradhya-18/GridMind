"""Issue and audit persistence uncertainty using only timestamped trial records."""

from datetime import date, datetime, timedelta
import json
from math import ceil

import pandas as pd

from forecast_weather import IST, cutoff
from risk import exceedance_fraction, seasonal_thresholds
from uncertainty import MIN_ERRORS, WINDOW

DAY = timedelta(days=1)
LEVELS = (80, 90, 95)
LINES = {"protocol": 13784., "fixed": 11840.5, "capacity": 15000., "seasonal": None}


def issued_records(folder, start, end, now):
    for path in sorted(folder.glob("????-??-??.json")):
        day = date.fromisoformat(path.stem)
        if not start <= day <= end:
            continue
        item = json.loads(path.read_text(encoding="utf-8"))
        stamp = datetime.fromisoformat(item["issued_utc"])
        if (item["target"] != path.stem or stamp >= cutoff(day)
                or stamp.astimezone(IST).date() != day - DAY
                or datetime.fromisoformat(item["load"]["received_utc"]) > stamp
                or date.fromisoformat(item["load"]["date"]) > day - 2*DAY):
            raise ValueError(f"Invalid trial issue or input timing for {day}")
        if stamp <= now:
            yield day, item


def first(known, day):
    return min(known[day], key=lambda pair: pair[0])[1]


def seasonal_limit(day, known):
    # Do not infer a three-year seasonal reference from a few trial receipts.
    target = pd.Timestamp(day)
    end = target - 2*DAY
    dates = pd.date_range(end - pd.DateOffset(years=3) + DAY, end)
    months = next(group for group in ((12, 1, 2), (3, 4, 5), (6, 7, 8, 9), (10, 11))
                  if day.month in group)
    dates = dates[dates.month.isin(months)]
    if any(d.date() not in known for d in dates):
        return None
    raw = pd.Series([first(known, d.date())["peak_met_raw_mw"] for d in dates], index=dates)
    return float(seasonal_thresholds(raw, [target]).iloc[0])


def snapshot(day, point, known, records):
    errors = {}
    for prior, issue in records:
        if day - (WINDOW+1)*DAY <= prior <= day - 2*DAY and prior in known:
            errors[str(prior)] = first(known, prior)["peak_met_raw_mw"] - issue["persistence_mw"]
    scores = sorted(abs(e) for e in errors.values())
    bounds = dict.fromkeys(map(str, LEVELS))
    limits = dict(LINES, seasonal=seasonal_limit(day, known))
    shares = dict.fromkeys(limits)
    if len(scores) >= MIN_ERRORS:
        for level in LEVELS:
            radius = scores[ceil((len(scores)+1)*level/100)-1]
            bounds[str(level)] = [point-radius, point+radius]
        for key, limit in limits.items():
            if limit is not None:
                shares[key] = exceedance_fraction(point, list(errors.values()), limit)
    return dict(past_error_count=len(scores), intervals_mw=bounds, risk_limits_mw=limits,
                risk_shares=shares, signed_errors_mw=errors)


def score(day, issue, known):
    actual = first(known, day) if day in known else {}
    peak = actual.get("peak_met_raw_mw")
    row = dict(target=str(day), issued_utc=issue["issued_utc"], persistence_mw=issue["persistence_mw"],
               received_utc=actual.get("received_utc"), peak_mw=peak,
               revisions=max(0, len(known.get(day, []))-1), past_errors=issue["past_error_count"])
    for level in LEVELS:
        bounds = issue["intervals_mw"].get(str(level))
        low, high = bounds or (None, None)
        row[f"lower_{level}"] = low
        row[f"upper_{level}"] = high
        row[f"width_{level}"] = high-low if bounds else None
        row[f"outcome_{level}"] = None
        if bounds and peak is not None:
            row[f"outcome_{level}"] = "below" if peak < low else "above" if peak > high else "covered"
    for key in LINES:
        limit = issue.get("risk_limits_mw", {}).get(key)
        share = issue.get("risk_shares", {}).get(key)
        row[key+"_mw"] = limit
        row[key+"_share"] = share
        row[key+"_event"] = peak > limit if peak is not None and share is not None else None
    return row


def calibration(rows):
    for key in LINES:
        issued = [r for r in rows if r[key+"_share"] is not None]
        scored = [r for r in issued if r[key+"_event"] is not None]
        for i in range(-1, 5):
            group = scored if i == -1 else [r for r in scored if min(4, int(5*r[key+"_share"])) == i]
            n = len(group)
            hits = sum(r[key+"_event"] for r in group)
            mean = sum(r[key+"_share"] for r in group)/n if n else None
            yield dict(line=key, band="overall" if i < 0 else f"{20*i}-{20*i+20}%",
                       n=n, hits=hits, mean_share=mean, observed=hits/n if n else None,
                       gap_pp=100*(mean-hits/n) if n else None)


def summary(rows):
    lines = [f"Trial persistence forecasts issued: {len(rows)}. First reports received: "
             f"{sum(r['peak_mw'] is not None for r in rows)}.",
             "Level | issued | scored | covered | coverage | mean width MW | below | above"]
    for level in LEVELS:
        results = [r[f"outcome_{level}"] for r in rows if r[f"outcome_{level}"]]
        widths = [r[f"width_{level}"] for r in rows if r[f"outcome_{level}"]]
        issued = sum(r[f"width_{level}"] is not None for r in rows)
        n = len(results)
        hits = results.count("covered")
        stats = f"{hits/n:.2%} | {sum(widths)/n:.1f}" if n else "pending | pending"
        lines.append(f"{level}% | {issued} | {n} | {hits} | {stats} | "
                     f"{results.count('below')} | {results.count('above')}")
    lines.append("Scenario | issued | scored | mean share | observed | gap pp")
    for r in calibration(rows):
        if r["band"] == "overall":
            issued = sum(row[r["line"]+"_share"] is not None for row in rows)
            stats = (f"{r['mean_share']:.2%} | {r['observed']:.2%} | {r['gap_pp']:+.2f}"
                     if r["n"] else "pending | pending | pending")
            lines.append(f"{r['line']} | {issued} | {r['n']} | {stats}")
    return "\n".join(lines)
