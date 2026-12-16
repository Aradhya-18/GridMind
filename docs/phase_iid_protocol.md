# Phase II-D | Training history protocol

Recorded before scoring. Keep the [Phase II-A folds](phase_ii_protocol.md) and the [additional learner settings](phase_iic_protocol.md). Hold the 19 Extended features and all eight model configurations fixed. The primary comparison follows CatBoost, the prior pooled leader. Report every model and persistence. No tuning or selection of decay rates.

For each target year 2018 through 2022, train once through December 30 of the previous year. The cutoff for January 1 is 18:00 IST on December 31. Use only original reports dated at least two days before the target, assuming timely publication. Update history daily without refitting inside the fold. Fit on original peak minus persistence, then add the predicted change to persistence. Preserve calendar gaps. Use quality-controlled observations for scoring only.

- Expanding uses all eligible labels from January 2014.
- Rolling 3y and Rolling 5y include labels after the cutoff minus three or five calendar years, through the cutoff inclusive. Use available history when shorter. Prior observations can supply causal lags for the first training dates.
- Weighted uses the expanding labels. Give a label aged t calendar days at the training cutoff weight 2^(-t/730). A two-year half-life retains multiple seasonal cycles while reducing older influence. Divide by the mean weight so total weight equals the label count. Apply weights to the estimator only. Fit imputation, scaling and spline knots on the selected training rows without weighting.

Each measured day has equal evaluation weight. Require the same dates, persistence, outcomes, complete-core flags and annual expanding fold boundaries as Phase II-B/C. Report pooled MAPE and MAE, annual scores and the existing 2021–2022 complete-core subset. The objective is pooled MAPE below 4%. This reused development period cannot establish independent performance. No later calendar or trial data enter this comparison.
