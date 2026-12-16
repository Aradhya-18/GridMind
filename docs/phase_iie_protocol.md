# Phase II-E | Ensemble protocol

Recorded before ensemble scoring. Use the five previously proposed [Phase II-D](phase_iid_protocol.md) forecasts on the existing 2018–2022 walk-forward dates. Keep the three-year Elastic Net and Ridge, five-year CatBoost and XGBoost, and persistence. Previous development scores influenced this shortlist. All results are exploratory.

1. Inspect Pearson correlations between signed forecast errors on shared measured days. Use this as a diagnostic only. Do not change candidates or fit weights from this table.
2. Give each forecast 20% for the equal ensemble. For the learned ensemble require nonnegative weights summing to one and minimize mean absolute percentage error using linear programming. Do not round weights before forecasting.
3. Freeze weights annually. Use only earlier walk-forward predictions with positive original reports through December 30 of the preceding year. This assumes reports through D−2 were available at 18:00 IST on D−1. No earlier out-of-sample predictions exist for 2018, so use equal weights then. No corrected observations in training.
4. Score all seven forecasts on the same positive quality-controlled peaks. Report annual and pooled MAPE and MAE, the 2019–2022 period with learned weights, and the Phase II complete-core subset. Compare with the prior three-year Elastic Net leader and persistence. Give each day equal weight. No tuning, final data or trial records.
