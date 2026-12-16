# Phase II-F | Does temperature explain the ensemble’s remaining errors?

**Archived GFS temperatures improved the historical comparison by 0.4980 percentage points of MAPE and 56.93 MW of MAE.** None of the cached fixed-offset dates has verified run availability at the 6 PM deadline. Operational performance remains unknown.

## Paired comparison

The reference is the [equal-weight Phase II-E ensemble](phase_iie_analysis.md). Each row uses the same 629 measured dates from March 28, 2021 through December 31, 2022. MAE averages the size of a miss in MW. MAPE averages those misses as percentages of the measured daily peak. Lower is better.

| Inputs | MAPE | MAE (MW) | Interpretation |
|---|---:|---:|---|
| Equal ensemble | 5.0722% | 604.28 | Load and calendar reference |
| Add average past error | 5.0362% | 597.83 | Control for a systematic offset |
| Add temperature correction using archived GFS | 4.5742% | 547.35 | Forecast inputs, cutoff unverified |
| Same correction using ERA5 | 4.3297% | 517.66 | Retrospective only |

The archive correction also improved on the average-error control by 50.48 MW. Its error was 29.69 MW higher than the retrospective version. The gap can reflect differences in forecast quality, model grids and aggregation. This comparison cannot isolate a single cause.

| Archive period | Dates | Equal MAPE / MAE (MW) | GFS MAPE / MAE (MW) |
|---|---:|---:|---:|
| Partial 2021 | 268 | 5.4211% / 596.88 | 4.9891% / 555.24 |
| 2022 | 361 | 4.8132% / 609.77 | 4.2662% / 541.49 |

Of 730 days in the 2021–2022 cache period, 646 had all six cities and 24 hourly temperatures per city. Requiring weather two calendar days earlier left 644 dates. Fifteen lacked measured load, leaving 629. Phase II-E’s 4.4855% was calculated on 1,749 days with a different mix of seasons and years. Use the 5.0722% matched baseline to assess the weather change.

## Longer retrospective study

Across 1,390 measured days in 2019–2022, the ensemble scored 4.6373% / 519.71 MW and the ERA5 correction scored 4.0105% / 451.74 MW. The 1,461-day calendar had 71 missing outcomes. This uses weather reconstructed after the event. Neither pooled study reached 4% and neither establishes verified day-ahead weather accuracy.

## Method and limits

The [protocol](../docs/phase_iif_protocol.md) fixes one correction model before scoring. The 2018 out-of-sample forecasts supply the initial errors. Each January, use prior original peak minus ensemble prediction through December 30. Positive values mean the ensemble predicted too little. The control adds the average error. Ridge regression learns a correction from standardized temperature features and penalizes large coefficients. Add the predicted correction in MW to the ensemble. Fit once a year on past ERA5 inputs and apply the same coefficients to each weather source. Quality-controlled peaks enter scoring alone.

For each local day take the simple average of six city means in degrees Celsius. Use this mean, its positive excess over 25 °C, and changes in both quantities since two days earlier. This lets the temperature response change slope above 25 °C. A missing city or required date leaves the weather prediction blank. The archived branch uses GFS for both days. Retrospective ERA5 is a training proxy and has its own publication delays.

The [archive audit](operational_forecast_analysis.md) describes the cached Open-Meteo NOAA GFS previous-day-two series. Its hourly values can come from different runs. The nominal 48-hour offset cannot establish actual publication by 18:00 IST the preceding day. The named-run feature function checks each day's six city receipts against its own deadline and requires a common run within each day. It never substitutes fixed-offset or realised values. A separate future evaluation would need timestamped load and weather inputs, a frozen model and forecasts saved before the deadline. The existing trial was left unchanged.

Run `python scripts/16_phase_iif.py` with the Phase II-E daily predictions, electricity and weather calendars, and cached development forecasts. See [all results](phase_iif_results.csv), [annual training cutoffs](phase_iif_folds.csv) and local daily file `data/processed/phase_iif_predictions.csv`. Weather data via [Open-Meteo](https://open-meteo.com/en/licence), NOAA GFS and ECMWF ERA5.
