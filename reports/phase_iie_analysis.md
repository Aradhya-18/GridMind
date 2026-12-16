# Phase II-E | Can averaging improve the day-ahead forecast?

**Equal weights gave the lowest pooled errors, 4.4855% MAPE and 492.85 MW MAE.** This reduced MAE by 14.02 MW versus persistence and 5.45 MW versus the Phase II-D leader. Both MAPE and MAE improved over persistence in every year, although the 2020 advantage was only 0.60 MW. No pooled result reached the 4% MAPE objective.

## Same 1,749 measured days

| Forecast | MAPE | MAE (MW) |
|---|---:|---:|
| Equal weights | 4.4855% | 492.85 |
| Learned weights | 4.5018% | 494.11 |
| Elastic Net, 3 years | 4.5293% | 498.30 |
| Ridge, 3 years | 4.5481% | 499.62 |
| CatBoost, 5 years | 4.5483% | 500.56 |
| XGBoost, 5 years | 4.5751% | 503.86 |
| Persistence | 4.6287% | 506.86 |

MAE averages the absolute difference between the forecast and measured peak. MAPE divides each absolute miss by that day's measured peak before averaging and multiplying by 100. Every measured day counts equally. Of 1,826 forecast days, 77 lacked measured outcomes.

## Why averaging can help

If one model predicts too high and another too low, averaging can cancel some error. The Pearson correlation between signed errors (forecast minus measured load) measures how closely their movements align. A value close to +1 means they tend to move together. All ten pairs were strongly correlated, from 0.9217 for persistence and Ridge to 0.9878 for CatBoost and XGBoost. This leaves limited room for cancellation. These correlations describe the errors and were never used to choose weights.

The equal forecast adds the five predictions and divides by five. The learned version multiplies each forecast by a nonnegative weight and sums them. The weights add to one, so the forecast stays between the lowest and highest member forecasts. Linear programming chooses the weights that minimize past MAPE. For each day a variable must be at least as large as both the signed percentage error and its negative. Minimizing their sum gives the smallest total absolute percentage error.

## Annual walk-forward comparison

Each cell gives MAPE / MAE in MW.

| Year | Days | Persistence | 3-year Elastic Net | Equal | Learned |
|---|---:|---:|---:|---:|---:|
| 2018 | 359 | 3.9494% / 390.44 | 3.9738% / 396.97 | 3.8974% / 388.83 | 3.8974% / 388.83 |
| 2019 | 361 | 4.4039% / 448.28 | 4.1770% / 425.78 | 4.1774% / 424.85 | 4.2725% / 434.36 |
| 2020 | 316 | 4.7497% / 501.58 | 4.7741% / 503.16 | 4.7483% / 500.98 | 4.7598% / 501.25 |
| 2021 | 352 | 5.1817% / 579.07 | 4.9083% / 551.91 | 4.8290% / 541.45 | 4.8282% / 540.15 |
| 2022 | 361 | 4.8837% / 615.45 | 4.8504% / 615.05 | 4.8132% / 609.77 | 4.7882% / 607.43 |

The annual base forecasts follow the [Phase II-D protocol](../docs/phase_iid_protocol.md). At 6 PM IST on the preceding day, original reports are assumed available through two days before the target. Actual historical receipt times are unknown. Each January the optimizer uses only earlier out-of-sample predictions with original reports through December 30. Weights remain fixed for the year. Corrected peaks enter scoring alone.

With no previous walk-forward predictions in 2018, both ensembles start at 20% per member. Across the 1,390 measured days in 2019–2022, equal weights still led with 4.6373% / 519.71 MW versus 4.6579% / 521.31 MW. Learned weights did better in the last two years and on the overlapping 628 complete-core dates (4.6908% / 566.15 MW versus 4.7010% / 567.97 MW). Rankings depend on the period. The shortlist reflects earlier development scores, so independent observations are needed before changing an operational model.

## Reproduction

With Phase II-D outputs and the cleaned electricity calendar present, run `python scripts/15_phase_iie.py`. The development-only reader stops in December 2022. The script checks all five member scores against Phase II-D. Daily forecasts are saved locally in `data/processed/phase_iie_predictions.csv`.

[Protocol](../docs/phase_iie_protocol.md) · [All scores](phase_iie_results.csv) · [Annual weights and cutoffs](phase_iie_weights.csv) · [Error correlations](phase_iie_correlations.csv)
