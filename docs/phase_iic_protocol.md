# Phase II-C | Additional residual models

These settings were chosen before running Phase II-C. Apply the [Phase II-A protocol](phase_ii_protocol.md) unchanged to both Core and Extended features. Forecast 2018–2022 in five expanding annual folds from 2014. Use the same original training labels, D−2 cutoff, fold-specific median imputation, persistence reference, scoring dates and quality-controlled evaluation targets. No random split, early stopping, validation-based model tuning or feature selection. Leave later dates and all trial records out.

All three tree methods use squared-error training, 80 boosting rounds, learning rate 0.06 and seed 42. CatBoost uses depth 4 with time order retained. LightGBM uses at most 15 leaves and depth 4. HistGradientBoosting uses at most 15 leaves and depth 4. LightGBM and HistGradientBoosting require at least 20 training examples per leaf. Use CPU execution.

The Gaussian generalized additive model (GAM) predicts the signed change in MW as an intercept plus a sum of separate feature effects. Use a cubic B-spline basis with five uniformly spaced knots over each training range and constant extrapolation. Use linear terms for weekend, holiday and report age. Fit all coefficients together with a ridge penalty of 1. No interactions or extra scaling. All knots and coefficients are fitted within each training fold.

Rank pooled MAPE across equally weighted scored days and report MAE in MW alongside it. Show yearly results and the earlier complete-core 2021–2022 subset. Compare with persistence and the prior extended Elastic Net on identical dates. Earlier development outcomes were already inspected, so the comparison remains exploratory.
