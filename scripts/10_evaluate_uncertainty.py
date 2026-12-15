"""Evaluate rolling persistence bands and supplied-load scenarios on development data."""

import argparse
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, read_calendar
from risk import positive_mw, scenario_shares, seasonal_thresholds
from uncertainty import persistence_intervals, summarize

DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
LEVELS = (80, 90)
LIMITS = ("fixed", "seasonal", "capacity")


def evaluate(capacity):
    capacity = positive_mw(capacity)
    raw = read_calendar(DATA / "electricity_clean.csv", ["peak_met_raw_mw"]).peak_met_raw_mw
    frame = read_calendar(DATA / "gridmind_dataset.csv", ["peak_load_mw", *FEATURES])
    eligible = frame.loc["2014-01-09":"2020-12-30", FEATURES].dropna().index
    threshold = raw.loc[eligible].quantile(.90)
    daily = persistence_intervals(raw, LEVELS).loc["2021":"2022"].copy()
    limits = pd.DataFrame(index=daily.index)
    limits["fixed"] = threshold
    limits["seasonal"] = seasonal_thresholds(raw, daily.index)
    limits["capacity"] = capacity
    shares = scenario_shares(raw, limits)
    daily = daily.join(limits.add_suffix("_mw")).join(shares.add_suffix("_share"))
    daily["peak_load_mw"] = frame.peak_load_mw
    daily["matched"] = frame.notna().all(axis=1)
    daily["high_load"] = daily.peak_load_mw.astype("Float64") >= threshold
    for key in LIMITS:
        daily[key + "_exceeded"] = daily.peak_load_mw.astype("Float64") > daily[key + "_mw"]
    return daily


def interval_results(daily):
    rows = []
    for name, mask in {
        "All measured": daily.peak_load_mw.notna(),
        "Matched": daily.matched,
        "High load": daily.high_load,
        "2021": daily.index.year == 2021,
        "2022": daily.index.year == 2022,
    }.items():
        sample = daily.loc[mask]
        for level in LEVELS:
            rows.append(dict(sample=name, nominal_pct=level, **summarize(sample, level)))
    return pd.DataFrame(rows)


