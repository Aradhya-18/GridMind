# Can GridMind reproduce a 6 PM day-ahead forecast?

**Decision: keep persistence as the operational baseline.** All six cities have genuine fixed-lead temperature data in part of development. Zero development dates passed our run-publication evidence requirement. The Jaipur weather challenger is fitted for a prospective shadow trial. Its day-ahead MAE, RMSE, MAPE and bias are unknown.

## Which archive answers which question?

| Product | What the publisher offers | Consequence for GridMind |
|---|---|---|
| [Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api) | A continuous series assembled from early forecast hours of successive runs. Start varies by model. | A late forecast for tomorrow evening can enter the series after tonight’s issue time. Reading a whole target day from this endpoint would leak information. |
| [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api) | Values aligned by lead relative to each valid hour. Most archives begin in 2024, with longer histories for GFS temperature and JMA. | Useful for coverage and forecast-skill research. The sampled hourly responses lack per-hour initialization and publication timestamps. A local daily mean can combine runs. |
| [Single Runs API](https://open-meteo.com/en/docs/single-runs-api) | Explicit UTC initialization and a forecast horizon from one run. Open-Meteo documents ECMWF HRES from March 14, 2024 (including hindcasts), and most other models from April 2, 2026. | No documented individual-run series covers our 2014–2022 development period. An hourly Jaipur GFS request for 2022-06-01 00 UTC returned “requested model run is not available.” The early ECMWF overlap falls inside the reserved period, and hindcasts can be produced after the event. |

For D, the issue cutoff is 12:30 UTC (18:00 IST) on D−1. Consider the last hourly temperature sample of D, 23:30 IST. A forecast with nominal 24-hour lead corresponds to 23:30 on D−1, **5½ hours after issuance**. A 48-hour offset moves the nominal time safely earlier, but a nominal lead alone does not prove that the relevant run was published by the deadline.

**Latency check.** On December 12, 2026 the [GFS metadata feed](https://api.open-meteo.com/data/ncep_gfs013/static/meta.json) reported 06:00 UTC initialization and 11:28:41 UTC availability, a delay of 5 h 28 min 41 s. That particular update preceded the cutoff. It supplies no day-specific evidence for 2021 or 2022. The publisher distinguishes model initialization, conversion and API availability and advises allowing ten additional minutes across replicas. In the trial, successful receipt of the named forecast before cutoff proves availability at least by receipt. The receipt time is an upper bound on first availability. [Model update documentation](https://open-meteo.com/en/docs/model-updates)

## What the downloads actually contained

The audit requested 48-hour-offset GFS temperature for the full 2021–2022 validation calendar plus the preceding UTC buffer. A complete local day requires 24 finite hourly values; incomplete days are excluded. There were **646 complete days out of 730 in each of Jaipur, Jodhpur, Kota, Bikaner, Udaipur and Ajmer**, first on 2021-03-26 and last on 2022-12-31. The 646 days are coverage evidence, not scored load forecasts. Publication could not be dated for any of them using the downloaded responses.

Separate Jaipur probes counted populated hours out of 24 on a UTC sample day:

| Model and sample date | Temperature | Relative humidity | Precipitation | Shortwave radiation |
|---|---:|---:|---:|---:|
| GFS, 2018-06-01 | 0 | 0 | 0 | 0 |
| JMA GSM, 2018-06-01 | 24 | 24 | 24 | 0 |
| GFS, 2022-06-01 | 24 | 0 | 0 | 0 |
| JMA GSM, 2022-06-01 | 24 | 24 | 24 | 0 |

These are sample-day results for those configurations. The earlier JMA coverage still has the fixed-lead provenance limitation. The collector preserves query parameters, URL, returned data and UTC receipt in `data/raw/forecasts/`. Reanalysis input lives separately under `data/raw/weather/`. Weather attribution: Open-Meteo, NOAA GFS, JMA and ECMWF ERA5, via the [Open-Meteo licence](https://open-meteo.com/en/licence).

## Three distinct experiments

1. **Existing operational benchmark.** The no-weather persistence rule achieved 588.19 MW MAE on the original 628 shared validation dates. Its D−2 load availability was assumed because historical publication times are missing.
2. **Earlier retrospective benchmark.** The previous Jaipur piecewise model used realized temperature, producing 594.00 MW MAE and 764.11 MW RMSE on those dates. It had a different set of controls from this trial challenger. Those numbers measure a retrospective experiment.
3. **Experimental transfer from realized weather to future forecast inputs.** We fit a simple regression using original reported peak labels, D−2 original peak and Jaipur ERA5 temperature on 2,337 complete training days, 2014-01-10 through 2020-12-30. The one preselected temperature bend is 25 °C. Forecast errors in the temperature input could reduce load accuracy. No model choice used reserved load outcomes.

Training and inference use the same feature builder. Take the 24 UTC hourly temperatures that fall within a Jaipur calendar day (00:30 through 23:30 IST), compute their arithmetic mean T, and use three columns: D−2 peak in MW, T in °C, and max(T−25, 0) in °C. A missing hour invalidates the mean. With the other predictors fixed, the training slope was −32.43 MW/°C below 25 °C and +34.15 MW/°C above it. These are fitted associations. Forecast and reanalysis grid resolution and bias can differ.

## Prospective trial

For the December 14 target, the preferred GFS run initialized at 00:00 UTC on December 13 was also captured at all six sites. Jaipur's receipt was at 13:32:42 IST on December 13, more than four hours before issuance. The mean forecast temperature was 16.86 °C. The last of the six receipts was at 13:32:47 IST. Replaying the download from cache reproduced the same six values and receipt times. The trial still needs a timestamped December 12 Rajasthan peak-load report to issue a paired MW prediction.

The first six-city weather capture succeeded for **2026-12-14**. It used a single GFS global run initialized **2026-12-12 00:00 UTC**. Jaipur's complete forecast was received at **15:27:59 UTC on December 12**, before the **12:30 UTC December 13** cutoff. Its target-day mean was **16.98 °C**. This early capture demonstrates the older-run fallback. No contemporary timestamped Rajasthan load report was supplied, so no live MW prediction or error was recorded.

Freeze the fitted `models/experimental_jaipur_temperature.joblib` for a 90-calendar-day shadow trial. On D−1, collect at 17:30 IST. Prefer the D−1 00 UTC GFS run, with D−2 00 UTC as fallback when the preferred run is unavailable. Preserve late, missing or incomplete attempts as missed issues in the trial log. Issue once before 18:00 using a dated D−2 load report actually available at issue time. For dates lacking valid weather, use the established no-weather baseline if an eligible load report exists. Record its age if an older load is used. With neither input available, record a missed forecast. The trial is designed for manual or separately scheduled operation.

From GridMind in PowerShell:

```powershell
.\.venv\Scripts\python scripts/07_download_archived_forecasts.py
.\.venv\Scripts\python scripts/08_train_operational_model.py
.\.venv\Scripts\python scripts/07_download_archived_forecasts.py --capture YYYY-MM-DD
.\.venv\Scripts\python scripts/08_train_operational_model.py --issue YYYY-MM-DD --snapshot data/raw/forecasts/trial_YYYY-MM-DD_jaipur_RUNDATE.json --load-csv PATH_TO_LOAD_LEDGER.csv
```

Replace the placeholders with the target date, actual named-run date and a real source ledger containing `date,peak_met_raw_mw,available_at_utc`. Timestamps must include an offset. Train once before the trial. The issue command writes a new per-day file in `data/processed/shadow_trial/` with the frozen prediction, persistence comparator, source times and model fingerprint. It refuses to issue after the deadline or overwrite a forecast. Keep later outcomes in a separate ledger with receipt/revision timestamps. At day 90, report missed issues, coverage, paired MAE, RMSE, MAPE, bias and errors on hot days. Report baseline-only fallback coverage separately. Use these results before considering promotion.
