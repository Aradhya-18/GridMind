# Next-day validation of five load baselines

Training spans 2014–2020. Validation and model selection span 2021–2022. The reserved period is 2023-01-01 through the archive end of 2024-04-28. Only development dates are admitted by the reader. No random splitting.

Daily rolling origins use fixed regression coefficients learned from 2,016 complete training rows. At 18:00 IST on D−1, D−2 is the newest complete load assumed published. The first issue is 2020-12-31 at 18:00, so the latest permitted training label is dated 2020-12-30. During validation the origin advances daily and newly available original loads enter the history. Publication timestamps and as-issued revisions are unavailable, so operational availability is an assumption.

The response is daily peak power supplied. Historical fitting uses original reported MW, because later QC revisions can use future readings. Validation scores compare against the released QC target peak_load_mw. The two series measure the same quantity but can differ on corrected days.

## Forecast formulas

- Persistence copies the most recent reported peak dated D−2 or earlier. When D−2 is blank it looks farther back.
- Seasonal naive copies the original D−7 peak, using the same weekday one week earlier.
- Moving average takes the sum of the seven original daily peaks D−8 through D−2 divided by seven. The Set A definition requires seven measurements. A gap makes the forecast missing.
- Linear Regression predicts intercept + sum(coefficient × standardized feature). It chooses the coefficients that minimize the sum of squared training errors. Calendar terms describe annual seasonality, growth, weekends and fixed holidays. The lag and mean terms describe recent and weekly load history.
- Ridge uses the same inputs and prediction formula and minimizes squared errors + α × sum of squared coefficients. The intercept is unpenalized. We fixed α = 1 before scoring. The penalty discourages large weights on overlapping load histories.

## Validation results

Of 730 calendar dates, 713 had labels and 628 had both a label and all five forecasts. Missing rows were excluded jointly. Scores describe that common sample. The CSV also gives separate scores for each validation year.

| Model | Days | MAE (MW) | RMSE (MW) | MAPE (%) | Bias (MW) |
|---|---:|---:|---:|---:|---:|
| Persistence | 628 | 588.19 | 824.93 | 4.90 | -30.25 |
| Linear Regression | 628 | 596.42 | 797.84 | 4.89 | -119.10 |
| Ridge | 628 | 596.76 | 798.16 | 4.89 | -119.45 |
| Moving average | 628 | 751.95 | 1036.04 | 6.23 | -74.68 |
| Seasonal naive | 628 | 1026.93 | 1378.84 | 8.48 | -99.98 |

Selected by lowest pooled MAE: **Persistence**. Each day has equal weight. Use this as a development benchmark. The validation ranking is not a final-test result.

For each day let e = forecast − actual. MAE is mean(|e|), the typical absolute miss. RMSE is sqrt(mean(e²)), giving larger misses more weight. MAPE is 100 × mean(|e| / actual), the average miss relative to each day's positive actual peak. Bias is mean(e): positive means overprediction.

## Learned coefficients

Both models use the same training-only feature means and standard deviations. A coefficient is the change in predicted MW for a one-training-standard-deviation increase in that feature, holding the rest fixed. For a binary flag, divide its coefficient by its training standard deviation to obtain the full 0-to-1 change. The intercept is predicted MW when all inputs equal their training averages. Correlated inputs make individual weights difficult to interpret as separate effects; these coefficients do not establish causation.

| Input | Training SD | Linear (MW) | Ridge (MW) |
|---|---:|---:|---:|
| Intercept | — | 9703.84 | 9703.84 |
| safe_annual_sin | 0.702 | -28.17 | -28.28 |
| safe_annual_cos | 0.712 | 86.35 | 86.41 |
| safe_trend_days | 721.318 | 130.44 | 130.55 |
| safe_is_weekend | 0.452 | -27.92 | -28.02 |
| safe_is_fixed_national_holiday | 0.097 | -16.64 | -16.60 |
| safe_load_lag_2d_mw | 1570.213 | 1247.13 | 1238.11 |
| safe_load_lag_7d_mw | 1547.412 | 71.53 | 65.10 |
| safe_load_mean_7d_mw | 1501.523 | 51.48 | 66.11 |
