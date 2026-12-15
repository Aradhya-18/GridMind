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

Intervals use the existing 365-calendar-day window ending at D−2 and the original 80% and 95% order-statistic rule. Include absolute errors of prior issued persistence forecasts whose first verified outcomes have arrived. At least 30 usable errors are required. At launch there were none. Report interval availability separately from coverage.

At closeout, count issued and missed calendar days, baseline-only days, paired dates and missing outcomes. Compare MAE, RMSE, MAPE and signed bias on paired dates. Report hot-day results when verified realised temperatures exist, plus interval coverage, average width and misses above and below the bounds.
