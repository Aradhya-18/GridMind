# Final evaluation of persistence intervals and high-load scenarios

The [frozen protocol](../docs/evaluation_protocol.md) covers 1 January 2023 through 28 April 2024. Of 484 days, 483 had a measured quality-controlled peak load met and 476 qualified for the common model comparison. The primary results use those 476 matched dates. All 306 protocol high-load days were matched.

## How often did the intervals contain the measured peak?

Coverage counts peaks inside or on the bounds. Width measures the distance between bounds in MW. The gap is coverage minus the target in percentage points.

| Sample | Target | Covered | Coverage | Gap | Mean width (MW) |
|---|---:|---:|---:|---:|---:|
| Matched | 80% | 388/476 | 81.51% | +1.51 | 2,132.3 |
| Matched | 90% | 432/476 | 90.76% | +0.76 | 3,072.6 |
| All measured | 80% | 393/483 | 81.37% | +1.37 | 2,130.3 |
| All measured | 90% | 439/483 | 90.89% | +0.89 | 3,072.2 |
| At least 13,784 MW | 80% | 269/306 | 87.91% | +7.91 | 2,142.8 |
| At least 13,784 MW | 90% | 291/306 | 95.10% | +5.10 | 3,053.3 |
| At least 11,840.5 MW | 80% | 357/423 | 84.40% | +4.40 | 2,139.2 |
| At least 11,840.5 MW | 90% | 391/423 | 92.43% | +2.43 | 3,069.9 |

The wider interval captured 44 extra matched peaks at an average cost of 940.3 MW in additional width. Coverage varied over time. Across measured days the 80% interval covered 78.02% in 2023 and 91.60% in partial 2024. The latter covers only January through April 28, so the seasons differ. Neither nominal level guarantees future coverage.

## How well did scenario shares match observed frequencies?

Each past signed error (original peak minus persistence) added to the central forecast gives one possible peak. The share strictly exceeding a line is compared with how often measured peaks exceeded it. High-load interval groups above include ties. Here the gap is mean share minus observed rate, in percentage points.

| Line on matched dates | Mean share | Observed | Rate | Gap |
|---|---:|---:|---:|---:|
| Final protocol, 13,784 MW | 64.47% | 306/476 | 64.29% | +0.18 |
| Original validation, 11,840.5 MW | 87.70% | 423/476 | 88.87% | −1.17 |
| Rolling seasonal | 39.43% | 189/476 | 39.71% | −0.28 |
| Illustrative capacity, 15,000 MW | 47.88% | 225/476 | 47.27% | +0.61 |

The fixed lines are the 90th percentiles of eligible original labels through December 30 of 2022 and 2020 respectively. The seasonal line uses the same season in the trailing three years through two days before the target. Growth makes historical thresholds common. Even the seasonal line was crossed on nearly four in ten matched days.

Overall averages conceal calibration errors. For the original validation line, the lowest band averaged 8.19% but 8 of 30 peaks exceeded it (26.67%). For illustrative capacity, the 60–80% band averaged 74.78% but only 20 of 31 peaks exceeded it (64.52%). The five original bands include the lower boundary and only the last includes its upper boundary. Small groups and overlapping error windows limit precision. Treat shares as scenarios. Supplied peak power alone cannot establish shortages without unconstrained demand and verified available supply.

## Reproduction and limits

Run `python scripts/10_final_uncertainty.py`. The script verifies persistence against the archived predictions. At 6 PM IST the previous day, the latest original report through two days before the target is assumed available. Historical arrival times are unverified. The [validation method](risk_analysis.md) uses the previous 365 calendar days ending at that cutoff, with at least 30 errors. Newly observable errors enter by the frozen rule. The absolute error at the rounded-up rank (error count + 1) times the target fraction sets the distance on either side of persistence. No parameters were adjusted. Earlier final evaluations already existed, so this is a further assessment on the same historical period. Future changes need independent evaluation.

[Interval results](final_uncertainty_results.csv) · [Calibration by band and sample](final_risk_calibration.csv) · Local daily output in `data/processed/uncertainty_final.csv`.
