# Phase II-A and II-B | Can recent load changes improve persistence?

**Extended Elastic Net had the lowest pooled MAPE (4.567%) and MAE (503.97 MW).** Its advantage over persistence was 0.061 percentage points and 2.89 MW. It beat persistence on both metrics in 2019 and 2021, but lost on both in the other three years. No model reached the pooled target below 4%. The small average gain gives limited evidence for replacing persistence.

## Design

The [protocol](../docs/phase_ii_protocol.md) was recorded before this run. The first fold trained from 2014 through December 30, 2017 and predicted 2018. Each January the training history expanded by one year. The model stayed fixed inside the year while the available observations advanced daily. Only the 2014–2022 development calendar was used. The scores describe previously studied historical data.

For target date D the forecaster assumes original daily peaks through D−2 were available by 6 PM IST on D−1. Exact historical delivery times are unknown. Persistence copies the latest such peak. A residual is the original target peak minus that forecast. The model learns this signed change from past dates, then adds its predicted change to persistence. The quality-controlled peak is used only for scoring.

Core includes calendar seasonality, trend, weekend and fixed national holidays, two load lags and a seven-day average. Extended adds 11 measures of movement, trend, volatility, weekday history, recent errors and report age. The seven-day slope estimates MW gained per day along a fitted straight line. Relative volatility divides the standard deviation by the mean. The recent signed error indicates whether persistence has been underpredicting or overpredicting. The comparison evaluates the feature group together and cannot isolate individual effects.

Ridge limits the size of linear coefficients. Elastic Net can also set coefficients to zero. Random Forest averages decision trees. XGBoost builds successive trees to correct earlier errors. Each feature set and model has its own training-only median imputer. Only linear models standardize inputs, using training means and scales. All settings were fixed without tuning.

## Paired comparison

MAE averages the absolute size of the daily miss in MW. MAPE divides each absolute miss by that day's measured peak and averages the percentages. Smaller peaks therefore give the same MW miss more weight in MAPE. Each pooled date has equal weight. Lower is better for both metrics.

| Model | Core MAPE | Core MAE (MW) | Extended MAPE | Extended MAE (MW) |
|---|---:|---:|---:|---:|
| Persistence (reference) | 4.629% | 506.86 | 4.629% | 506.86 |
| Ridge | 4.642% | 514.70 | 4.589% | 507.07 |
| Elastic Net | 4.622% | 511.08 | **4.567%** | **503.97** |
| Random Forest | 4.842% | 539.84 | 4.630% | 511.20 |
| XGBoost | 4.733% | 526.14 | 4.585% | 504.40 |

The extra history improved both pooled metrics for all four residual models relative to their core versions. Only extended Elastic Net and extended XGBoost beat persistence on both metrics. Their MAEs differed by just 0.43 MW.

## Stability across years

| Forecast year | Training labels | Scored days | Persistence MAPE | Persistence MAE (MW) | Extended Elastic Net MAPE | Extended Elastic Net MAE (MW) |
|---|---:|---:|---:|---:|---:|---:|
| 2018 | 1,387 | 359 | 3.949% | 390.44 | 3.958% | 395.08 |
| 2019 | 1,746 | 361 | 4.404% | 448.28 | 4.233% | 432.14 |
| 2020 | 2,107 | 316 | 4.750% | 501.58 | 4.772% | 506.02 |
| 2021 | 2,423 | 352 | 5.182% | 579.07 | 5.014% | 565.88 |
| 2022 | 2,775 | 361 | 4.884% | 615.45 | 4.894% | 621.95 |

Of 1,826 dates, 77 lacked measured outcomes. All nine forecasts were available on the same remaining 1,749 days. Of these, 231 had incomplete core histories. Missing intervals stayed on the calendar. Only predictors could be imputed.

On the earlier 628 complete-core dates in 2021–2022, persistence scored 4.895% and 588.19 MW. Extended Ridge scored 4.793% and 581.67 MW, while extended Elastic Net scored 4.836% and 587.43 MW. This subset overlaps the pooled results. The annual refit differs from the earlier single training origin. Rankings depend on the sample, and these scores cannot establish future accuracy.

## Reproduction

Run `python scripts/12_phase_ii.py` from the project root with the cleaned electricity calendar. See [annual and pooled metrics](phase_ii_results.csv) and [training cutoffs](phase_ii_folds.csv). Daily predictions are saved locally in `data/processed/phase_ii_predictions.csv`. The score table also includes RMSE (root mean squared error, which emphasizes large misses), bias (mean prediction minus measurement) and MAE gain (persistence MAE minus model MAE).
