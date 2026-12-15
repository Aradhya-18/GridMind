# Rajasthan electricity data audit

**Forecast target:** Rajasthan's daily peak power supplied, in MW, from the publisher's corrected peak-met table. The clean file covers **2013-01-01 through 2024-04-28**, with **3,893 available targets across 4,136 calendar days**. These dates come from the observations themselves. The accompanying weather history starts decades earlier.

## What is actually in the supplied file?

`data/raw/electricity/Rajasthan.csv` contains weather. Its MD5 fingerprint matches the Rajasthan weather member of [Hunt and Bloomfield's Zenodo v1.0 archive](https://zenodo.org/records/14983362). We acquired the five electricity tables from that same release as separate files and verified each download against the publisher's checksum. The cleaner reads the local electricity files and runs offline.

All six files consist entirely of ASCII bytes, use commas and have no byte-order mark. Strict ASCII and UTF-8 give identical text for these bytes, so the original writer's encoding setting cannot be distinguished. Dates are literal YYYY-MM-DD strings. They were parsed as calendar dates and quantities as 64-bit floating-point numbers. Empty numeric cells denote missing observations.

The supplied weather file has 16,554 chronological rows from 1979-01-01 through 2024-04-27, one per day, with zero missing dates, duplicate dates or duplicate rows. Its last row contains just a date. The last day with any weather measurement is 2024-04-26. The seven quantities each have minimum, mean and maximum columns. UTCI is the Universal Thermal Climate Index. The full schema and counts below apply to this file only.

| Column | Missing | Zero | Negative |
|---|---:|---:|---:|
| date | 0 | — | — |
| 10m_u_component_of_wind_min | 1 | 0 | 9771 |
| 10m_u_component_of_wind_mean | 1 | 0 | 6640 |
| 10m_u_component_of_wind_max | 1 | 0 | 2917 |
| 10m_v_component_of_wind_min | 1 | 0 | 10926 |
| 10m_v_component_of_wind_mean | 1 | 0 | 7284 |
| 10m_v_component_of_wind_max | 1 | 0 | 3196 |
| 2m_temperature_min | 1 | 0 | 0 |
| 2m_temperature_mean | 1 | 0 | 0 |
| 2m_temperature_max | 1 | 0 | 0 |
| 2m_dewpoint_temperature_min | 1 | 0 | 0 |
| 2m_dewpoint_temperature_mean | 1 | 0 | 0 |
| 2m_dewpoint_temperature_max | 1 | 0 | 0 |
| surface_solar_radiation_downwards_min | 2 | 9251 | 4381 |
| surface_solar_radiation_downwards_mean | 2 | 0 | 0 |
| surface_solar_radiation_downwards_max | 2 | 0 | 0 |
| total_cloud_cover_min | 1 | 2786 | 0 |
| total_cloud_cover_mean | 1 | 270 | 0 |
| total_cloud_cover_max | 1 | 270 | 0 |
| utci_min | 90 | 0 | 0 |
| utci_mean | 90 | 0 | 0 |
| utci_max | 90 | 0 | 0 |

The 291 missing numeric cells include all three UTCI fields from 2024-01-29 onward and all three solar fields on April 26–27. Negative wind components express direction. Zero cloud cover can describe a clear sky. The 4,381 rows with a negative minimum for downward solar radiation warrant review before weather analysis (lowest −1.75 in source units). This exact row set is selected by `surface_solar_radiation_downwards_min < 0`. No weather values enter the daily electricity table.

## What a repeated electricity date means

Each electricity CSV has a Date column followed by numeric columns for reporting areas and a Total. The state column is named Rajasthan in every file. The **filename** identifies the measure and unit. Full column names, in order:

```text
Date,Andaman and Nicobar Islands,Andhra Pradesh,Arunachal Pradesh,Assam,Bihar,Chandigarh,Chhattisgarh,Dadra and Nagar Haveli,Daman and Diu,Delhi,Goa,Gujarat,Haryana,Himachal Pradesh,Jammu and Kashmir,Jharkhand,Karnataka,Kerala,Lakshadweep,Madhya Pradesh,Maharashtra,Manipur,Meghalaya,Mizoram,Nagaland,Odisha,Puducherry,Punjab,Rajasthan,Sikkim,Tamil Nadu,Telangana,Tripura,Uttar Pradesh,Uttarakhand,West Bengal,AMNSIL,Damodar Valley Corporation,Total
```

Each table has 3,955 report rows on 3,900 distinct dates. Of these, 3,845 dates appear once and 55 appear twice. The authors' [parsing notebook](https://github.com/kieranmrhunt/india-renewable/blob/888794c99937af0b338ebb5021207c4e326257fd/notebooks/demand/parse-grid-india-files.ipynb) collects reports from two filename patterns and appends dated records. Thus several daily report entries can carry the same date. Some agree exactly and others conflict. The CSVs contain no revision time or other evidence establishing which conflicting report should win. Their rows represent daily reports, so summing two entries would double-count a day.

For each field independently, we keep a repeated reading once when both reports agree. When they disagree we retain the date and leave only the disputed field blank. On 2014-04-28, for example, the corrected peak reports say 7,492 and 7,729 MW. The ledger preserves both readings and line numbers. We inserted calendar rows for 236 absent dates, including an 82-day gap from 2013-01-08 through 2013-03-30. All missing targets stay blank. This keeps “tomorrow” exactly one calendar day away even across gaps.

| Rajasthan field | Exact duplicate rows across all columns (extra copies) | Conflicting dates | Clean missing | Clean zeros | Clean range |
|---|---:|---:|---:|---:|---:|
| Original peak met, MW | 45 | 7 | 243 | 0 | 4,671–17,949 |
| QC peak met, MW | 43 | 7 | 243 | 0 | 5,380–17,949 |
| Original peak unmet, MW | 47 | 2 | 238 | 3,433 | 0–3,008 |
| Original daily energy met, MU | 45 | 8 | 244 | 0 | 105.8–371.6 |
| QC daily energy met, MU | 43 | 8 | 244 | 0 | 105.8–371.6 |

Across the five Rajasthan input series there were no blank or negative readings on supplied rows. Only unmet load included zeros (3,477 report rows before reconciliation). The release supplies corrected peak-met and energy-met files. It supplies one original peak-unmet file.

## Which readings need review?

We compared each reading against its own year's distribution. The interquartile range (IQR) is the distance between the 25th and 75th percentiles, the boundaries of the middle half of the readings. A value more than 1.5 IQR beyond either boundary gets a review flag. For peak unmet we compare positive deficits with other positive deficits because zeros dominate the series. This descriptive rule uses the full year and must stay out of forecast inputs.

The screen flagged 9 original peaks, 8 QC peaks, 27 positive unmet peaks and 50 readings in each energy series. For example, the QC peak of 5,599 MW on 2020-03-27 was unusually low for 2020. An extreme reading can represent a genuine event, so the cleaner keeps it. A second check computes average MW as daily MU × 1,000 / 24. The average exceeded the reported peak on 9 dates using original values and 8 using QC values. For a consistent population and reporting day the peak should be at least the average. Reporting errors, differing coverage or timing need source investigation.

The [record log](electricity_record_log.csv) identifies every electricity gap, duplicate input, conflict, publisher change and review flag by date and field. The [summary](electricity_summary.csv) separates counts on input rows from counts on the clean calendar. Other reporting areas were excluded by column selection. GridMind did not estimate replacement measurements.

## Target and the forecast cutoff

Use `peak_met_qc_mw` for the day being predicted. It directly measures the released estimate of the largest power the grid supplied and retains the publisher's transcription checks. Total daily energy measures accumulation over time. Unconstrained demand can exceed supply. The timestamps of peak supply and peak shortfall are unknown, so their daily maxima cannot be added to recover peak demand. See the [data dictionary](../docs/data_dictionary.md) for the unit conversions and a worked example.

The authors' [quality-control notebook](https://github.com/kieranmrhunt/india-renewable/blob/888794c99937af0b338ebb5021207c4e326257fd/notebooks/demand/quality-control-raw-demand.ipynb) checks consecutive **rows**. It flags absolute changes greater than ten times the whole-series mean absolute change. It replaces interior flagged values using the surrounding unflagged rows, weighting each neighbor by distance in rows. Both the threshold and the right-hand neighbor can use future information. Gaps and duplicate dates mean row distance can differ from calendar distance.

Six Rajasthan peak readings and two energy readings differ between the original and QC fields. On 2020-03-06, the original peak is 8,918 MW. The released QC value, 11,424.5 MW, equals (12,307 + 10,542) / 2 using March 5 and **March 7**. A planner forecasting on March 5 could not have known the March 7 reading.

The QC target therefore describes a **retrospectively revised outcome**. Scoring against it answers how well predictions matched the released series. It cannot establish accuracy against an independently measured true peak on revised dates. Future backtests should use inputs available at the issue time, especially for lagged load and weather. Use archived as-reported values with verified release times where available, keep later corrections out of earlier training windows, and compare scores with revised dates excluded or with original labels. The CSVs lack publication timestamps. The daily weather observations also describe already-realized weather.

## Reproduce

From the project root run `.\.venv\Scripts\python scripts/01_clean_electricity.py`, then `.\.venv\Scripts\python -m pytest -q`. The script reads the five named files from `data/raw/electricity/`, writes the daily CSV, summary and record log, and prints the first ten rows. On a fresh checkout, obtain the CSVs from the linked Zenodo release because raw data is excluded from Git.
