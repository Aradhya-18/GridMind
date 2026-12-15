# Frozen final evaluation protocol

Recorded before accessing final scores. The 2021–2022 pooled validation MAE determines selection within each family. Persistence is the selected operational pipeline and reference for percentage improvement. The final test is a one-time assessment. Later model changes require an independent dataset.

## Clock, inputs and response

Evaluate consecutive local target dates from January 1, 2023 through the available end of April 2024. Issue at 18:00 Asia/Kolkata the previous day. Historical publication and revision timestamps are missing. Assume original reports through D−2 have arrived. Later test measurements can enter subsequent forecasts only under that rule. Score against the released QC peak load met in MW. Keep QC revisions out of predictors and fitting. This measures supplied peak power.

## Frozen candidates

- Persistence copies the most recent original peak dated D−2 or earlier. Seasonal naive copies D−7 exactly. Neither rule has learned parameters.
- Linear Regression uses ordinary least squares with intercept and training-only standardization. Its eight columns in baseline order are annual sine, annual cosine, trend in days, weekend, fixed national holiday, original D−2 load, original D−7 load and the strict D−8 through D−2 mean. Calendar definitions follow the feature dictionary.
- Operational Set A Random Forest uses the same columns, training-median preprocessing, 80 trees, depth 5, minimum leaf size 4 and seed 42. Clone the validated pipeline with all other parameters unchanged.
- Report the best Jaipur retrospective model separately. Clone the validated piecewise ordinary least-squares pipeline with the eight controls, realised Jaipur daily mean temperature and positive excess above 25 °C, with training medians. It answers how much same-day realised weather could help. 
- For the experimental operational Jaipur model retain the frozen ERA5-trained pipeline and its named-GFS, 24-hour and pre-cutoff receipt requirements. The archive inventory contains no qualifying Jaipur snapshots for the test dates. Report zero observations and undefined metrics for that model. Substitution of another weather product would change the experiment.

## Refit and scoring

Fit the statistical, forest and retrospective configurations once on January 9, 2014 through December 30, 2022, using rows with all eight controls and an original target. December 30 is the newest eligible label at the first issuance. Freeze all coefficients, trees and transforms throughout the test. Use complete daily calendars for lags.

Keep one prediction row per calendar day. Score the operational models on identical dates with all four predictions and a positive measured QC target. Compare the retrospective model with persistence on the same eligible dates. Each day has equal weight. For error = prediction minus actual, report mean absolute error (MAE), square root of mean squared error (RMSE), mean signed error (bias), all in MW, and mean absolute percentage error (100 × mean absolute error divided by actual, computed day by day). Improvement is 100 × (reference MAE − model MAE) / reference MAE on the same subset.

Use the existing winter (Dec–Feb), pre-monsoon (Mar–May), monsoon (Jun–Sep) and post-monsoon (Oct–Nov) groups. Unusually high load means a QC outcome at or above the 90th percentile of eligible original refit labels. Extreme heat means equal-city realised mean temperature at or above the 95th percentile of all 2014–2022 daily six-city means, used only for grouping. Rank the selected operational pipeline's ten largest absolute misses on common dates, breaking ties by earlier date. Plot held-out operational MAE and the selected model's monthly signed errors. Never adjust the protocol based on final results.
