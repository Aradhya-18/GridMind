# Rajasthan 90-day prospective trial

Target dates run from December 14, 2026 through March 13, 2027 inclusive. A daily Codex task is scheduled at 17:30 IST, with a final outcome collection on March 14. The first issue took place earlier on December 13 when both inputs were available. The deadline for each target is 18:00 IST on the preceding day.

## Daily collection and issuance

From the project root, run the commands below with the relevant ISO dates. LOAD_DAY is yesterday in IST and TARGET is tomorrow. In the morning after a target day the same collection command can record its outcome. A scheduler delay past the deadline counts as a missed issue.

```powershell
.\.venv\Scripts\python scripts/11_prospective_trial.py collect LOAD_DAY
.\.venv\Scripts\python scripts/07_download_archived_forecasts.py --capture TARGET
.\.venv\Scripts\python scripts/11_prospective_trial.py issue TARGET
```

Grid-India’s NLDC workbook identifies its reporting date and says it covers the previous day. The collector checks both pieces of information, then reads the Rajasthan row in section C under “Max. Demand Met during the day (MW)”. This is the state’s highest supplied power that day. The official catalogue is queried by financial year and month. [Grid-India daily PSP reports](https://grid-india.in/en/reports/daily-psp-report)

The raw workbooks and receipt sidecars are in `data/raw/electricity/prospective/`. A receipt records the first time GridMind finished downloading those exact bytes. The publisher may have posted the report earlier. A different file hash creates a new revision. The parsed receipt ledger lives in `data/processed/shadow_trial/receipts/`. Retry missing days and keep their actual receipt times. Use the first verified report as the primary outcome and flag subsequent revisions separately.

Each issued forecast has its own dated JSON file in `data/processed/shadow_trial/`. Persistence copies the newest verified peak through D−2 and records its age. The weather challenger requires D−2 exactly plus a valid named Jaipur GFS forecast received by cutoff. The trial checks the frozen weather model fingerprint before prediction. Retain missing weather predictions as gaps. If collection fails, try issuing with previously received inputs and record the failed attempt with its UTC time and reason in the research log. If the deadline passes without issuance, record the missed target there.

Intervals use the existing 365-calendar-day window ending at D−2 and the frozen 80% and 90% order-statistic rule, retaining the original 95% series for continuity. Include absolute errors of prior issued persistence forecasts whose first verified outcomes have arrived. At least 30 usable errors are required. At launch there were none. Report interval availability separately from coverage.

At closeout, count issued and missed calendar days, baseline-only days, paired dates and missing outcomes. Compare MAE, RMSE, MAPE and signed bias on paired dates. Report hot-day results when verified realised temperatures exist, plus interval coverage, average width and misses above and below the bounds.

## Prospective uncertainty tracking from December 15, 2026

Only new persistence issues can include the extension. Preserve the two existing issue files and the missed December 15 issue. The trial has its own error history. Never fill the gap since April 2024 with old validation or test errors.

A signed error here is the first reported peak minus the issued persistence forecast. A positive value means the forecast was too low. For target D, use errors dated D−366 through D−2 whose reports arrived by the input snapshot. Once at least 30 errors are available, sort their absolute sizes. For n errors and coverage fraction p, round (n + 1) × p up to a one-based position. Add and subtract that error size from persistence. Save the bounds, dated signed errors, thresholds and shares in the original issue JSON before the deadline.

Add each signed error to persistence and count the fraction strictly above each line. The final protocol line is 13,784 MW, the earlier validation line is 11,840.5 MW and the illustrative capacity is 15,000 MW. The seasonal line uses the trailing three-year same-season 90th percentile through D−2. Require verified receipts for the entire relevant seasonal history to avoid using a partial reference. The current receipt ledger cannot support that line during this trial without historical reports. Missing scenarios remain blank. These shares describe supplied peak scenarios. Estimating shortage probabilities would require verified supply and unconstrained demand.

Successful collect and issue commands refresh the outputs below in `data/processed/shadow_trial/`. To rebuild from saved receipts alone run

```powershell
.\.venv\Scripts\python scripts/11_prospective_trial.py score
```

- `uncertainty_daily.csv` links each issued forecast to the first received outcome and counts later revisions. Missing reports stay pending. Repeated runs score each target once.
- `uncertainty_summary.txt` counts missed issues and separates issued from scored intervals. Coverage is the fraction of scored peaks between inclusive endpoints. Mean width averages upper minus lower in MW on those same dates. Below and above count misses on either side.
- `risk_calibration.csv` compares mean scenario share with the fraction of measured peaks exceeding each line, overall and in five bands. Bands include the lower limit and only the last includes 100%. Gap in percentage points equals 100 times mean share minus 100 times observed frequency. Positive gaps indicate overestimation. Empty groups have undefined rates. Small groups and changing conditions limit conclusions.
