# Phase II-A | Development protocol

Recorded before the Phase II-B comparison. Earlier development results informed the research question. These are exploratory estimates, with no independent accuracy claim. The objective is pooled MAPE below 4%. Report MAE alongside it, without changing settings in response to the scores.

## Walk-forward design

Read only the 2014–2022 daily electricity calendar. Forecast 2018, 2019, 2020, 2021 and 2022 in separate folds. Fit once per year using the expanding history from January 2014 through December 30 of the previous year. December 31 is incomplete at the first issue. Use every original label with a persistence forecast. During a fold only the observable history updates. Leave 2023–2024 and the prospective trial outside the experiment.

For target day D assume reports through D−2 reached the forecaster by 18:00 IST on D−1. Missing reports stay on the calendar. Persistence uses the latest original peak by that cutoff. Predict the signed difference between the original peak and persistence, then add the prediction to persistence. Released quality-controlled peaks enter scoring only. Historical receipt times are unknown.

## Paired experiments

- Core uses annual sine and cosine with leap years, day trend, weekend, fixed holidays (26 January, 15 August and 2 October), original loads at D−2 and D−7 and the seven-day mean ending D−2.
- Extended adds changes over 1, 2 and 3 days, seven-day least-squares slope, deviation from the preceding six-day median, seven-day minus 28-day mean, seven-day sample standard deviation divided by its mean, mean of the previous four same weekdays, latest observable persistence error, its seven-day signed mean and age in days of the latest report. Windows require all observations. Use calendar lags even across gaps.
- Fit median imputation per training fold. Standardize linear inputs inside that fold. Compare residual Ridge (alpha 1), Elastic Net (alpha 1, L1 fraction 0.5, cyclic solver, 20000 iterations maximum), Random Forest (80 trees, depth 5, minimum leaf 4) and histogram XGBoost (80 trees, depth 2, learning rate 0.06, squared error). Seed 42 for trees. Fixed settings, no hyperparameter or feature search.
- Score all positive measured peaks with persistence available. Require finite predictions from every method on these dates. Report annual and pooled errors with equal weight per date. Positive MAE improvement means lower error than persistence. Compare each extended model to its own core version. Also report the earlier 2021–2022 complete-core subset separately for context. Annual refitting differs from the original single validation fit.
