"""Descriptive analysis of the 2014–2022 development calendar only."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
Y = "peak_load_mw"
T = "retro_six_city_temp_mean_c"
WEATHER = {
    T: "City-average temperature (°C)",
    "retro_six_city_temp_max_c": "Hottest city maximum (°C)",
    "retro_six_city_relative_humidity_mean_pct": "Mean humidity (%)",
    "retro_six_city_precipitation_sum_mm": "Mean precipitation (mm)",
}
LAG = "safe_load_lag_2d_mw"


def read_dev(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [{k: row[k] for k in ("date", Y, *WEATHER, LAG)}
                for row in csv.DictReader(stream) if "2014-01-01" <= row["date"] <= "2022-12-31"]
    df = pd.DataFrame(rows).set_index("date").replace("", np.nan).astype(float)
    df.index = pd.to_datetime(df.index, format="%Y-%m-%d")
    df = df.sort_index()
    if not df.index.equals(pd.date_range("2014-01-01", "2022-12-31")):
        raise ValueError("Expected exactly one row per development date")
    df.loc[df.index < "2014-01-03", LAG] = np.nan  # keep lag source dates in development
    return df


def temperature_fits(df):
    """Compare shapes on identical dates. Fit descriptive least-squares lines."""
    sample = df[[Y, T, LAG]].dropna()
    t = sample[T].to_numpy() - 25
    y = sample[Y].to_numpy()
    ones = np.ones(len(y))
    month = pd.get_dummies(sample.index.month, drop_first=True, dtype=float)
    weekday = pd.get_dummies(sample.index.day_of_week, drop_first=True, dtype=float)
    trend = (sample.index - df.index[0]).days / 365.25
    controls = np.column_stack([ones, month, weekday, trend, sample[LAG]])
    fits = []
    for label, base in [("Raw", ones[:, None]), ("Adjusted", controls)]:
        for shape, design in [("baseline", base), ("straight", np.column_stack([base, t])),
                              ("bent", np.column_stack([base, t, np.maximum(t, 0)]))]:
            beta = np.linalg.lstsq(design, y, rcond=None)[0]
            error = y - design @ beta
            fits.append(dict(adjustment=label, shape=shape, n=len(y),
                             r2=max(0.0, 1 - error @ error / np.sum((y - y.mean())**2)),
                             below=beta[-2] if shape == "bent" else np.nan,
                             above=beta[-2] + beta[-1] if shape == "bent" else np.nan))
    return pd.DataFrame(fits)


def table(headers, rows):
    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *map(line, rows)])


def save_plot(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def comparison_period(year):
    if year in (2020, 2021):
        return "COVID"
    return "Earlier comparison" if year < 2020 else "Later comparison"


def main():
    df = read_dev(ROOT / "data/processed/gridmind_dataset.csv")
    FIGURES.mkdir(exist_ok=True)
    y = df[Y]
    records = []

    def record(section, group, metric, value, unit, n):
        records.append(dict(section=section, group=group, metric=metric, value=value, unit=unit, n=n))

    def grouped(section, series, keys):
        stats = series.groupby(keys).agg(["count", "mean"])
        for group, row in stats.iterrows():
            record(section, group, "mean_daily_peak", row["mean"], "MW", int(row["count"]))
        return stats

    annual = grouped("annual", y, df.index.year)
    monthly = grouped("month", y, df.index.month)
    week = grouped("day_type", y, np.where(df.index.day_of_week < 5, "Weekday", "Weekend"))
    low, high = df[T].quantile([.05, .95])
    band = np.select([df[T] <= low, df[T] >= high], ["Cold", "Hot"], default="Middle")
    extremes = grouped("temperature_extremes", y.where(df[T].notna()), band)
    for name, v in [("5th percentile", low), ("95th percentile", high)]:
        record("threshold", name, "temperature", v, "degC", df[T].count())
    corr = []
    for field, name in WEATHER.items():
        pair = df[[field, Y]].dropna()
        r = pair[field].corr(pair[Y])
        corr.append([name, len(pair), f"{r:+.3f}"])
        record("weather", name, "pearson_r", r, "unitless", len(pair))
    covid = {}
    for name, months in [("Jan–Feb", [1, 2]), ("Mar–May", [3, 4, 5])]:
        part = y[df.index.month.isin(months) & (df.index.year >= 2017)]
        covid[name] = grouped("seasonal_window_" + name, part, part.index.year)
    fits = temperature_fits(df)
    for row in fits.itertuples():
        for metric, unit in [("r2", "fraction"), ("below", "MW/degC"), ("above", "MW/degC")]:
            value = getattr(row, metric)
            if pd.notna(value):
                record("temperature_fit", row.adjustment + "_" + row.shape, metric, value, unit, row.n)
    sensitivity = []
    for year in sorted(set(df.index.year)):
        refit = temperature_fits(df[df.index.year != year]).iloc[-1]
        sensitivity.append(refit)
        for side in ("below", "above"):
            record("adjusted_bent_omit_year", year, side, refit[side], "MW/degC", int(refit.n))
    sensitivity = pd.DataFrame(sensitivity)
    for item in records:
        if item["section"].startswith("seasonal_window_"):
            item["period"] = comparison_period(item["group"])
    pd.DataFrame(records).to_csv(REPORTS / "eda_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 3.6))
    timeline = y.resample("MS").mean()
    ax.plot(timeline.index, timeline, color="#205b78")
    ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2020-06-01"), color="#e9b361",
               alpha=.4, label="Mar–May 2020")
    ax.set(title="Monthly mean of Rajasthan’s daily supplied peak", ylabel="Peak load met (MW)")
    ax.legend()
    save_plot(fig, "monthly_peak.png")
    fig, ax = plt.subplots(figsize=(8, 4))
    complete = df[[T, Y, LAG]].dropna()
    ax.scatter(complete[T], complete[Y], alpha=.13, s=9, color="#205b78")
    bins = pd.cut(complete[T], np.arange(0, 52, 2))
    points = complete.groupby(bins, observed=True)[[T, Y]].mean()
    ax.plot(points[T], points[Y], "o-", color="#a9431c", ms=4, label="Mean within 2 °C bands")
    ax.set(title="Observed daily peaks across temperatures", xlabel="Six-city mean temperature (°C)",
           ylabel="Peak load met (MW)")
    ax.legend()
    save_plot(fig, "temperature_peak.png")

    def mean_table(stats, group):
        return table([group, "Measured days", "Mean peak (MW)"],
                     [(key, int(v["count"]), f"{v['mean']:,.0f}") for key, v in stats.iterrows()])

    comparison = table(["Year", "Period", "Jan–Feb mean MW (days)", "Mar–May mean MW (days)"],
                       [[yr, comparison_period(yr), *[f"{v.at[yr, 'mean']:,.0f} ({v.at[yr, 'count']})"
                               for v in covid.values()]] for yr in range(2017, 2023)])
    fit_table = table(["Controls", "Baseline R²", "Straight-line R²", "Bent-line R²",
                       "Below 25 °C (MW/°C)", "Above 25 °C (MW/°C)"],
                      [[label, *[f"{v:.4f}" for v in group.r2], f"{group.iloc[-1].below:+.1f}",
                        f"{group.iloc[-1].above:+.1f}"] for label, group in fits.groupby("adjustment", sort=False)])
    growth = annual["mean"].iloc[-1] / annual["mean"].iloc[0] - 1
    spring = covid["Mar–May"]["mean"]
    winter = covid["Jan–Feb"]["mean"]
    delta = lambda series: 100 * (series.at[2020] / series.at[2019] - 1)
    report = f"""# Rajasthan daily peak electricity load, 2014–2022

