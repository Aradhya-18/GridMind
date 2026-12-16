# Research log

## 2026-12-12 — Project initialisation

The planning audit found an empty project inside an enclosing user-profile Git repository. The implementation audit briefly listed `data/afsdg`. It disappeared before metadata inspection, and the following scan found only the directories `data/` and `data/raw/`. Setup preserved existing paths.

The toolchain audit identified Python 3.11.11 (Astral), Python 3.14.6 (launcher default), base Python 3.11 pip 24.3.1, uv 0.11.24 and Git 2.54.0.windows.1. We selected 3.11.11 for this project's scientific Python environment.

### Setup commands

Executed from GridMind. Installer temporary files were directed to a project-local ignored directory.

```powershell
py -V:Astral/CPython3.11.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip --disable-pip-version-check install --no-cache-dir --upgrade pip
.\.venv\Scripts\python.exe -m pip --disable-pip-version-check install --no-cache-dir pandas numpy scikit-learn scipy matplotlib requests holidays joblib xgboost pytest streamlit
git init -b main .
```

### Repository and data audit

`git rev-parse --show-toplevel` resolved to GridMind. `git status --short --branch --untracked-files=all` reported `No commits yet on main` and listed the scaffold, including the directory markers.

`git check-ignore -v` matched all ten sample paths covering the virtual environment, credentials, the three raw directories, processed data, models and generated reports. These checks use path names without creating sample data.

A raw electricity file appeared during installation at `data/raw/electricity/Rajasthan.csv`. Its size was 3,729,205 bytes and its SHA-256 checksum was `179c04fc5bdce1d37fae0fe6fac66a2d1437b4a701450a08f8b0c98d5cda17a3`. A separate ignore check matched this actual file. Only filesystem metadata and its checksum were inspected.

### Verification

All Python commands below used `.venv\Scripts\python.exe`. The virtual environment's pip upgrade finished at 26.3.1.

| Command or check | Observed result |
| --- | --- |
| `python -m pip freeze` | Recorded 52 exact package pins in [requirements.txt](../requirements.txt). |
| `python scripts/check_environment.py` | Python 3.11.11, all 11 required directories present, local GridMind package and all 11 libraries imported successfully. |
| `python -m pip check` | No broken requirements found. |
| `python -m pytest -q` | 3 passed in 14.47 seconds. |
| Final filesystem and Git checks | The raw CSV checksum matched the earlier reading. Model, processed-data, forecast and report folders contained only their markers. Project branch was `main` with zero commits. |

Imported versions were pandas 3.1.2, NumPy 2.4.6, scikit-learn 1.9.1, SciPy 1.17.1, Matplotlib 3.11.2, Requests 2.34.2, holidays 0.110, joblib 1.6.0, XGBoost 3.2.0, pytest 9.2.0 and Streamlit 1.68.0. Initialisation ended after verification.

## 2026-12-12 — Electricity audit and daily cleaning

The supplied Rajasthan file matched the weather member of Zenodo release 14983362. Five checksum-verified companion electricity CSVs supplied the state's measurements. The supplied file's SHA-256 matched the initialisation checksum before and after the audit. See the [electricity audit](../reports/electricity_data_audit.md) for provenance, gap handling, conflicting reports and evidence of future observations in publisher QC.

Executed `scripts/01_clean_electricity.py` with the project interpreter. The result contained 4,136 calendar days with 3,893 available corrected peak-met targets and 243 blanks. The project test suite returned **10 passed in 14.72 seconds**. This stage ended at daily data preparation.

## 2026-12-12 — Historical weather collection

Read the project rules and electricity audit. Verified six daily variables in the official Open-Meteo documentation and a Jaipur CSV response. Selected ERA5 for a consistent reanalysis source across the electricity calendar. Ran `scripts/02_download_weather.py` for the six requested coordinates in Asia/Kolkata. The saved result spans 2013-01-01 through 2024-04-28, with 4,136 dates, 36 weather fields and zero missing cells. All six original API CSVs passed validation and were reused on the second run. The full suite reported **18 passed in 10.28 seconds**. See the [weather audit](../reports/weather_data_audit.md) for coverage, units, source URLs and the forecast-time limitation.

## 2026-12-12 — Calendar-aligned feature dataset

