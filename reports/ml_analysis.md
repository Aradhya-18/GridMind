# Traditional ML validation for Rajasthan

Set A's lowest MAE was 899.1 MW (Random Forest). Its MAE minus persistence MAE was +310.9 MW. Negative differences favor the ML candidate.

## Design

Training used 2,016 eligible days from the baseline's 2014–2020 window, ending by December 30. Models learn the original reported peak; held-out 2021–2022 labels are the publisher's QC peak. At 6 PM IST on D−1 we assume the original D−2 report is available. Publication times are unknown. The development reader excludes 2023 onward before numeric conversion.

A uses the eight baseline predictors. B adds Jaipur's realized daily minimum, maximum and mean temperature, relative humidity, precipitation and shortwave radiation. C adds those six measures for each of the six cities. **B and C are retrospective scientific benchmarks. Their target-day weather is available after forecast issuance.** Model comparisons use the same baseline-eligible dates. Schemas were fixed in advance. Any missing weather uses a median learned inside each training fold. No data-driven feature selection or validation-based preprocessing was used.

Three expanding training folds predict 2018, 2019 and 2020 respectively using only earlier training rows. The last permitted training label is two calendar days before the start of each fold. Each tree family tries two depths and 80 trees per configuration. Selection minimizes the average fold MAE against original reported load. Each chosen pipeline is refitted on the full training window, then held fixed through validation.

## How the models work

A Random Forest trains many decision trees on resampled days and averages their predictions. Gradient Boosting builds small trees in order: each tree revises where the current prediction is too high or low. XGBoost also adds corrective trees, but penalizes complicated trees and uses grouped feature values to search for splits efficiently. Tree predictions can struggle when the validation period contains higher loads than the training period.

The interpretable B regression uses the eight controls, Jaipur's mean temperature T and max(T−25, 0). Below 25 °C its slope is -27.4 MW per °C. Above 25 °C it is +96.5 MW per °C at fixed controls. These describe associations.

## Overall scores

| Experiment | Model | Group | Days | MAE MW | RMSE MW | MAPE % | Bias MW |
|---|---|---|---:|---:|---:|---:|---:|
| reference | Persistence | all | 628 | 588.2 | 824.9 | 4.90 | -30.2 |
| A | Random Forest | all | 628 | 899.1 | 1120.9 | 6.92 | -527.0 |
| A | Gradient Boosting | all | 628 | 1210.4 | 1523.9 | 9.09 | -916.8 |
| A | XGBoost | all | 628 | 943.5 | 1172.0 | 7.18 | -595.4 |
| B | Random Forest | all | 628 | 859.0 | 1068.2 | 6.56 | -566.5 |
| B | Gradient Boosting | all | 628 | 945.4 | 1147.2 | 7.13 | -749.8 |
| B | XGBoost | all | 628 | 984.6 | 1234.4 | 7.43 | -781.0 |
| B | Piecewise linear | all | 628 | 594.0 | 764.1 | 4.78 | -213.6 |
| C | Random Forest | all | 628 | 858.4 | 1071.9 | 6.55 | -563.7 |
| C | Gradient Boosting | all | 628 | 945.1 | 1159.7 | 7.08 | -757.6 |
| C | XGBoost | all | 628 | 958.8 | 1192.4 | 7.19 | -772.8 |

MAE averages absolute misses. RMSE squares each miss before averaging and taking the square root, giving large misses extra weight. MAPE averages the absolute miss divided by that day's actual load, expressed as a percentage. Bias averages prediction minus actual; negative values mean underprediction.

## Seasonal and high-load performance

High load is actual validation peak ≥ 11,840.5 MW, the 90th percentile of eligible original training labels. The threshold is fixed before validation. With rising demand, more than 10% of validation days may qualify. Winter is Dec–Feb, pre-monsoon Mar–May, monsoon Jun–Sep and post-monsoon Oct–Nov. The table shows the best A model alongside persistence. The results CSV contains every candidate and group.

| Experiment | Model | Group | Days | MAE MW | RMSE MW | MAPE % | Bias MW |
|---|---|---|---:|---:|---:|---:|---:|
| reference | Persistence | winter_DJF | 163 | 460.2 | 682.9 | 3.36 | -16.3 |
| reference | Persistence | pre_monsoon_MAM | 151 | 586.0 | 861.4 | 5.24 | +25.4 |
| reference | Persistence | monsoon_JJAS | 202 | 760.0 | 972.9 | 6.51 | -22.6 |
| reference | Persistence | post_monsoon_ON | 112 | 467.7 | 655.4 | 3.76 | -139.6 |
| reference | Persistence | high_load | 428 | 510.2 | 691.5 | 3.75 | -141.5 |
| A | Random Forest | winter_DJF | 163 | 1035.3 | 1259.8 | 7.02 | -801.1 |
| A | Random Forest | pre_monsoon_MAM | 151 | 846.2 | 1086.1 | 7.06 | -476.7 |
| A | Random Forest | monsoon_JJAS | 202 | 899.9 | 1114.0 | 7.37 | -321.8 |
| A | Random Forest | post_monsoon_ON | 112 | 770.6 | 952.3 | 5.74 | -565.9 |
| A | Random Forest | high_load | 428 | 984.6 | 1174.5 | 6.85 | -901.2 |

## Permutation importance

For each fitted candidate we shuffled one validation column five times. The mean increase in MAE (MW) measures how much that model relied on the column. A negative result means shuffling improved the score. Nearby cities and load lags share information, so one feature can substitute for another. Shuffling across seasons can create unrealistic days. Importance measures model reliance and cannot establish cause. The repeat spread in the CSV describes shuffling variability, not a confidence interval.

- A (Random Forest): safe_load_lag_2d_mw (+767.4 MW), safe_load_mean_7d_mw (+147.6 MW), safe_annual_cos (+35.6 MW)
- B (Piecewise linear): safe_load_lag_2d_mw (+1071.3 MW), safe_annual_cos (+126.0 MW), jaipur_temp_mean_c (+88.3 MW)
- C (Random Forest): safe_load_lag_2d_mw (+688.6 MW), safe_load_mean_7d_mw (+143.4 MW), jaipur_precipitation_sum_mm (+20.5 MW)

Training, tuning, validation, importance, model reload checks and CSV export took 43.9 seconds. The models/traditional_ml manifest records exact training and validation dates, ordered inputs, parameters, seed and candidate timings. Run scripts/06_train_ml.py with the project interpreter to reproduce.