The development calendar contains {len(y):,} dates and {y.count():,} available peak-load labels. The {y.isna().sum()} blank labels stay missing. Each mean gives equal weight to available days. Missing days can change group averages. We measure the highest **supplied power** each day in megawatts (MW). Total electricity consumed over the day would need an energy measure. All weather is same-day historical ERA5 weather. Selection by local date preceded numeric parsing. No test-period values entered the analysis.

## Growth and the recurring seasonal pattern

{mean_table(annual, "Year")}

The annual mean rose every year in this sample, increasing by {growth:.1%} from 2014 to 2022. The line below shows shorter seasonal swings within that upward trend.

![Monthly mean of daily peaks](figures/monthly_peak.png)

{mean_table(monthly, "Calendar month")}

{mean_table(week, "Day type")}

December had the highest pooled monthly mean and April the lowest. Weekday peaks averaged {week.at['Weekday','mean'] - week.at['Weekend','mean']:,.0f} MW higher than weekends, under 1% of the weekday mean. These comparisons pool years with different load levels and coverage.

## Weather and daily peaks

Pearson’s correlation, r, runs from −1 to +1. Its sign gives the direction of a straight-line association and its magnitude gives the strength. A curved relationship can have a small r. Rainfall here uses daily total precipitation. Weather summaries use the six cities defined in the feature dictionary.