Ran `scripts/03_build_dataset.py` with the project interpreter. The output retained 4,136 days and 3,893 available peak-met labels. Of these, 2,326 had complete calendar and eligible load-history predictors. The 25 retrospective weather features had zero missing cells. For a 6 PM IST issue on the preceding day, load windows end two calendar days before the target and use original reported peaks. Publication delay is assumed. All 23 project tests passed in 9.56 seconds. The [feature dictionary](feature_dictionary.md) records the feature definitions and [feature summary](../reports/feature_summary.md) records coverage.

## 2026-12-12 — Development-only exploratory analysis

Executed `scripts/04_explore_data.py` using 2014–2022 only. Of 3,287 calendar dates, 3,139 had observed labels and 3,037 qualified for the matched temperature comparisons. After adjustment, the fitted slope above 25 °C was +144 MW/°C. Both EDA-specific tests passed in 2.60 seconds. The [report](../reports/exploratory_analysis.md) contains the descriptive results, two figures, scope limits and three hypotheses for development-period testing.

## Development-only baseline forecasts

Ran `scripts/05_baseline_forecasts.py` and the two baseline tests (both passed). On 2,645 shared walk-forward dates in 2014–2022 the two-day lag achieved MAE 444.90 MW and RMSE 633.05 MW, the lowest of the three rules. The [validation report](../reports/baseline_validation.md) records coverage, issue-time assumptions and yearly scores. No holdout dates were evaluated.

## Five-model baseline selection

Ran `scripts/05_train_baselines.py`. The regressions used 2,016 eligible original-label training days in 2014–2020. The validation comparison used fixed fitted coefficients and daily advancing origins in 2021–2022, with 289 common scored dates in 2021 and 339 in 2022. Persistence had the lowest pooled MAE (588.19 MW), while Linear Regression had the lowest pooled RMSE (797.84 MW). The five focused baseline tests passed. The reserved test remained locked. See the [five-model analysis](../reports/baseline_analysis.md).

## Traditional machine learning comparison

Ran `scripts/06_train_ml.py` on the same 2,016 training and 628 validation dates. Ten fitted pipelines used three expanding calendar folds. Persistence retained the lowest validation MAE (588.19 MW). The best operational tree was Random Forest (899.09 MW MAE). The retrospective Jaipur temperature regression had 594.00 MW MAE and 764.11 MW RMSE. The run took 43.9 seconds through artifact verification and CSV export. All 33 project tests passed in 17.22 seconds. See the [ML analysis](../reports/ml_analysis.md) for group metrics, assumptions and importance. Final-test performance was not evaluated.

## 2026-12-12 — Forecast availability and prospective weather trial

Ran the archive audit, the six-city capture for 2026-12-14 and the experimental training script. Each city had 646 complete fixed-lead GFS temperature days in 2021–2022. Historical publication by cutoff could not be verified for these rows. Captured one named GFS run at all six locations ahead of the future target's cutoff. Fitted the Jaipur proxy-weather challenger on 2,337 days. No contemporaneous load ledger was available for issuance. Retained persistence. All 37 tests passed in 15.15 seconds. The [operational analysis](../reports/operational_forecast_analysis.md) documents the measured coverage, publication evidence and shadow-trial protocol.

## Persistence prediction intervals

Ran the daily uncertainty backtest with a fixed 365-day error window ending at D−2. Across 713 measured validation peaks the 80% interval covered 558 days (78.26%, mean width 1,787.7 MW) and the 95% interval covered 671 (94.11%, mean width 3,364.8 MW). Seven interval and baseline tests passed. The [interval report](../reports/persistence_uncertainty.md) also gives yearly and common-date results. Evaluation ended in December 2022.

## 2026-12-13 — Operational weather verification

Re-ran the six-city archive audit and the Jaipur training script. They reproduced 646 complete validation temperature days per city and 2,337 proxy-weather training days. Captured and replayed the preferred December 13 GFS run for the December 14 target before cutoff. The collector now tries the older run after a network outage or temporary server failure. The full suite passed all 40 tests in 27.25 seconds, including a simulated outage with a cached older run. A timestamped December 12 load report is still needed to issue a live load forecast. No reserved load outcomes were evaluated.

## Frozen final evaluation

Recorded the evaluation protocol before scoring. Ran scripts/09_evaluate_models.py with 2,644 eligible refit days through December 30, 2022. Of 484 reserved calendar dates, 476 qualified for the common comparison. Linear Regression reduced MAE by 2.23% relative to persistence. Random Forest increased it by 22.78%. Only three matched dates met the extreme-heat definition. The operational Jaipur weather pipeline had zero eligible archived forecasts. Saved the validation-selected persistence rule and its metadata. All 41 tests passed in 22.75 seconds. The final sample is now spent for model selection.