def report(daily, results, capacity_supplied):
    scored = daily.dropna(subset=["peak_load_mw"])
    fixed = daily.fixed_mw.iloc[0]
    capacity = daily.capacity_mw.iloc[0]
    label = "User-specified scenario" if capacity_supplied else "Illustrative scenario"
    lines = [
        "# Uncertainty and high-load scenarios for Rajasthan",
        "",
        f"The evaluation spans 2021–2022. Of {len(daily)} calendar days, {len(scored)} have measured "
        "peak load met. A missing measurement stays blank. The matched subset requires the same "
        "load history as the original five-model comparison. This study uses development data only.",
        "",
        "## Central forecast and prediction intervals",
        "",
        "At 6 PM IST on the previous day, persistence copies the latest original peak through two "
        "calendar days before the target (D−2). Historical delivery times are unavailable, so "
        "availability by then is assumed. Each past forecast follows the same rule. Its signed residual "
        "is the original peak minus the forecast. Positive residuals mean the forecast was too low.",
        "",
        "Each day uses observed errors from D−366 through D−2, a rolling 365-day window with at least "
        "30 errors. The first validation forecasts use earlier development errors. As time advances, "
        "newly observable errors enter the window. The persistence rule has no fitted coefficients. "
        "The released quality-controlled observations enter scoring only.",
        "",
        "Sort the absolute residuals. For n available errors and target fraction p, take the error "
        "at rank ceil((n + 1) × p), counting from one and rounding up. Subtract and add that value to "
        "the central forecast. Coverage counts measured peaks inside the endpoints, including ties. "
        "Width is the full distance from lower to upper bound in MW.",
        "",
        "| Sample | Target | Covered / scored | Coverage | Average width (MW) |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in results.itertuples():
        lines.append(f"| {r.sample} | {r.nominal_pct}% | {r.covered}/{r.n} | "
                     f"{r.coverage_pct:.2f}% | {r.mean_width_mw:,.1f} |")
    overall = results[results["sample"] == "All measured"].set_index("nominal_pct")
    extra_width = overall.at[90, "mean_width_mw"] - overall.at[80, "mean_width_mw"]
    extra_hits = overall.at[90, "covered"] - overall.at[80, "covered"]
    lines.extend([
        "",
        f"Moving from 80% to 90% covered {extra_hits} additional peaks at an average cost of "
        f"{extra_width:,.1f} MW of extra width. The high-load row uses all measured high-load days, "
        "including those outside the matched comparison.",
        "",
        "## High load and capacity",
        "",
        f"The fixed high-load group starts at **{fixed:,.1f} MW**, the 90th percentile of eligible "
        "original training labels through December 30, 2020. This applies the evaluation protocol’s "
        "percentile method at the earlier validation origin. A percentile is a cutoff in sorted "
        "measurements. A fixed line is easy to compare across years, but growth makes it easier "
        "to cross each year.",
        "",
        "For detecting locally unusual peaks I prefer a rolling seasonal reference. For each date, "
        "take the 90th percentile of the previous three years of original peaks through D−2 in the "
        "same season. Winter covers Dec–Feb, pre-monsoon Mar–May, monsoon Jun–Sep and post-monsoon "
        "Oct–Nov. This tracks growth with a delay. A capacity planning limit should instead be "
        "specified in MW independently of historical percentiles.",
        "",
        f"**{label} of {capacity:,.1f} MW.** This is a comparison line for supplied power. "
        "No verified daily available supply or unconstrained demand series enters this study. "
        "A measured peak can be capped by supply even when people need more electricity. "
        "These results cannot quantify shortages, outages or unmet demand.",
        "",
        "Each signed residual creates one scenario by adding it to today’s central forecast. "
        "The scenario share is the fraction strictly above the line. The high-load subgroup above "
        "includes ties. Exceedance uses a strict greater-than comparison. Each past error receives "
        "equal weight, assuming recent errors are relevant at today’s load and weather conditions.",
        "",
        "| Line | Period | Mean scenario share | Observed exceedances | Observed rate |",
        "|---|---|---:|---:|---:|",
    ])
    for key in LIMITS:
        valid = scored.dropna(subset=[key + "_share"])
        for period, group in [("Overall", valid), *valid.groupby(valid.index.year)]:
            hits = group[key + "_exceeded"]
            lines.append(f"| {key} | {period} | {group[key + '_share'].mean():.2%} | "
                         f"{hits.sum()}/{len(group)} | {hits.mean():.2%} |")
    yearly = scored.fixed_exceeded.groupby(scored.index.year).mean()
    lines.extend([
        "",
        f"The fixed line was exceeded on {yearly[2021]:.2%} of measured days in 2021 and "
        f"{yearly[2022]:.2%} in 2022. The seasonal line reduced the year-to-year gap, but even "
        f"that line was crossed on {scored.seasonal_exceeded.mean():.2%} of days overall. "
        "Neither line isolated the rarest 10% of validation days. "
        "A historical 90th percentile describes the reference sample.",
        "",
        "### Do similar scenario shares lead to similar observed frequencies?",
        "",
        "Each cell shows the average scenario share, the measured frequency and the number of "
        "days in that band. A dash means no days. Lower boundaries are included. The last band includes 100%.",
        "",
        "| Share band | Fixed | Seasonal | Capacity |",
        "|---|---:|---:|---:|",
    ])
    for i in range(5):
        cells = []
        for key in LIMITS:
            share = scored[key + "_share"]
            mask = share.between(i/5, (i+1)/5, inclusive="both" if i == 4 else "left")
            observed = scored.loc[mask, key + "_exceeded"]
            cells.append(f"{share[mask].mean():.1%} vs {observed.mean():.1%} ({len(observed)})"
                         if len(observed) else "—")
        lines.append(f"| {20*i}–{20*(i+1)}% | " + " | ".join(cells) + " |")
    example = daily.iloc[-1]
    middle = scored.loc[scored.fixed_share.between(.4, .6, inclusive="left")]
    lines.extend([
        "",
        f"On {example.name.date()}, the forecast was **{example.persistence_mw:,.0f} MW**. The 80% "
        f"interval was {example.lower_80_mw:,.0f}–{example.upper_80_mw:,.0f} MW and the 90% interval "
        f"was {example.lower_90_mw:,.0f}–{example.upper_90_mw:,.0f} MW. Of {example.past_error_count} "
        f"scenarios, {round(example.fixed_share*example.past_error_count)} exceeded the fixed line and "
        f"{round(example.capacity_share*example.past_error_count)} exceeded the capacity line.",
        "",
        f"For the fixed line, the middle band averaged {middle.fixed_share.mean():.1%} while "
        f"{middle.fixed_exceeded.mean():.1%} of {len(middle)} peaks crossed. "
        "Treat these shares as risk scenarios. Similar average rates can conceal differences within "
        "bands. Some bands contain few days, adjacent days share errors, and demand growth or a "
        "weather shock can change the error distribution. Nominal coverage is not guaranteed under "
        "distribution shift.",
        "",
        "## Possible improvements",
        "",
        "The rank correction follows split conformal reasoning. Standard conformal coverage relies "
        "on errors being interchangeable across dates, a strong assumption here. A rolling or adaptive "
        "conformal procedure could adjust to recent misses. Quantile regression could learn separate "
        "lower and upper bounds from issuance-time features, allowing wider or asymmetric ranges on "
        "volatile days. Both approaches need fresh chronological evaluation of width, coverage and "
        "upper-tail misses before adoption.",
        "",
        "Run `python scripts/10_evaluate_uncertainty.py --capacity-mw 15000` with a positive capacity "
        "in MW, replacing 15000 as needed. Omitting the option uses the illustrative 15,000 MW line. "
        "The script regenerates [summary results](uncertainty_results.csv) and the local daily file "
        "`data/processed/uncertainty_validation.csv`. Each share is stored as a fraction from 0 to 1. "
        "See the [electricity data audit](electricity_data_audit.md) and [protocol](../docs/evaluation_protocol.md).",
    ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capacity-mw", type=float, help="Positive comparison line in MW")
    args = parser.parse_args()
    try:
        capacity = positive_mw(args.capacity_mw if args.capacity_mw is not None else 15000)
    except ValueError as exc:
        parser.error(str(exc))
    daily = evaluate(capacity)
    results = interval_results(daily)
    analysis = report(daily, results, args.capacity_mw is not None)
    daily.to_csv(DATA / "uncertainty_validation.csv")
    results.to_csv(REPORTS / "uncertainty_results.csv", index=False)
    (REPORTS / "risk_analysis.md").write_text(analysis, encoding="utf-8")
    print(results.to_string(index=False))