{table(["Weather measure", "Paired days", "Pearson r"], corr)}

Cold means the coolest 5% of development weather dates (at or below {low:.2f} °C); hot means the warmest 5% (at or above {high:.2f} °C). Ties at the boundaries are included. Counts below require an available load measurement.

{mean_table(extremes, "Temperature group")}

Wetter days tended to have lower peaks. Humidity alone had a weaker straight-line association. Both measures change with season, so these comparisons cannot isolate an effect of rain or humidity. Both temperature extremes averaged above the middle group. The cold group had the highest mean even though load also rises at the hot end of the temperature graph.

![Daily peaks and two-degree averages](figures/temperature_peak.png)

## Does temperature add information after accounting for calendar and load history?

All six descriptive fits use the same {fits.n.iloc[0]:,} days with temperature, target and D−2 original peak available. Raw fits start with an overall mean. Adjusted fits start with separate calendar-month and weekday effects, a linear time trend and the reported peak two calendar days earlier. The straight line adds one temperature slope. The bent line allows a different slope above 25 °C, the first cooling threshold in the feature dictionary. Both slopes meet at 25 °C. Least squares chooses the lines that minimize the sum of squared differences between actual and fitted peaks.

{fit_table}

R² is the fraction of day-to-day variation around the overall mean explained on these same dates. Compare within each row to judge what temperature adds beyond its baseline. An extra slope can improve an in-sample fit even if it adds little forecasting skill. The adjusted slopes compare days with similar controls. D−2 load already carries information about recent weather.

Below 25 °C the downward slope became much shallower with controls. Above 25 °C the upward slope became steeper. The adjusted bent line added {(fits.iloc[-1].r2-fits.iloc[-3].r2)*100:.2f} percentage points of explained variation over calendar, trend and load history alone. Omitting each year in turn gave adjusted slopes of {sensitivity.below.min():.0f} to {sensitivity.below.max():.0f} MW/°C below 25 °C and {sensitivity.above.min():+.0f} to {sensitivity.above.max():+.0f} above it. This checks sensitivity to a single year. It is neither an uncertainty interval nor a forecast evaluation.

## Seasonal load before, during and after the 2020–2021 COVID period

This table compares the same calendar months in each year. January–February provides an early-year reference for the broader March–May 2020 disruption window. Monthly averages within each window are weighted by the number of observed days.

{comparison}

From 2019 to 2020 the Jan–Feb mean changed by {delta(winter):+.1f}% and the Mar–May mean by {delta(spring):+.1f}%. The spring mean recovered above its 2019 value in 2021. The evidence points to a temporary spring departure from the rising annual pattern. It cannot establish a permanent structural break or attribute the change to COVID restrictions. Weather, supply constraints, economic activity and reporting coverage could all affect the comparison.

## Limits for the next stage

Nearby days share weather and load conditions. Treating each as an independent experiment could overstate confidence. These comparisons describe associations. The QC target includes retrospective edits, and D−2 reporting availability is assumed. For later forecast comparisons, move forward through time inside development, use only weather forecasts available by the 6 PM issue time, and report error separately on revised dates. Keep the reserved period sealed during hypothesis testing and selection.

## Three hypotheses to test

1. **Hot-weather curvature.** Above 25 °C, an extra degree is associated with a steeper rise in peak load than below it. Test whether a bent temperature term using archived day-ahead weather forecasts reduces mean absolute prediction error in later development blocks versus a straight term with identical controls.
2. **Winter seasonality.** December–February peaks have a recurring seasonal component beyond long-term growth. Test whether adding calendar-month effects to trend and D−2 load reduces winter prediction error across successive development years.
3. **Spring 2020 disruption.** March–May 2020 supplied peaks were unusually low even after accounting for season, trend and weather. Fit a descriptive baseline using pre-2020 development data and compare its spring 2020 errors with errors in other spring windows. A departure would warrant investigation of reporting and supply changes as well as pandemic-related activity.
"""
    (REPORTS / "exploratory_analysis.md").write_text(report, encoding="utf-8")
    print(f"Audited {len(df)} development dates, {y.count()} labels and {fits.n.iloc[0]} paired regression rows.")


if __name__ == "__main__":
    main()
