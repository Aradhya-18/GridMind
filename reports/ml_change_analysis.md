# Can trees improve on persistence when Rajasthan’s peak load changes quickly?

**Yes, on the 123 large-change validation days.** The strongest load-only tree on those days was residual Random Forest with recent load changes and trend. Its mean absolute error (MAE) was 1,052.45 MW, a 76.00 MW reduction from persistence. It still trailed the earlier Ridge baseline at 1,036.76 MW. On the 496 smaller-change days the same forest increased error by 30.64 MW.

Across **all 628 matched dates**, residual XGBoost with recent load history was the only load-only tree to beat persistence. The gain was 11.30 MW (1.92%) and varied by year. Persistence retained the lowest error among the operational comparisons on extreme heat and high-load days. These results support further testing before any model switch.

## Comparison design

For a target day D, GridMind issues at 6 PM IST on D−1. At that point D−1 is incomplete. The operational experiments assume original reports through D−2 have arrived. The historical archive cannot verify publication time. The script checks every lag and seven-day average against original reports. All matched dates have D−2 available under that assumption. Realised weather and outcome-defined group labels are excluded from operational inputs.

The training sample contained 2,016 complete dates between January 9, 2014 and December 30, 2020. Models learned from original reported peak power in megawatts. The end date accounts for the first issuance on December 31. Each model stayed fixed as the daily origin advanced through 2021–2022. Validation used the released quality-controlled peak load met. The program stops reading the processed calendars on December 31, 2022. It checks the dates, persistence values and event membership against the [Prompt 06A audit](persistence_analysis.md).

### Experiment D · Change the prediction target

The direct model learns the daily peak. The residual model learns the difference between the original peak and persistence. The corrected forecast is **persistence + predicted difference**. For example, a predicted difference of −300 MW lowers a 12,000 MW persistence forecast to 11,700 MW. Learning corrections lets the forecast follow the most recent load level even when recent peaks exceed those seen during training.

Both versions use the same eight Set A columns. These are annual sine and cosine, days since the calendar began, weekend and fixed holiday flags, D−2 and D−7 loads, and the seven-day mean ending on D−2. The original direct results for both tree families were reproduced for all dates and high load.

### Experiment E · Change the information supplied

- **E_load** adds the change from D−3 to D−2, change from D−4 to D−2, and D−2 minus the median of D−8 through D−3. It also adds the slope of a straight line fitted through the seven original daily peaks from D−8 to D−2. A positive slope means recent peaks were rising, measured in MW per day.
- **E_levels** adds three realised temperatures to E_load as a retrospective comparison. For daily maximum, minimum and mean temperature separately, take the equal-weight average across the six cities. The maximum feature therefore averages six local maxima.
- **E_changes** adds the three two-day temperature changes to E_load. Each is the six-city value on D minus its value on D−2, in °C. This measures warming or cooling over the same span as the persistence forecast.
- **E_full** adds one more feature to E_changes. The seasonal deviation is the six-city daily mean temperature minus the average for that calendar month over training weather through December 30, 2020. Positive values mean warmer than the historical monthly average.

All weather variants use realised ERA5 temperatures and are retrospective. Their results describe how informative weather was after the day ended. An operational evaluation would need time-stamped forecasts received before issuance and a timely reference temperature.

For comparability, all 20 tree fits used the earlier Set A settings selected by expanding training folds. Each used 80 trees, seed 42 and a median imputer fitted only on training rows. Random Forest used depth 5 with at least four samples per leaf. XGBoost used depth 2, learning rate 0.06, histogram splits and squared error. Keeping these choices fixed isolates the effects of changing the response and features. The estimates describe these settings and this validation sample.

## Thresholds and denominators

Only the pre-validation portion of development determined thresholds. A percentile is the point below which a specified share of the historical values falls. Each cutoff includes ties.

| Group | Definition | Dates |
|---|---|---:|
| All | Same eligible dates for every model | 628 |
| Extreme heat | Six-city daily mean at least 35.5875 °C, training weather’s 95th percentile | 26 |
| High load | Actual peak at least 11,840.5 MW, the 90th percentile of eligible original training labels | 428 |
| Large change | Absolute change from D−1 to D at least 622.2 MW, the 90th percentile of consecutive training QC changes | 123 |

The evaluation groups overlap. All 26 extreme heat dates occurred in 2022. Load growth helps explain why many validation peaks exceed the earlier high-load threshold. Of the 628 dates, 496 had smaller changes and nine lacked a previous-day QC peak. Those nine stay in the overall comparison and have their own row group in the results CSV. The event label describes a one-day change, while the model predicts a correction spanning two days. The event is known only after measurement, so these results cannot justify switching models on the basis of tomorrow’s actual change.

## Operational comparison under the D−2 reporting assumption

Each cell below is MAE in MW. MAE averages the distance between the predicted and measured peaks and gives each date equal weight. Smaller values are better.

| Inputs | Model | Method | All | Heat | High load | Large change |
|---|---|---|---:|---:|---:|---:|
| Reference | Persistence | Rule | 588.19 | **505.08** | **510.22** | 1,128.45 |
| D | Random Forest | Direct | 899.09 | 1,566.56 | 984.57 | 1,159.81 |
| D | Random Forest | Residual | 646.67 | 613.76 | 613.84 | 1,081.10 |
| D | XGBoost | Direct | 943.52 | 1,757.38 | 1,055.88 | 1,134.41 |
| D | XGBoost | Residual | 616.08 | 700.38 | 592.33 | 1,053.89 |
| E_load | Random Forest | Direct | 894.67 | 1,527.14 | 976.98 | 1,162.68 |
| E_load | Random Forest | Residual | 597.45 | 588.67 | 534.50 | **1,052.45** |
| E_load | XGBoost | Direct | 942.55 | 1,777.25 | 1,061.16 | 1,135.34 |
| E_load | XGBoost | Residual | **576.89** | 567.06 | 515.17 | 1,068.75 |

