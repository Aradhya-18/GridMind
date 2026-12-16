# Phase II-C | Forecasting changes in Rajasthan’s peak load

**Extended CatBoost had the lowest pooled errors, 4.5639% MAPE and 502.50 MW MAE.** The gain over persistence was 0.0648 percentage points and 4.37 MW. The gain over the prior extended Elastic Net was about 0.0036 percentage points and 1.48 MW. Differences use unrounded scores. No candidate reached the 4% pooled objective.

## Comparison on the same 1,749 measured days

Each cell shows **MAPE / MAE in MW**. MAE averages absolute misses. MAPE divides each miss by that day’s measured peak and averages the percentages. Smaller peaks give the same MW error more weight in MAPE. Lower values are better.

| Residual model | Core | Extended |
|---|---:|---:|
| CatBoost | 4.6962% / 521.34 | 4.5639% / 502.50 |
| LightGBM | 4.8261% / 538.18 | 4.6340% / 511.78 |
| GAM | 4.6295% / 513.82 | 4.6817% / 517.74 |
| HistGradientBoosting | 4.7846% / 534.26 | 4.6342% / 511.75 |

Persistence scored 4.6287% / 506.86 MW. The archived Phase II-B extended Elastic Net scored 4.5675% / 503.97 MW. Of the four new models only extended CatBoost improved on both references on both metrics. The extended features improved all three tree methods compared with their core versions but increased GAM error.

## Stability of the extended models

Each cell again shows MAPE / MAE in MW. The last row is a separate subset of dates in the two final development years with complete core inputs. It overlaps the annual rows and receives no additional weight.

| Period | Days | Persistence | CatBoost | LightGBM | GAM | HistGradientBoosting |
|---|---:|---:|---:|---:|---:|---:|
| 2018 | 359 | 3.9494% / 390.44 | 3.9333% / 393.17 | 4.0802% / 409.42 | 4.0717% / 407.92 | 4.0411% / 404.97 |
| 2019 | 361 | 4.4039% / 448.28 | 4.2610% / 433.80 | 4.2413% / 430.20 | 4.3282% / 440.29 | 4.2346% / 429.57 |
| 2020 | 316 | 4.7497% / 501.58 | 4.7607% / 503.02 | 4.8579% / 516.40 | 5.1061% / 542.84 | 4.8850% / 518.87 |
| 2021 | 352 | 5.1817% / 579.07 | 4.9725% / 558.28 | 4.9589% / 560.69 | 5.0251% / 570.87 | 4.9494% / 558.13 |
| 2022 | 361 | 4.8837% / 615.45 | 4.9234% / 625.07 | 5.0645% / 643.40 | 4.9353% / 630.60 | 5.0967% / 648.68 |
| 2021-22 complete | 628 | 4.8951% / 588.19 | 4.8327% / 584.98 | 4.9533% / 602.26 | 4.8718% / 594.98 | 4.9549% / 602.51 |

CatBoost beat persistence on both metrics in 2019 and 2021. In 2018 its percentage error improved but its MW error increased. It lost on both measures in 2020 and 2022. In 2022 every extended candidate had higher MAE than persistence. The small pooled lead does not establish a reliable advantage for future years.

## How the experiment works

For each target, persistence copies the latest original peak assumed available by 18:00 IST on the previous day, at most through two calendar days before the target. Historical arrival timestamps are unavailable. Each learner predicts the signed change from persistence using original labels. Its final forecast adds that change to persistence. Released quality-controlled peaks enter scoring only.

The [prespecified settings](../docs/phase_iic_protocol.md) use the [same calendar and features](../docs/phase_ii_protocol.md) as Phase II-B. Each year from 2018 through 2022 was forecast after fitting from 2014 through December 30 of the previous year. Missing predictors use training medians. Coefficients, spline knots and trees stay fixed within each year. The daily inputs update with observable reports. Core has eight calendar and load variables. Extended adds eleven measures of recent changes, trend, variability, weekday history, errors and report age.

CatBoost, LightGBM and HistGradientBoosting build trees in sequence to reduce the previous prediction errors. CatBoost uses symmetric trees here. LightGBM grows a promising leaf at a time. HistGradientBoosting groups feature values into bins to evaluate splits. The Gaussian generalized additive model (GAM) adds separate smooth curves for continuous features and linear effects for flags and report age. Cubic splines join small polynomial curves, and a ridge penalty limits coefficient size. This form excludes interactions between predictors.

The script checks the [training folds](phase_ii_folds.csv), persistence forecasts, measured labels and complete-core flags against Phase II-B. All 1,826 dates matched. The same 77 missing outcomes were excluded for every method. Pooled scores weight each measured date equally. These are development comparisons on previously studied data. No final period or prospective trial records were used.

## Reproduction

Install the pinned requirements. With the cleaned electricity calendar available, run `python scripts/12_phase_ii.py` if Phase II-B outputs are absent, then `python scripts/13_phase_iic.py`. See [all 70 score rows](phase_iic_results.csv) and local daily forecasts in `data/processed/phase_iic_predictions.csv`. Additional columns give root mean squared error (larger misses receive more weight), bias (mean forecast minus measurement), and MAE gain (persistence MAE minus candidate MAE).
