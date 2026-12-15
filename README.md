# GridMind

**Day-ahead electricity forecasting for Rajasthan, India**

At 6 PM, today’s electricity peak can still change. How accurately can we predict tomorrow’s peak using the reports already available? GridMind tests that question against a simple rule called **persistence**, which copies the latest complete daily peak.

On 476 matched test days, **linear regression reduced the average forecast error by 2.23%** relative to persistence. Random Forest increased it by 22.78%. On high-load days, persistence was more accurate than either model. That change in ranking motivated a closer look at when more complex forecasts help.

[Final evaluation](reports/final_evaluation.md) · [Research log](docs/research_log.md) · [Prospective trial](docs/prospective_trial.md) · [Reproduction guide](#reproducing-the-research)

## What the grid supplied

The target is Rajasthan’s **daily peak load met**, the highest power supplied during a local calendar day, measured in megawatts (MW). Supply constraints can leave some demand unmet. Adding the day’s maximum shortfall to its maximum supply would assume both occurred at the same time. The records lack the timestamps needed to establish that.

![Monthly mean of Rajasthan’s daily peak load met from 2014 through 2022](reports/figures/monthly_peak.png)

The annual mean of daily peaks rose from 8,443 MW in 2014 to 13,480 MW in 2022. Even with that growth, peaks two days apart were closely related. Their correlation was 0.905 during validation, compared with 0.745 for peaks a week apart. This helps explain why copying a recent observation was competitive. [Exploratory analysis](reports/exploratory_analysis.md) · [Persistence investigation](reports/persistence_analysis.md)

## Research design

**Data quality.** The electricity archive spans 4,136 calendar days from January 2013 through April 2024. I kept 243 missing targets blank and built a complete daily calendar so gaps could never shift a lag by one day. Some publisher corrections used later observations. I used original reports for load history and fitting, and the released quality-controlled peaks for historical scoring. [Electricity audit](reports/electricity_data_audit.md) · [Data dictionary](docs/data_dictionary.md)

**Forecast timing.** For a Wednesday forecast issued by 6 PM IST on Tuesday, Monday is the latest complete day assumed available. Rolling averages end on Monday too. The historical files lack original delivery timestamps, so this is an assumption. Moving the latest eligible report back one more day raised validation error from 588.19 to 718.13 MW on the same dates. [Feature definitions](docs/feature_dictionary.md)

**Weather.** I combined ERA5 estimates for Jaipur, Jodhpur, Kota, Bikaner, Udaipur and Ajmer with equal city weights. Experiments using the target day’s realised weather are labelled retrospective. The live trial requires a specific weather model run received before the forecast deadline. [Weather audit](reports/weather_data_audit.md) · [Forecast availability study](reports/operational_forecast_analysis.md)

| Stage | Period | Method |
|---|---|---|
| Training | 2014–2020 | Fit on 2,016 eligible days. Select tree settings using expanding training windows that predict 2018, 2019 and 2020 in turn. Fit preprocessing inside each window. |
| Validation | 2021–2022 | Advance the forecast date one day at a time with fixed model parameters. Compare all candidates on 628 shared dates. Missing targets excluded 17 days and incomplete histories excluded another 85. |
| Final test | 1 Jan 2023 – 28 Apr 2024 | Freeze model choices, features, thresholds and metrics. Refit learned configurations on 2,644 eligible dates through 30 Dec 2022. Score the four day-ahead methods on 476 shared dates. |

Persistence had the lowest mean absolute error in the original baseline comparison, **588.19 MW** versus **596.42 MW** for linear regression. I retained it as the reference for the final test and the prospective trial. [Baseline comparison](reports/baseline_analysis.md) · [Frozen evaluation protocol](docs/evaluation_protocol.md)

## Final test results

| Model | MAE (MW) | RMSE (MW) | MAPE | Bias (MW) |
|---|---:|---:|---:|---:|
| Linear regression | **640.69** | **954.26** | **4.69%** | −87.52 |
| Persistence | 655.31 | 1,015.59 | 4.84% | −12.89 |
| Random Forest | 804.60 | 1,125.09 | 5.71% | −174.75 |
| Seasonal naive, same weekday last week | 1,179.41 | 1,636.62 | 8.76% | +6.91 |

MAE averages the size of each miss. RMSE gives larger misses more weight. MAPE expresses the average miss as a percentage of each day’s measured peak. Bias averages forecast minus actual, so a negative value means the model tended to predict too little.

On the **306 days at or above 13,784 MW**, persistence had an MAE of 528.91 MW versus 549.29 MW for linear regression. The threshold came from the highest 10% of eligible development loads. Growth made it much more common in the later period. Only three test dates qualified as extremely hot, too few for a reliable comparison. [Scores by season and event](reports/final_model_comparison.csv) · [Daily predictions](reports/test_predictions.csv)

### How uncertain were the forecasts?

For each date, I ranked persistence’s available absolute errors from the previous 365-day window ending two days before the target. I used the corresponding error size above and below the point forecast to form each interval. Coverage measures how often the actual peak fell inside the interval. Width measures the distance between its endpoints.

| Target coverage | Observed coverage on 476 test days | Average full width | Coverage on 306 high-load days |
|---|---:|---:|---:|
| 80% | 81.51% | 2,132 MW | 87.91% |
| 95% | 94.12% | 3,932 MW | 97.39% |

The wider interval covered 448 of 476 peaks. Its average span of nearly 4,000 MW illustrates why coverage alone is an incomplete measure of usefulness. [Interval method](reports/persistence_uncertainty.md) · [Final interval results](reports/final_persistence_interval_results.csv)

## Follow-up research on rapid changes

After the original final evaluation, I returned to the **2021–2022 validation dates** to investigate a different modelling question. Could a tree model predict how much to add to the latest peak? This is called residual modelling. A predicted change of −300 MW would turn a 12,000 MW persistence forecast into 11,700 MW.

| Validation experiment | All 628 days, MAE (MW) | 123 large-change days, MAE (MW) |
|---|---:|---:|
| Persistence | 588.19 | 1,128.45 |
| Ridge regression | 596.76 | **1,036.76** |
| XGBoost predicting the peak directly | 943.52 | 1,134.41 |
| XGBoost predicting the change with the same inputs | 616.08 | 1,053.89 |
| Residual XGBoost with recent load changes and trend | **576.89** | 1,068.75 |
| Residual Random Forest with recent load changes and trend | 597.45 | 1,052.45 |

A large change was a daily move of at least 622.2 MW in either direction, based on the training distribution. Residual XGBoost with recent load features improved on persistence by 1.92% overall, but that lead reversed in 2022. Ridge performed best among these methods on large-change days. These follow-up experiments still need independent evaluation. [Tree model comparison](reports/ml_analysis.md) · [Residual experiments](reports/ml_change_analysis.md)

**Retrospective weather result.** A residual Random Forest using realised temperature changes and deviation from the historical monthly average achieved 503.99 MW validation MAE. No archived Jaipur forecast in the final period met the trial’s requirement for verified receipt before 6 PM. The retrospective result therefore leaves an open question about how much forecast weather helps in practice.

## Prospective trial

The 90-day trial runs from **14 December 2026 to 13 March 2027**. GridMind records when each official load report and named weather forecast arrives, saves each prediction before the deadline and records missed issues. It compares persistence with an experimental Jaipur temperature regression trained using historical weather. [Trial protocol](docs/prospective_trial.md) · [Grid-India daily reports](https://grid-india.in/en/reports/daily-psp-report)

**Snapshot as of 15 December 2026.** For 14 December, Rajasthan’s measured peak was 17,832 MW. Persistence overpredicted by 735 MW and the Jaipur model by 32 MW. Both missed the 15 December issuance, and both forecasts for 16 December were recorded before cutoff. One scored day is insufficient to rank the models. The trial will also track how often forecasts arrive on time. [Trial records and outcomes](docs/research_log.md)

## Reproducing the research

The repository includes source code, tests, reports and evaluation tables. Raw inputs, processed data, fitted models and live receipt files stay local. The setup checks below work on a fresh clone using Python 3.11 and Windows PowerShell.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q tests/test_setup.py
```

<details>
<summary>Prepare the data and reproduce the development experiments</summary>

Download the five electricity tables from [Hunt and Bloomfield’s Zenodo archive](https://zenodo.org/records/14983362). Place these files in `data/raw/electricity/` with their original names.

- `peak_met_MW.csv`
- `corrected_peak_met_MW.csv`
- `peak_unmet_MW.csv`
- `daily_energy_met_MU.csv`
- `corrected_daily_energy_met_MU.csv`

Run the following from the project root. The interval script runs before the persistence analysis because that analysis checks its validation dates against the saved interval file. The weather collector needs internet access and reuses validated downloads. Its `--urls` option prints manual download links. Weather data come from [Open-Meteo’s Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) using ECMWF ERA5 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python scripts/01_clean_electricity.py
& $python scripts/02_download_weather.py
& $python scripts/03_build_dataset.py
& $python scripts/04_explore_data.py
& $python scripts/05_baseline_forecasts.py
& $python scripts/05_train_baselines.py
& $python scripts/09_persistence_intervals.py
& $python scripts/05_analyze_persistence.py
& $python scripts/06_train_ml.py
& $python scripts/06_train_changes.py
& $python -m pytest -q
```

The full test suite checks generated datasets and fitted pipelines. The historical final evaluation has already been used. Any further model selection requires fresh independent observations. The trial guide covers collecting time-stamped inputs and issuing live forecasts.

</details>

[Source modules](src/) · [Runnable scripts](scripts/) · [Tests](tests/) · [Reports](reports/) · [Project documentation](docs/)