Changing only the training target reduced overall MAE by 252.42 MW for Random Forest and 327.43 MW for XGBoost. Both D residual models still lost to persistence overall. Adding load history reduced their errors further. E_load residual XGBoost narrowed the average signed error from −595.95 MW for its direct version to −68.46 MW. Persistence averaged −30.25 MW. Negative values mean underprediction.

### Where did the gains come from?

| Change group | Days | Persistence MAE | D forest residual | D XGBoost residual | E_load forest residual | E_load XGBoost residual |
|---|---:|---:|---:|---:|---:|---:|
| Large rise | 66 | 908.38 | 961.77 | 909.51 | 864.85 | 853.45 |
| Large fall | 57 | 1,383.26 | 1,219.28 | 1,221.07 | 1,269.67 | 1,318.05 |
| Smaller change | 496 | 457.51 | 540.95 | 510.53 | 488.15 | 458.10 |

Experiment D’s advantage on rapid-change days came from falls. Both E_load residual models lowered average errors on rises and falls. The forest beat persistence on 73 of 123 large changes and XGBoost on 79. The forest had the larger average saving despite fewer wins, because the size of each miss matters. On smaller changes XGBoost was nearly tied with persistence. The [earlier linear and Ridge models](persistence_analysis.md) achieved 1,036.92 and 1,036.76 MW on large changes, respectively, beating every operational tree here.

| Validation year | All days | Persistence MAE | E_load XGBoost residual MAE | Large changes | Persistence MAE on changes | E_load XGBoost residual MAE on changes |
|---|---:|---:|---:|---:|---:|---:|
| 2021 | 289 | 572.42 | 539.74 | 52 | 1,132.73 | 1,073.02 |
| 2022 | 339 | 601.63 | 608.56 | 71 | 1,125.31 | 1,065.63 |

The overall XGBoost advantage reversed in 2022. The saving on large changes was about 60 MW in each year. To check sensitivity to the mix of weeks, I sampled 14-day calendar blocks with replacement 5,000 times and averaged the paired absolute-error savings in each sample. Dates missing from a group stayed blank within the blocks. The middle 95% of simulated E_load XGBoost savings ran from **−8.45 to +29.53 MW overall** and **+24.18 to +95.67 MW on large changes**. These ranges measure sensitivity to the observed weeks. Two years of data and comparisons across multiple candidates limit conclusions about future performance.

## Retrospective weather comparisons

All values are MAE in MW, on the same dates as the operational table. The reference row repeats persistence for comparison.

| Inputs | Model | Method | All | Heat | High load | Large change |
|---|---|---|---:|---:|---:|---:|
| Reference | Persistence | Rule | 588.19 | 505.08 | 510.22 | 1,128.45 |
| E_levels | Random Forest | Direct | 907.86 | 1,569.39 | 1,006.34 | 1,161.20 |
| E_levels | Random Forest | Residual | 566.35 | 504.42 | 502.89 | 1,002.17 |
| E_levels | XGBoost | Direct | 971.66 | 1,684.54 | 1,122.99 | 1,089.68 |
| E_levels | XGBoost | Residual | 566.99 | 493.32 | 500.51 | 1,045.59 |
| E_changes | Random Forest | Direct | 864.10 | 1,503.04 | 937.84 | 1,111.98 |
| E_changes | Random Forest | Residual | 504.56 | 463.13 | 463.41 | **841.25** |
| E_changes | XGBoost | Direct | 970.13 | 1,853.26 | 1,138.85 | 1,060.58 |
| E_changes | XGBoost | Residual | 513.68 | 458.02 | 470.53 | 891.60 |
| E_full | Random Forest | Direct | 849.39 | 1,385.22 | 910.66 | 1,109.41 |
| E_full | Random Forest | Residual | **503.99** | 452.62 | **463.36** | 850.17 |
| E_full | XGBoost | Direct | 965.66 | 1,851.83 | 1,135.20 | 1,053.66 |
| E_full | XGBoost | Residual | 514.51 | **443.85** | 467.32 | 908.90 |

Two-day weather changes were more informative than levels for both residual models. Random Forest MAE fell from 566.35 to 504.56 MW and XGBoost from 566.99 to 513.68 MW. On large changes the residual forest using temperature changes reduced persistence MAE by 25.45%. Adding the deviation from the monthly average barely improved forest MAE overall, worsened XGBoost MAE and increased large-change error for both. This comparison tests the three temperature changes together, so it cannot identify which temperature measure accounts for the gain.

## Audit trail

Run `python scripts/06_train_changes.py` with the GridMind environment. The [results CSV](ml_change_results.csv) gives all 168 model and subgroup combinations. RMSE squares errors before averaging and taking a square root, giving large misses more weight. MAPE averages the absolute miss as a percentage of each measured peak. Bias averages forecast minus actual. Positive MAE gains mean smaller errors than persistence. The two percentile columns give the block ranges for residual models overall and on large changes. The [daily file](../data/processed/ml_change_validation.csv) contains the 628 paired predictions and event flags.

These are exploratory validation results on dates already examined in Prompt 06A. A new independent sample is needed to assess whether the small operational gain persists.
