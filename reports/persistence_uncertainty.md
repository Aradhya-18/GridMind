# How uncertain is the next-day persistence forecast?

At 6 PM IST on D−1, persistence predicts the latest original peak available through D−2. For each past forecast, its absolute error is the distance in MW between that forecast and its original reported peak. On day D we use only errors for D−366 through D−2 (365 calendar days). This assumes D−2 reports have arrived by issuance. Historical publication times are unavailable.

Sort the available errors from smallest to largest. For nominal coverage p and n errors, take error number ceil((n+1) × p), counting from one. Add and subtract that error from the point forecast. This one-year window was fixed before scoring. It adapts as new errors arrive and requires at least 30 observations. Missing reports contribute no error. Only original reports calibrate intervals; revised QC peaks are used for scoring.

Coverage is the percentage of measured peaks between the two endpoints, including ties. Width is upper minus lower in MW. The reported width is averaged over the same scored days. The common-date subset allows comparison with the five-model baseline. Nominal levels are targets: dependence between days and changes in load can shift observed coverage.

| Sample | Period | Target | Covered / scored | Coverage | Mean width (MW) |
|---|---|---:|---:|---:|---:|
| all labelled days | 2021–2022 | 80% | 558/713 | 78.26% | 1,787.7 |
| all labelled days | 2021–2022 | 95% | 671/713 | 94.11% | 3,364.8 |
| all labelled days | 2021 | 80% | 273/352 | 77.56% | 1,638.7 |
| all labelled days | 2021 | 95% | 328/352 | 93.18% | 3,078.4 |
| all labelled days | 2022 | 80% | 285/361 | 78.95% | 1,932.9 |
| all labelled days | 2022 | 95% | 343/361 | 95.01% | 3,644.1 |
| common baseline dates | 2021–2022 | 80% | 497/628 | 79.14% | 1,799.9 |
| common baseline dates | 2021–2022 | 95% | 595/628 | 94.75% | 3,390.2 |
| common baseline dates | 2021 | 80% | 228/289 | 78.89% | 1,640.7 |
| common baseline dates | 2021 | 95% | 271/289 | 93.77% | 3,088.8 |
| common baseline dates | 2022 | 80% | 269/339 | 79.35% | 1,935.6 |
| common baseline dates | 2022 | 95% | 324/339 | 95.58% | 3,647.0 |
