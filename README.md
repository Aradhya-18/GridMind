# GridMind

**Day-ahead peak electricity forecasting and capacity planning in Rajasthan, India**

At 6 PM, today’s electricity peak can still change. How well can we predict tomorrow’s peak with the reports already available? And how much extra capacity should we plan for if underestimating the peak is especially costly?

I built GridMind to study both decisions. The benchmark, **persistence**, repeats the latest complete daily peak. I tested when more complex models improve on that rule, then used past forecast errors to study uncertainty and the cost of planning too much or too little.

| Research question | Main finding | Evidence |
|---|---|---|
| Which model performed best on the original test? | Linear regression averaged **640.69 MW** of absolute error. Persistence did better on high-load days. | [476 test days](#original-historical-test) |
| Did combining models help? | A simple average of five forecasts achieved **4.49% MAPE** and beat persistence in all five development years. | [1,749 walk-forward predictions](#phase-ii-experiments) |
| Did temperature explain remaining errors? | Archived forecasts reduced MAPE from **5.07% to 4.57%** on shared dates. Their availability at the deadline remains unverified. | [629 paired days](#weather-and-the-forecast-deadline) |
| Did planning for uncertainty help? | With a fivefold penalty for insufficient capacity, the quantile strategy reduced simulated loss by **35.93%**. Equal penalties produced a near tie. | [483 simulated events](#economic-optimisation) |

[Research log](docs/research_log.md) · [Uncertainty and risk](#uncertainty-and-high-load-risk) · [Limitations](#research-limitations) · [Reproduction guide](#reproducing-the-research)

## Data and forecast timing

The target is Rajasthan’s **daily peak load met**, the highest power supplied during a local calendar day, measured in megawatts (MW). Demand can exceed what the grid supplies. Adding the largest reported shortfall to the largest supplied load would assume the two occurred simultaneously. The data lack the timestamps needed to establish that.

![Monthly mean of Rajasthan’s daily peak load met from 2014 through 2022](reports/figures/monthly_peak.png)

The annual mean of daily peaks rose from 8,443 MW in 2014 to 13,480 MW in 2022. This raised a practical question for model training. How much can older observations tell us about a growing electricity system? [Exploratory analysis](reports/exploratory_analysis.md)

- **Calendar integrity.** I preserved 243 missing targets across 4,136 calendar days from January 2013 through April 2024. Keeping those dates in place ensures that a seven-day lag always refers to the same weekday. [Electricity audit](reports/electricity_data_audit.md)
- **Forecast deadline.** For a Wednesday forecast issued by 6 PM IST on Tuesday, Monday is the latest complete day assumed available. Rolling load features end on Monday too. On the same validation dates, delaying the latest report by one more day raised persistence error from 588.19 to 718.13 MW. [Persistence investigation](reports/persistence_analysis.md)
- **Data revisions.** Some publisher corrections used later observations. I used original load reports for predictors and training labels, reserving the released quality-controlled peaks for historical scoring. [Feature dictionary](docs/feature_dictionary.md)

## Original historical test

I trained on 2014–2020, compared candidates on 628 shared dates in 2021–2022 and froze the [evaluation protocol](docs/evaluation_protocol.md) before scoring 1 January 2023 through 28 April 2024. Learned models were refitted once on eligible data through 30 December 2022. All four methods below were scored on the same 476 dates.

**Mean absolute error (MAE)** averages the size of daily misses in MW. **Mean absolute percentage error (MAPE)** divides each miss by that day’s measured peak before averaging the percentages. Lower values are better for both.

| Model | MAE (MW) | MAPE | RMSE (MW) | Bias (MW) |
|---|---:|---:|---:|---:|
| Linear regression | **640.69** | **4.69%** | **954.26** | −87.52 |
| Persistence | 655.31 | 4.84% | 1,015.59 | −12.89 |
| Random Forest | 804.60 | 5.71% | 1,125.09 | −174.75 |
| Same weekday one week earlier | 1,179.41 | 8.76% | 1,636.62 | +6.91 |

Root mean squared error (RMSE) gives larger misses more weight. Bias averages forecast minus actual, so a negative value indicates a tendency to forecast too little.

Linear regression reduced MAE by 2.23% relative to persistence overall. On the 306 days at or above 13,784 MW, persistence had the smaller error, 528.91 MW versus 549.29 MW. That reversal motivated a closer look at what makes a forecast useful for planning. [Final evaluation](reports/final_evaluation.md) · [Scores by season and event](reports/final_model_comparison.csv)

## Phase II experiments

After the original test, I returned to development data to investigate whether models could learn **how much the peak would change**. For example, a predicted change of −300 MW converts a 12,000 MW persistence forecast into 11,700 MW. This approach is called residual modelling.

I used five annual walk-forward folds. The first trained on data from 2014 through 30 December 2017 and forecast 2018. Each January, I advanced the training cutoff by one year and fitted preprocessing inside that fold. All methods below share 1,749 measured days from 2018–2022. The original test and Phase II cover different years. Compare models within each table. [Walk-forward protocol](docs/phase_ii_protocol.md)

| Development experiment | MAPE | MAE (MW) |
|---|---:|---:|
| Persistence | 4.6287% | 506.86 |
| [II-A/B · Elastic Net with extended load history](reports/phase_ii_analysis.md) | 4.5675% | 503.97 |
| [II-C · CatBoost with extended load history](reports/phase_iic_analysis.md) | 4.5639% | 502.50 |
| [II-D · Elastic Net with three years of training data](reports/phase_iid_analysis.md) | 4.5293% | 498.30 |
| [II-E · Ensemble with learned weights](reports/phase_iie_weights.csv) | 4.5018% | 494.11 |
| [II-E · Equal-weight ensemble](reports/phase_iie_analysis.md) | **4.4855%** | **492.85** |

**The effect of training history depended on the model.** I compared eight learners across expanding, three-year, five-year and recency-weighted training. Elastic Net performed best with three years, CatBoost with five. Giving recent observations more weight improved only two of the eight models over expanding training.

**Equal weights beat learned weights.** I averaged five forecasts with 20% weight each. The ensemble combines persistence, Elastic Net and Ridge trained on three years, and CatBoost and XGBoost trained on five years. For comparison, I fitted nonnegative weights summing to one using only earlier walk-forward errors. Both methods started with equal weights in 2018. The simple average reduced MAE by 14.02 MW versus persistence and improved both metrics in every fold. The margin varied from just 0.60 MW in 2020 to 37.62 MW in 2021. The individual models’ [error correlations](reports/phase_iie_correlations.csv) ranged from 0.92 to 0.99, suggesting that they often missed in the same direction.

### Weather and the forecast deadline

In [Phase II-F](reports/phase_iif_analysis.md), I trained a regression to predict the equal-weight ensemble’s remaining error. Inputs included mean temperature, degrees above 25 °C and two-day changes in both measures. Jaipur, Jodhpur, Kota, Bikaner, Udaipur and Ajmer received equal weight.

| Comparison on the same 629 dates in 2021–2022 | MAPE | MAE (MW) |
|---|---:|---:|
| Equal-weight ensemble | 5.0722% | 604.28 |
| Add the average past error | 5.0362% | 597.83 |
| Adjust using archived GFS temperature forecasts | 4.5742% | 547.35 |
| Adjust using realised ERA5 temperature, retrospective | 4.3297% | 517.66 |

The archived forecasts reduced MAE by 56.93 MW on these dates. The archive combines hourly values without enough publication evidence to establish which runs were available by 6 PM. ERA5 reconstructs conditions after the event. **Verified day-ahead performance with weather remains an open question.** [Forecast availability audit](reports/operational_forecast_analysis.md) · [Weather results](reports/phase_iif_results.csv)

## Uncertainty and high-load risk

I ranked absolute persistence errors over the previous 365 calendar days ending two days before each target. I added and subtracted the selected error size to form an interval. Coverage is the share of measured peaks inside the bounds. Width is the distance between them.

| Target coverage | Observed on 476 test days | Mean width | Coverage on 306 high-load days |
|---|---:|---:|---:|
| 80% | 81.51% (388/476) | 2,132 MW | 87.91% |
| 90% | 90.76% (432/476) | 3,073 MW | 95.10% |
| 95% | 94.12% (448/476) | 3,932 MW | 97.39% |

Moving from 80% to 90% covered 44 additional peaks at the cost of roughly 940 MW in extra width. [Interval results](reports/final_uncertainty_results.csv) · [95% comparison](reports/final_persistence_interval_results.csv)

To study high-load risk, I added each past signed error to the central forecast and counted how often those scenarios crossed a threshold. The historical 90th percentile of 13,784 MW was exceeded on 64.29% of matched dates as load grew. A rolling seasonal threshold was exceeded on 39.71%.

The average scenario share above an illustrative 15,000 MW limit was 47.88%, close to the observed 47.27%. Yet on 31 days in the 60–80% band, the average share was 74.78% and the observed rate was 64.52%. This gap limits confidence in daily probability estimates. [Risk analysis](reports/final_risk_analysis.md) · [Calibration by band](reports/final_risk_calibration.csv)

## Economic optimisation

How should a planner respond if one MW of insufficient capacity costs five times as much as one excess MW? I compared three plans derived from persistence on 483 measured days in the original test period. Seven additional days qualified because these plans needed fewer inputs than the four-model comparison.

For planned capacity $Q$ and measured peak $D$, I scored each daily peak as one event. The excess penalty $C_o$ and insufficiency penalty $C_u$ are hypothetical cost units per MW per event.

$$
L(Q,D) = C_o\max(Q-D,0) + C_u\max(D-Q,0)
$$

The central plan uses persistence directly. The fixed reserve adds 5%. The quantile plan chooses the point in the historical error scenarios where the expected cost of extra capacity balances the expected penalty it avoids. The required fraction is $q=C_u/(C_u+C_o)$. With a 5:1 penalty ratio, that is the 83.3rd percentile.

| Insufficient to excess penalty | Central plan | Fixed 5% reserve | Quantile plan |
|---|---:|---:|---:|
| 1:1 | 100% | 142.02% | 99.98% |
| 2:1 | 100% | 104.88% | 89.51% |
| 5:1 | 100% | 68.30% | 64.07% |
| 10:1 | 100% | 51.85% | 46.56% |

Each row expresses simulated cost relative to the central plan at that ratio. At 5:1, the quantile plan reduced the penalty by **35.93%** and had fewer exceedances than the fixed reserve (73 versus 77). With equal penalties, its 0.02% advantage reversed on the 476 matched dates. At 10:1, the lower penalty came with substantial excess capacity, averaging 1,126 MW versus 320 MW for the central plan.

These are simulated trade-offs. Daily peaks provide no shortage duration, hourly procurement prices or verified supply constraints. The results cannot establish financial savings or predict outages. [Economic protocol](docs/economic_protocol.md) · [Derivation](reports/economic_analysis.md) · [Final comparison](reports/final_economic_analysis.md) · [Full results](reports/final_economic_simulation.csv)

## Research limitations

- **Independent evaluation.** Earlier development scores informed the Phase II shortlist. The original test period has already been examined. New candidates need fresh observations. The goal of pooled MAPE below 4% remains unmet.
- **Availability.** Historical load delivery times are unknown. A late report can change the latest eligible input. Archived weather also requires evidence that the forecast was published before the decision.
- **Changing conditions.** Growth can make historical thresholds common and alter interval coverage. Only three original matched test dates qualified as extremely hot, too few for a reliable comparison.

### Prospective trial

The [90-day trial](docs/prospective_trial.md) runs from 14 December 2026 through 13 March 2027. It compares persistence with a separate Jaipur weather regression. It records the receipt times of [Grid-India reports](https://grid-india.in/en/reports/daily-psp-report) and named weather runs, preserves issued forecasts and counts missed deadlines.

At the 16 December 2026 check, two paired forecasts had been issued, one had a measured outcome and one deadline had been missed. One outcome is insufficient to rank the models. Intervals and risk scenarios require 30 verified errors. The Phase II ensemble has yet to undergo prospective evaluation. [Trial log](docs/research_log.md)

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
<summary>Prepare the data and reproduce the historical experiments</summary>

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
& $python scripts/10_evaluate_uncertainty.py --capacity-mw 15000
& $python scripts/10_final_uncertainty.py
& $python scripts/11_economic_simulation.py
& $python scripts/11_economic_simulation.py --final
```

The uncertainty scripts use the prepared electricity data and the archived [test predictions](reports/test_predictions.csv). The capacity option applies to validation. The final script keeps the published thresholds fixed. The economic simulation uses persistence and its signed errors. The default run scores 2021–2022 and `--final` replays the published 2023–2024 scenarios.

</details>

<details>
<summary>Reproduce Phase II with development data</summary>

After preparing the electricity calendar, run the scripts in order. Each stage reuses earlier walk-forward predictions. Phase II-F also needs the combined weather calendar. Script 07 downloads the [Open-Meteo archive](https://open-meteo.com/en/docs/previous-runs-api) and reuses cached files when available. Archive coverage may change.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python scripts/12_phase_ii.py
& $python scripts/13_phase_iic.py
& $python scripts/14_phase_iid.py
& $python scripts/15_phase_iie.py
& $python scripts/07_download_archived_forecasts.py
& $python scripts/16_phase_iif.py
```

Run `& $python -m pytest -q` after generating the required local datasets and fitted pipelines. The [tests](tests/) cover forecast timing, feature calculations, ensemble weights and economic loss.

With a local trial ledger, run `& $python scripts/11_prospective_trial.py score` to refresh the summaries from saved receipts. The [trial guide](docs/prospective_trial.md) covers collecting time-stamped inputs and issuing live forecasts.

</details>

[Source modules](src/) · [Runnable scripts](scripts/) · [Tests](tests/) · [Reports](reports/) · [Project documentation](docs/)
