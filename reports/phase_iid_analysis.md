# Phase II-D | How much history helps forecast Rajasthan’s peak load?

**Elastic Net trained on the most recent three years had the lowest pooled errors, 4.5293% MAPE and 498.30 MW MAE.** Persistence scored 4.6287% and 506.86 MW. The observed improvement was 0.0994 percentage points and 8.57 MW using unrounded scores. No configuration reached the pooled target below 4%.

## Training history by model

Each cell gives **MAPE / MAE in MW** on the same 1,749 measured days. MAE is the mean size of the daily miss. MAPE averages each absolute miss as a percentage of that day’s peak, so a given MW miss counts more on a low-load day. Lower is better for both.

| Residual model | Expanding | Rolling 3 years | Rolling 5 years | Recency weighted |
|---|---:|---:|---:|---:|
| CatBoost | 4.5639% / 502.50 | 4.6074% / 509.05 | 4.5483% / 500.56 | 4.5822% / 504.39 |
| Elastic Net | 4.5675% / 503.97 | 4.5293% / 498.30 | 4.5557% / 502.29 | 4.5427% / 500.42 |
| Ridge | 4.5891% / 507.07 | 4.5481% / 499.62 | 4.5481% / 500.66 | 4.5558% / 502.05 |
| XGBoost | 4.5854% / 504.40 | 4.6358% / 511.00 | 4.5751% / 503.86 | 4.6534% / 515.00 |
| Random Forest | 4.6296% / 511.20 | 4.6720% / 516.50 | 4.6466% / 513.75 | 4.7623% / 529.23 |
| LightGBM | 4.6340% / 511.78 | 4.6532% / 513.49 | 4.6781% / 517.09 | 4.7232% / 521.62 |
| GAM | 4.6817% / 517.74 | 4.8425% / 536.37 | 4.6780% / 516.62 | 4.7270% / 523.66 |
| HistGradientBoosting | 4.6342% / 511.75 | 4.6798% / 517.02 | 4.6500% / 512.68 | 4.7015% / 518.68 |

CatBoost was the prespecified focus because it led the previous comparison. Its five-year fit reduced MAE by 1.94 MW against expanding, but the three-year fit increased MAE by 6.56 MW. Weighting helped Elastic Net and Ridge on both metrics compared with expanding. It worsened both metrics for the other six models. This pattern gives little support to applying a single rule across all learners.

## Performance by forecast year

Each cell again gives MAPE / MAE in MW. The last row uses only 2021–2022 dates with complete core features. Those dates are already part of the annual results.

| Period | Days | Persistence | Elastic Net expanding | Elastic Net 3 years | CatBoost 5 years |
|---|---:|---:|---:|---:|---:|
| 2018 | 359 | 3.9494% / 390.44 | 3.9582% / 395.08 | 3.9738% / 396.97 | 3.9333% / 393.17 |
| 2019 | 361 | 4.4039% / 448.28 | 4.2328% / 432.14 | 4.1770% / 425.78 | 4.2610% / 433.80 |
| 2020 | 316 | 4.7497% / 501.58 | 4.7717% / 506.02 | 4.7741% / 503.16 | 4.7682% / 503.66 |
| 2021 | 352 | 5.1817% / 579.07 | 5.0143% / 565.88 | 4.9083% / 551.91 | 4.9332% / 553.68 |
| 2022 | 361 | 4.8837% / 615.45 | 4.8935% / 621.95 | 4.8504% / 615.05 | 4.8794% / 619.60 |
| 2021-22 complete | 628 | 4.8951% / 588.19 | 4.8361% / 587.43 | 4.7651% / 577.01 | 4.7817% / 578.80 |

Three-year Elastic Net beat persistence on both metrics in 2019, 2021 and 2022. The 2022 MAE advantage was just 0.40 MW. The largest reductions came in 2019 and 2021. Persistence was better in 2018 and 2020. This comparison cannot establish a change in the underlying electricity system or guarantee similar gains in future years. The best result was selected from 32 configurations on previously studied development data.

## Reproducible design

Follow the [prespecified protocol](../docs/phase_iid_protocol.md). Starting with the 2014 calendar, refit each January through December 30 of the prior year. At 6 PM IST on the previous day the latest original report assumed available is two days before the target. Receipt times were unavailable historically. Persistence copies the latest eligible original peak. The learners predict the change from that value and add it back. The 19 features update daily. Training labels use original reports. The released quality-controlled peaks enter scoring alone.

Expanding keeps all eligible labels. The rolling fits use the last three or five calendar years up to the same cutoff, with available history if shorter. The five-year and expanding fits had identical training rows for 2018 and 2019. Recency weighting keeps all expanding labels and halves influence for every 730 days of age. Weights average one and apply only to model fitting. Training-only median imputation, linear scaling and spline construction use the selected window. Scoring weights each measured day equally.

The script checked the expanding training dates and counts, persistence forecasts, outcome and feature availability against Phase II-B and II-C. It also reproduced the earlier extended forecasts within 0.00001 MW. All 1,826 calendar dates were retained and 77 missing outcomes excluded. No final or prospective data were used.

With Phase II-B and II-C outputs available, run `python scripts/14_phase_iid.py`. See [all metrics](phase_iid_results.csv) and [window boundaries and weights](phase_iid_folds.csv). Local daily output is `data/processed/phase_iid_predictions.csv`. Additional fields include root mean squared error (emphasizes large misses), bias (average forecast minus measurement) and MAE gain (persistence MAE minus model MAE).
