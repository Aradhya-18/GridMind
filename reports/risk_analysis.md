# Uncertainty and high-load scenarios for Rajasthan

The evaluation spans 2021–2022. Of 730 calendar days, 713 have measured peak load met. A missing measurement stays blank. The matched subset requires the same load history as the original five-model comparison. This study uses development data only.

## Central forecast and prediction intervals

At 6 PM IST on the previous day, persistence copies the latest original peak through two calendar days before the target (D−2). Historical delivery times are unavailable, so availability by then is assumed. Each past forecast follows the same rule. Its signed residual is the original peak minus the forecast. Positive residuals mean the forecast was too low.

Each day uses observed errors from D−366 through D−2, a rolling 365-day window with at least 30 errors. The first validation forecasts use earlier development errors. As time advances, newly observable errors enter the window. The persistence rule has no fitted coefficients. The released quality-controlled observations enter scoring only.

Sort the absolute residuals. For n available errors and target fraction p, take the error at rank ceil((n + 1) × p), counting from one and rounding up. Subtract and add that value to the central forecast. Coverage counts measured peaks inside the endpoints, including ties. Width is the full distance from lower to upper bound in MW.

| Sample | Target | Covered / scored | Coverage | Average width (MW) |
|---|---:|---:|---:|---:|
| All measured | 80% | 558/713 | 78.26% | 1,787.7 |
| All measured | 90% | 638/713 | 89.48% | 2,612.6 |
| Matched | 80% | 497/628 | 79.14% | 1,799.9 |
| Matched | 90% | 564/628 | 89.81% | 2,631.0 |
| High load | 80% | 384/464 | 82.76% | 1,807.5 |
| High load | 90% | 427/464 | 92.03% | 2,655.9 |
| 2021 | 80% | 273/352 | 77.56% | 1,638.7 |
| 2021 | 90% | 316/352 | 89.77% | 2,345.8 |
| 2022 | 80% | 285/361 | 78.95% | 1,932.9 |
| 2022 | 90% | 322/361 | 89.20% | 2,872.7 |

Moving from 80% to 90% covered 80 additional peaks at an average cost of 824.9 MW of extra width. The high-load row uses all measured high-load days, including those outside the matched comparison.

## High load and capacity

The fixed high-load group starts at **11,840.5 MW**, the 90th percentile of eligible original training labels through December 30, 2020. This applies the evaluation protocol’s percentile method at the earlier validation origin. A percentile is a cutoff in sorted measurements. A fixed line is easy to compare across years, but growth makes it easier to cross each year.

For detecting locally unusual peaks I prefer a rolling seasonal reference. For each date, take the 90th percentile of the previous three years of original peaks through D−2 in the same season. Winter covers Dec–Feb, pre-monsoon Mar–May, monsoon Jun–Sep and post-monsoon Oct–Nov. This tracks growth with a delay. A capacity planning limit should instead be specified in MW independently of historical percentiles.

**Illustrative scenario of 15,000.0 MW.** This is a comparison line for supplied power. No verified daily available supply or unconstrained demand series enters this study. A measured peak can be capped by supply even when people need more electricity. These results cannot quantify shortages, outages or unmet demand.

Each signed residual creates one scenario by adding it to today’s central forecast. The scenario share is the fraction strictly above the line. The high-load subgroup above includes ties. Exceedance uses a strict greater-than comparison. Each past error receives equal weight, assuming recent errors are relevant at today’s load and weather conditions.

| Line | Period | Mean scenario share | Observed exceedances | Observed rate |
|---|---|---:|---:|---:|
| fixed | Overall | 65.29% | 464/713 | 65.08% |
| fixed | 2021 | 53.25% | 186/352 | 52.84% |
| fixed | 2022 | 77.03% | 278/361 | 77.01% |
| seasonal | Overall | 42.44% | 310/713 | 43.48% |
| seasonal | 2021 | 36.46% | 124/352 | 35.23% |
| seasonal | 2022 | 48.27% | 186/361 | 51.52% |
| capacity | Overall | 16.61% | 113/713 | 15.85% |
| capacity | 2021 | 4.84% | 10/352 | 2.84% |
| capacity | 2022 | 28.09% | 103/361 | 28.53% |

The fixed line was exceeded on 52.84% of measured days in 2021 and 77.01% in 2022. The seasonal line reduced the year-to-year gap, but even that line was crossed on 43.48% of days overall. Neither line isolated the rarest 10% of validation days. A historical 90th percentile describes the reference sample.

### Do similar scenario shares lead to similar observed frequencies?

Each cell shows the average scenario share, the measured frequency and the number of days in that band. A dash means no days. Lower boundaries are included. The last band includes 100%.

| Share band | Fixed | Seasonal | Capacity |
|---|---:|---:|---:|
| 0–20% | 4.4% vs 7.5% (186) | 3.7% vs 5.2% (306) | 1.8% vs 0.7% (543) |
| 20–40% | 27.9% vs 35.0% (40) | 29.7% vs 36.4% (66) | 29.5% vs 32.1% (28) |
| 40–60% | 50.6% vs 41.4% (29) | 51.0% vs 44.2% (52) | 49.1% vs 42.4% (33) |
| 60–80% | 72.6% vs 78.3% (46) | 72.1% vs 78.6% (98) | 71.6% vs 80.0% (65) |
| 80–100% | 96.6% vs 94.2% (412) | 91.4% vs 89.0% (191) | 85.6% vs 77.3% (44) |

On 2022-12-31, the forecast was **16,439 MW**. The 80% interval was 15,431–17,447 MW and the 90% interval was 14,983–17,895 MW. Of 361 scenarios, 361 exceeded the fixed line and 339 exceeded the capacity line.

For the fixed line, the middle band averaged 50.6% while 41.4% of 29 peaks crossed. Treat these shares as risk scenarios. Similar average rates can conceal differences within bands. Some bands contain few days, adjacent days share errors, and demand growth or a weather shock can change the error distribution. Nominal coverage is not guaranteed under distribution shift.

## Possible improvements

The rank correction follows split conformal reasoning. Standard conformal coverage relies on errors being interchangeable across dates, a strong assumption here. A rolling or adaptive conformal procedure could adjust to recent misses. Quantile regression could learn separate lower and upper bounds from issuance-time features, allowing wider or asymmetric ranges on volatile days. Both approaches need fresh chronological evaluation of width, coverage and upper-tail misses before adoption.

Run `python scripts/10_evaluate_uncertainty.py --capacity-mw 15000` with a positive capacity in MW, replacing 15000 as needed. Omitting the option uses the illustrative 15,000 MW line. The script regenerates [summary results](uncertainty_results.csv) and the local daily file `data/processed/uncertainty_validation.csv`. Each share is stored as a fraction from 0 to 1. See the [electricity data audit](electricity_data_audit.md) and [protocol](../docs/evaluation_protocol.md).
