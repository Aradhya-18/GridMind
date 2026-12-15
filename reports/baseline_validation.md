# Next-day peak-load baselines

Daily walk-forward evaluation across 3,287 target dates in 2014–2022. 3,139 had a QC peak-load label. All three methods could be scored on 2,645 of these dates.

At 6 PM IST on D−1 each rule copies its named Set A value for D. The lag rules use the original reported peak on D−2 or D−7. The rolling rule averages seven consecutive daily peaks, D−8 through D−2 inclusive. These rules have no coefficients to fit. The issue date advances one day at a time and eligible history updates at each step. Availability of the D−2 report by issuance is assumed because publication timestamps are missing. Only history from 2014 onward is eligible. Missing inputs and targets stay blank. The 2023–2024 holdout is reserved.

MAE is the average size of a miss, ignoring its direction. RMSE squares each miss, averages the squares, then takes the square root. That gives larger misses more weight. Both are in MW and smaller is better. The pooled scores weight each common date equally. The available column also counts individual scorable days outside the common sample.

| Period | Rule | Available | Common scored | MAE (MW) | RMSE (MW) |
|---|---|---:|---:|---:|---:|
| 2014–2022 | Two-day lag | 3037 | 2645 | 444.90 | 633.05 |
| 2014–2022 | Seven-day lag | 3016 | 2645 | 744.71 | 1028.61 |
| 2014–2022 | Seven-day rolling mean | 2645 | 2645 | 552.99 | 776.84 |
| 2014 | Two-day lag | 349 | 330 | 372.39 | 509.23 |
| 2014 | Seven-day lag | 343 | 330 | 589.09 | 771.85 |
| 2014 | Seven-day rolling mean | 330 | 330 | 443.50 | 587.62 |
| 2015 | Two-day lag | 338 | 284 | 372.28 | 533.40 |
| 2015 | Seven-day lag | 337 | 284 | 639.71 | 880.07 |
| 2015 | Seven-day rolling mean | 284 | 284 | 481.26 | 671.60 |
| 2016 | Two-day lag | 335 | 260 | 300.77 | 413.49 |
| 2016 | Seven-day lag | 335 | 260 | 467.78 | 656.63 |
| 2016 | Seven-day rolling mean | 260 | 260 | 365.29 | 502.33 |
| 2017 | Two-day lag | 319 | 253 | 436.27 | 587.11 |
| 2017 | Seven-day lag | 311 | 253 | 666.99 | 820.85 |
| 2017 | Seven-day rolling mean | 253 | 253 | 501.74 | 643.30 |
| 2018 | Two-day lag | 356 | 344 | 393.22 | 524.63 |
| 2018 | Seven-day lag | 353 | 344 | 665.59 | 891.70 |
| 2018 | Seven-day rolling mean | 344 | 344 | 498.15 | 671.93 |
| 2019 | Two-day lag | 357 | 339 | 446.60 | 604.63 |
| 2019 | Seven-day lag | 357 | 339 | 719.36 | 949.02 |
| 2019 | Seven-day rolling mean | 339 | 339 | 539.05 | 726.93 |
| 2020 | Two-day lag | 284 | 207 | 500.18 | 748.52 |
| 2020 | Seven-day lag | 283 | 207 | 896.47 | 1256.05 |
| 2020 | Seven-day rolling mean | 207 | 207 | 634.71 | 920.27 |
| 2021 | Two-day lag | 341 | 289 | 572.42 | 813.05 |
| 2021 | Seven-day lag | 340 | 289 | 1030.29 | 1345.23 |
| 2021 | Seven-day rolling mean | 289 | 289 | 748.12 | 1008.91 |
| 2022 | Two-day lag | 358 | 339 | 601.63 | 834.93 |
| 2022 | Seven-day lag | 357 | 339 | 1024.07 | 1406.86 |
| 2022 | Seven-day rolling mean | 339 | 339 | 755.21 | 1058.61 |
