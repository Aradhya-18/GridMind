# Frozen economic strategies on the final calendar

**The quantile plan had the lowest simulated cost at ratios of 2, 5 and 10 in both samples.** At equal penalties the central and quantile strategies were effectively tied. The ranking depended on which seven additional dates were included.

## Design

This replay extends the [development protocol](../docs/economic_protocol.md) to 1 January 2023 through 28 April 2024. The final calendar contains 484 days. One missing quality-controlled peak leaves 483 eligible dates. The [forecast comparison](final_evaluation.md) required additional model inputs and scored 476 of those dates. The second table uses that exact subset. Neither table includes prospective observations. Previous analyses already used these historical outcomes, so this is a further evaluation on the same period.

At 6 PM IST on the preceding day, central planning copies the latest original peak assumed available through two days before the target. Historical receipt times remain unverified. Reserve adds 5%. The quantile rule adds each past signed error (original peak minus prior persistence forecast) to the central plan. It uses at least 30 observed errors from the 365 calendar days ending at the same cutoff. New errors enter as they become available. The released quality-controlled peaks enter scoring alone.

One excess MW costs one abstract cost unit (CU) per event. One insufficient MW costs r units. The quantile strategy takes the first sorted scenario reaching a cumulative fraction r/(1+r), with a floor of zero MW. This balances the extra penalty of planning too much against the avoided penalty of planning too little. Ratios 1, 2, 5 and 10 correspond to 50%, 66.67%, 83.33% and 90.91%. No rule, ratio, margin or window was retuned.

Both MW columns average the daily gap over all dates, including zeros. A day exceeds the plan only when the peak is strictly higher. Total cost sums excess MW plus r times insufficient MW across days. Relative cost divides by central cost at the same ratio and expresses the result as a percentage. Compare strategies within each ratio.

## All 483 eligible dates

| Ratio | Plan | Total CU | Relative cost | Excess MW | Insufficient MW | Exceedances |
|---:|---|---:|---:|---:|---:|---:|
| 1:1 | Central | 315,901.50 | 100.00% | 319.6 | 334.4 | 263 (54.45%) |
| 1:1 | Reserve | 448,651.70 | 142.02% | 821.0 | 107.8 | 77 (15.94%) |
| 1:1 | Quantile | 315,836.50 | 99.98% | 377.8 | 276.1 | 226 (46.79%) |
| 2:1 | Central | 477,420.50 | 100.00% | 319.6 | 334.4 | 263 (54.45%) |
| 2:1 | Reserve | 500,741.90 | 104.88% | 821.0 | 107.8 | 77 (15.94%) |
| 2:1 | Quantile | 427,355.50 | 89.51% | 520.6 | 182.1 | 159 (32.92%) |
| 5:1 | Central | 961,977.50 | 100.00% | 319.6 | 334.4 | 263 (54.45%) |
| 5:1 | Reserve | 657,012.50 | 68.30% | 821.0 | 107.8 | 77 (15.94%) |
| 5:1 | Quantile | 616,351.50 | 64.07% | 797.1 | 95.8 | 73 (15.11%) |
| 10:1 | Central | 1,769,572.50 | 100.00% | 319.6 | 334.4 | 263 (54.45%) |
| 10:1 | Reserve | 917,463.50 | 51.85% | 821.0 | 107.8 | 77 (15.94%) |
| 10:1 | Quantile | 823,934.50 | 46.56% | 1,125.7 | 58.0 | 42 (8.70%) |

## 476 matched forecast dates

| Ratio | Plan | Total CU | Relative cost | Excess MW | Insufficient MW | Exceedances |
|---:|---|---:|---:|---:|---:|---:|
| 1:1 | Central | 311,928.50 | 100.00% | 321.2 | 334.1 | 257 (53.99%) |
| 1:1 | Reserve | 444,542.50 | 142.51% | 826.0 | 107.9 | 76 (15.97%) |
| 1:1 | Quantile | 312,333.50 | 100.13% | 380.0 | 276.2 | 220 (46.22%) |
| 2:1 | Central | 470,960.50 | 100.00% | 321.2 | 334.1 | 257 (53.99%) |
| 2:1 | Reserve | 495,919.25 | 105.30% | 826.0 | 107.9 | 76 (15.97%) |
| 2:1 | Quantile | 423,492.50 | 89.92% | 523.8 | 182.9 | 157 (32.98%) |
| 5:1 | Central | 948,056.50 | 100.00% | 321.2 | 334.1 | 257 (53.99%) |
| 5:1 | Reserve | 650,049.50 | 68.57% | 826.0 | 107.9 | 76 (15.97%) |
| 5:1 | Quantile | 609,481.50 | 64.29% | 800.0 | 96.1 | 72 (15.13%) |
| 10:1 | Central | 1,743,216.50 | 100.00% | 321.2 | 334.1 | 257 (53.99%) |
| 10:1 | Reserve | 906,933.25 | 52.03% | 826.0 | 107.9 | 76 (15.97%) |
| 10:1 | Quantile | 815,695.50 | 46.79% | 1,129.2 | 58.4 | 41 (8.61%) |

## What changed as the penalty increased?

- **Equal penalties.** The median plan cost 65 CU less than central on all eligible dates (0.02%) and 405 CU more on matched dates (0.13%). There is little evidence of an advantage here.
- **Twice the penalty.** The 5% reserve cut exceedances to 77 days but cost 4.88% more than central. The quantile strategy exceeded its plan on 159 days yet cost 10.49% less than central. Counting misses alone ignores both their size and the cost of unused capacity.
- **Five times the penalty.** The quantile strategy averaged 797.1 MW excess versus 821.0 MW for reserve. It also had fewer exceedances, 73 versus 77.
- **Ten times the penalty.** The quantile plan cut simulated cost by 53.44% relative to central. It also raised mean excess from 319.6 to 1,125.7 MW. The lower loss depends on how heavily the assumed penalty weights insufficient plans.

These illustrative penalties do not measure financial savings. A measured peak above a hypothetical plan cannot establish a shortage. Peak load met measures supplied power, and the daily series lacks duration, hourly prices, unconstrained demand and available supply.

Run `python scripts/11_economic_simulation.py --final` to regenerate the [full results](final_economic_simulation.csv) from the cleaned electricity calendar and archived predictions. The default command still evaluates development dates.