## Final persistence prediction intervals

Ran scripts/10_evaluate_persistence_intervals.py using the frozen 365-day window ending at D−2. On the 476 matched final dates, 80% coverage was 388/476 (81.51%) with mean full width 2,132.3 MW. The 95% range covered 448/476 (94.12%) with width 3,931.5 MW. On 306 high-load dates (QC peak at least 13,784 MW) coverage was 87.91% and 97.39%, with widths of 2,142.8 MW and 3,953.1 MW. All reconstructed point forecasts matched the final prediction file. The interval and persistence checks passed (3 tests). The [results](../reports/final_persistence_interval_results.csv) also cover all 483 measured dates.

## 2026-12-13 — Prospective trial opened

Grid-India’s official state-level daily PSP workbook for December 12 supplied a Rajasthan maximum demand met of 18,567 MW. First local receipt was at 14:06:31 IST. The collector independently retrieved identical bytes. At 14:07:52 IST we issued the December 14 persistence forecast of 18,567 MW and Jaipur challenger forecast of 17,864.0 MW using the named GFS run received at 13:32:42 IST. Zero prior verified trial errors were available to form intervals. A daily 17:30 IST task was created for the 90 target dates and outcome closeout. The [trial guide](prospective_trial.md) identifies the source, receipt ledger, issue commands and fallback rules. All 43 tests passed in 14.74 seconds.

The December 13 daily check triggered at 22:59:21 IST (17:29:21 UTC), after its scheduled 17:30 IST check. The December 14 forecast had already been issued at 14:07:52 IST and was preserved. Recollection confirmed the same December 12 workbook hash and 18,567 MW value. No trial target day had finished at this check.

## 2026-12-14 — First prospective trial outcome

