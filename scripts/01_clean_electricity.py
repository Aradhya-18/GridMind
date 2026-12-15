"""Audit Rajasthan's Zenodo v1.0 tables and write one row per calendar day."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/electricity"
SOURCES = {
    "peak_met_MW": "peak_met_raw_mw",
    "corrected_peak_met_MW": "peak_met_qc_mw",
    "peak_unmet_MW": "peak_unmet_raw_mw",
    "daily_energy_met_MU": "energy_met_raw_mu",
    "corrected_daily_energy_met_MU": "energy_met_qc_mu",
}
TARGET = "peak_met_qc_mw"


def describe(values):
    return dict(rows=len(values), missing=values.isna().sum(),
                zero=values.eq(0).sum(), negative=values.lt(0).sum(),
                minimum=values.min(), median=values.median(), maximum=values.max())


def clean():
    series, summary, events = {}, [], []
    headers = {}
    for name, field in SOURCES.items():
        source = pd.read_csv(RAW / f"{name}.csv", encoding="ascii")
        dates = pd.to_datetime(source["Date"], format="%Y-%m-%d", errors="raise")
        if dates.isna().any():
            raise ValueError(f"Missing date in {name}")
        values = pd.to_numeric(source["Rajasthan"], errors="raise")
        groups = values.groupby(dates)
        # Keep one value only when all reports agree, including about blanks.
        conflicts = groups.nunique(dropna=False).gt(1)
        series[field] = groups.first().mask(conflicts)
        headers[name] = list(source)
        summary.append(dict(scope="Rajasthan source rows", field=field,
                            full_row_duplicates=source.duplicated().sum(),
                            extra_date_rows=dates.duplicated().sum(),
                            conflict_dates=conflicts.sum(), **describe(values)))
        for day, group in values[dates.duplicated(keep=False)].groupby(dates):
            action = "conflict_blank" if conflicts.at[day] else "agree_collapse"
            for i, value in group.items():
                events.append((day, field, action, name, i + 2, value))
    daily = pd.DataFrame(series).sort_index()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), name="date"))
    for field, values in daily.items():
        # Compare within the same year to allow for long-term growth.
        # For deficits, compare positive days separately from zero-deficit days.
        base = values.where(values.gt(0)) if field == "peak_unmet_raw_mw" else values
        by_year = base.groupby(base.index.year)
        low = by_year.transform("quantile", q=.25)
        high = by_year.transform("quantile", q=.75)
        width = high - low
        unusual = base.lt(low - 1.5 * width) | base.gt(high + 1.5 * width)
        for day in values.index[unusual]:
            events.append((day, field, "year_iqr_review", "", None, values.at[day]))
        for day in daily.index.difference(series[field].index):
            events.append((day, field, "absent_date_blank", "", None, None))
        summary.append(dict(scope="daily", field=field, iqr_flags=unusual.sum(),
                            **describe(values)))
    for raw, qc in (("peak_met_raw_mw", TARGET), ("energy_met_raw_mu", "energy_met_qc_mu")):
        changed = daily[raw].ne(daily[qc]) & ~(daily[raw].isna() & daily[qc].isna())
        for day in daily.index[changed]:
            events.append((day, qc, "publisher_qc_changed", "", None, daily.at[day, qc]))
    for kind in ("raw", "qc"):
        peak = daily[f"peak_met_{kind}_mw"]
        average = daily[f"energy_met_{kind}_mu"] * 1000 / 24
        for day in daily.index[average.gt(peak)]:
            events.append((day, peak.name, "average_above_peak", "", None, peak.at[day]))
    ledger = pd.DataFrame(events, columns=["date", "field", "reason", "source_stem",
                                           "csv_line", "value"])
    ledger["csv_line"] = ledger["csv_line"].astype("Int64")
    return daily, pd.DataFrame(summary), ledger.sort_values(["date", "field", "reason"]), headers


def main():
    daily, summary, ledger, _ = clean()
    daily.to_csv(ROOT / "data/processed/electricity_clean.csv")
    summary.to_csv(ROOT / "reports/electricity_summary.csv", index=False)
    ledger.to_csv(ROOT / "reports/electricity_record_log.csv", index=False)
    print(f"{len(daily)} days, {daily[TARGET].count()} available targets")
    print(daily.head(10).to_string(na_rep="missing"))
    print(summary.to_string(index=False))
    print(ledger.reason.value_counts().to_string())


if __name__ == "__main__":
    main()