Rajasthan’s measured daily peak load met was **17,832 MW**. The [Grid-India NLDC workbook](https://webcdn.grid-india.in/files/grdw/2026/12/14.12.26_NLDC_PSP_496.xls) is dated December 15 and covers the previous day. Section C of MOP_E identifies Rajasthan in B24 and its maximum demand met during the day in C24. GridMind first received the workbook on December 15, 2026 at 13:43:57.925830 IST (08:13:57.925830 UTC). This timestamp records download completion. The exact publication time is unknown. Verified SHA-256 was `a560d8fc2f926dd204fde2e2d49ae441227fb8f832eb01b6aace7b1c19a6353f`.

| Frozen forecast | Forecast (MW) | Signed error (MW) | Absolute error (MW) |
|---|---:|---:|---:|
| Persistence | 18,567.00 | +735.00 | 735.00 |
| Jaipur weather challenger | 17,864.00 | +32.00 | 32.00 |

Signed error equals forecast minus measured peak. Both models predicted too high. Absolute error measures the size of the miss. Calculations used the full precision of the [frozen forecasts](../data/processed/shadow_trial/2026-12-14.json) before rounding. The Jaipur forecast was closer on this first day.

## 2026-12-15 — Trial issue check

At 13:46:33 IST (08:16:33 UTC) on December 15, the trial ledger had no forecast for December 15. The deadline was December 14 at 18:00 IST (12:30 UTC). Count this as a missed issue for both models. The cause is unknown. No forecast was reconstructed.

The daily task triggered early at 13:45:11 IST. The December 14 load workbook matched the earlier receipt. All six cities returned the December 15 00 UTC GFS run. Jaipur’s mean for December 16 was 16.90 °C, received at 13:45:40 IST. With both inputs ready, the [December 16 forecasts](../data/processed/shadow_trial/2026-12-16.json) were frozen at 13:46:22 IST (08:16:22 UTC), ahead of the planned 17:30 check. Persistence predicted 17,832 MW and the Jaipur challenger predicted 17,191.05 MW. Only one of the 30 required past errors was available for intervals.

## Development-only persistence investigation

Ran scripts/05_analyze_persistence.py on 2014–2022. The reconstruction matched the original five-model results and all 730 validation eligibility flags. The 628 comparison dates excluded 17 missing outcomes and 85 additional dates with incomplete load history. Persistence led Linear Regression by 8.23 MW MAE, with the ranking reversed on large-change days. Grid-India catalogue dates could not establish original report availability by 18:00 IST. The retrospective temperature-change comparison improved on the corresponding temperature-level regression by 39.28 MW MAE. Eight focused tests passed in 4.55 seconds. Checked all 24 distinct dates in the two top-20 rankings against the daily CSV. See the [persistence analysis](../reports/persistence_analysis.md) and [validation audit](../reports/persistence_error_analysis.csv).

## Experiments D and E — Predicting changes in peak load

Ran scripts/06_train_changes.py with 2,016 training rows and the 628 matched 2021–2022 dates. The run took 4.54 seconds inside the script. Load-only residual XGBoost with recent changes and trend averaged 576.89 MW absolute error versus 588.19 MW for persistence. The lead reversed in 2022. On 123 rapid-change days the best load-only tree was residual Random Forest at 1,052.45 MW, behind Ridge at 1,036.76 MW. The 503.99 MW overall result for the full weather residual forest uses realised temperatures and is retrospective. Verified both tables against the CSV. Twelve focused tests passed in 4.03 seconds. The [analysis](../reports/ml_change_analysis.md) documents assumptions, thresholds and stability checks. The data reader stopped at December 31, 2022.

## GitHub repository setup

Created the private [GridMind repository](https://github.com/Aradhya-18/GridMind) and linked the local project to origin. The full project test suite passed all 50 tests in 24.21 seconds. Git excludes the local environment, raw and processed data, credentials and fitted model files.

## 2026-12-15 — Persistence uncertainty and high-load scenarios

Ran `python scripts/10_evaluate_uncertainty.py` using 365 days of past errors through D−2. On 713 measured validation dates in 2021–2022, the 80% and 90% intervals covered 78.26% and 89.48% with mean widths of 1,787.7 and 2,612.6 MW. Seventeen missing peaks were left unscored. No final test outcomes were used.

Compared the training 90th percentile (11,840.5 MW), a trailing seasonal reference and a hypothetical 15,000 MW capacity. Differences between scenario shares and observed frequencies within bands limit probability claims. See [risk analysis](../reports/risk_analysis.md).

All 19 tests in test_risk.py, test_uncertainty.py and test_train_baselines.py passed. Verified unchanged central forecasts and 80% endpoints against the prior validation file on all 730 dates and checked scenario bounds and ordering for the two fixed limits.

## 2026-12-15 — Frozen final uncertainty evaluation

Ran `python scripts/10_final_uncertainty.py` through April 28, 2024. On 476 matched dates, 80% and 90% intervals covered 81.51% and 90.76% with mean widths of 2,132.3 and 3,072.6 MW. The 80% results agree with the prior evaluation. Compared both frozen high-load lines, the seasonal line and illustrative capacity without retuning. See [final calibration and limitations](../reports/final_risk_analysis.md). All 21 targeted tests passed across final uncertainty, risk, uncertainty and baseline training.

## 2026-12-15 — Prospective persistence uncertainty

Extended the existing collect and issue commands to refresh [trial uncertainty tracking](prospective_trial.md) and ran `python scripts/11_prospective_trial.py score`. Two forecasts were issued, December 15 was missed and the December 14 peak of 17,832 MW yielded one signed residual of −735 MW. The December 16 outcome is pending. No intervals or scenario shares were issued. Coverage, mean width and calibration remain undefined until forecasts qualify and outcomes arrive. No previous issue was rewritten. The seasonal reference lacks three years of verified same-season receipts.

All 23 targeted trial, uncertainty, final uncertainty and risk tests passed using a project-local pytest temporary directory after the default temporary directory failed.

## 2026-12-15 — GitHub research summary

Updated the README with final interval widths and coverage, calibration by threshold, the illustrative capacity limitation and a dated prospective trial snapshot. Checked the figures against the historical score tables and local trial ledger. The full test suite passed all 69 tests.

## 2026-12-15 — Economic simulation

Recorded the [comparison protocol](economic_protocol.md) before scoring. Ran `python scripts/11_economic_simulation.py` on 713 measured dates in 2021–2022. The empirical quantile plan had the lowest simulated penalty in all four scenarios, with 99.05%, 86.73%, 60.41% and 40.65% of central-plan cost respectively. The 5% buffer increased cost at equal penalties. [Results and limitations](../reports/economic_analysis.md) use hypothetical units without market-price or savings claims. Independently checked all 12 totals and exceedance counts. All 87 tests passed.

## 2026-12-15 — Frozen economic strategies on the final calendar

Ran `python scripts/11_economic_simulation.py --final` without retuning. Across 483 eligible dates through April 28, 2024, quantile plans cost 99.98%, 89.51%, 64.07% and 46.56% of central simulated cost at ratios 1, 2, 5 and 10. At equal penalties the ordering reversed on the 476 matched dates. See [final economic comparison](../reports/final_economic_analysis.md). Independently verified the cost totals, mean gaps and exceedance counts for all 24 rows. The earlier development CSV hash was unchanged. All 88 tests passed.

## 2026-12-15 — Phase II-A and II-B

Recorded the [walk-forward protocol](phase_ii_protocol.md) before running `python scripts/12_phase_ii.py`. Used the bounded 2014–2022 calendar only. On 1,749 measured dates in 2018–2022 the best pooled candidate, extended residual Elastic Net, achieved 4.57% MAPE and 503.97 MW MAE versus 4.63% and 506.86 MW for persistence. It won only two annual folds and missed the 4% objective. See [paired comparisons](../reports/phase_ii_analysis.md).

Seven targeted tests in test_phase_ii.py and test_train_baselines.py passed. Independently recalculated MAPE and MAE for all 63 rows from daily predictions. The rerun after updating pandas date attribute names had a different CSV hash but the same pooled MAPE and MAE to four decimal places. No final or prospective data were used.

## 2026-12-15 — Phase II-C residual comparison

Recorded the [Phase II-C protocol](phase_iic_protocol.md) before scoring. Installed and pinned CatBoost 1.2.10 and LightGBM 4.7.0 with their additional dependencies. Used scikit-learn for the spline GAM and HistGradientBoosting. Pip reported no broken requirements.

Ran `python scripts/13_phase_iic.py` on the Phase II-B folds. Extended CatBoost led with 4.5639% MAPE and 502.50 MW MAE over 1,749 days, beating persistence on both measures in two annual folds. The 4% goal remains unmet. See [analysis](../reports/phase_iic_analysis.md). Verified all 70 MAPE and MAE pairs independently from the daily file. Nine targeted tests passed in test_phase_iic.py, test_phase_ii.py and test_train_baselines.py. The final period and prospective trial stayed outside the run.

## 2026-12-15 — Phase II-D training history

Recorded the [window protocol](phase_iid_protocol.md) before running `python scripts/14_phase_iid.py`. Reused five development folds, eight residual learners and the extended features. Rolling three-year Elastic Net led with 4.5293% MAPE and 498.30 MW MAE across 1,749 dates. CatBoost did best with five years. See [results and limitations](../reports/phase_iid_analysis.md). Recomputed all 231 MAPE and MAE pairs independently from the development predictions. All 17 targeted tests passed after excluding inferred pandas frequency metadata from a date equality test. The final period and trial stayed outside the work.

## 2026-12-16 — Phase II-E ensemble forecasting

Recorded the [ensemble protocol](phase_iie_protocol.md) before running `python scripts/15_phase_iie.py`. On 1,749 measured days the equal blend led with 4.4855% MAPE and 492.85 MW MAE versus 4.5018% and 494.11 MW for learned weights. [Phase II-E analysis](../reports/phase_iie_analysis.md) documents high error correlations and the 2018 equal-weight start. Independently verified both combinations on all 1,826 dates and all 56 MAPE and MAE pairs. Corrected a synthetic test expectation about the influence of smaller denominators in MAPE. All 20 targeted tests passed. Final dates and trial records were excluded.

## 2026-12-16 — Phase II-F temperature correction

Recorded the [protocol](phase_iif_protocol.md) before running `python scripts/16_phase_iif.py`. On 629 paired development dates, archived GFS inputs yielded 4.5742% MAPE and 547.35 MW MAE versus 5.0722% and 604.28 MW for the equal ensemble. No fixed-offset date supplied verified issuance-time evidence. The longer ERA5 result is retrospective. See [analysis](../reports/phase_iif_analysis.md). Verified 27 MAPE and MAE pairs independently. All 13 targeted tests passed. Used no final or trial data.

## 2026-12-16 — Public release preparation

Reviewed the economic simulations and Phase II-A through II-F changes for publication. All 42 targeted economics, Phase II and baseline tests passed. Verified that Git excludes raw inputs, local trial receipts, trained artifacts and environment files. The published research results remain subject to the historical availability limitations documented in each report.

## 2026-12-16 — Research overview

Updated the README to distinguish the original historical test, Phase II development results, the weather archive comparison and the simulated economic penalties. Checked the main score tables against the CSVs, verified 44 internal references and 20 script paths, and ran 45 targeted setup, baseline, economics and Phase II tests successfully.
