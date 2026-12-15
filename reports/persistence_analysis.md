# Why persistence led on average in Rajasthan

**Recent load carried most of the useful information.** Across 628 matched days in 2021–2022, copying the latest eligible peak missed by **588.19 MW** on average. Linear Regression missed by **596.42 MW**, a gap of **8.23 MW** or about **1.4%** of the linear model’s error. The result depended on how often load changed sharply. Persistence led on the 496 smaller-change days by 33.4 MW. Linear Regression led on the 123 large-change days by 91.5 MW. Nine dates lacked yesterday’s measured peak for this diagnostic.

The advantage was much larger against the weekly rule and moving average. They rely on older days, so they can lag behind a changing load level. On high-load days, the linear model also tended to pull predictions too low. Its average signed error was −333 MW versus −141 MW for persistence.

## How stable was the lead?

| Model | Mean absolute error (MW) | Root mean squared error (MW) | Mean signed error (MW) |
|---|---:|---:|---:|
| Persistence | 588.19 | 824.93 | −30.25 |
| Linear Regression | 596.42 | 797.84 | −119.10 |
| Ridge | 596.76 | 798.16 | −119.45 |
| Seven-day moving average | 751.95 | 1,036.04 | −74.68 |
| Seasonal naive | 1,026.93 | 1,378.84 | −99.98 |

The target is the highest power supplied during a local day in Rajasthan, in megawatts (MW). A signed error is forecast minus measured peak. A negative average indicates underprediction. Mean absolute error (MAE) averages the size of the miss, ignoring direction. Root mean squared error (RMSE) squares each miss, averages those squares and takes the square root. That extra weight on large misses gives **Linear Regression the lowest RMSE**.

Persistence was closer than Linear Regression on 329 of 628 dates. Linear Regression led in 2021 (558.30 versus 572.42 MW MAE). Persistence led in 2022 (601.63 versus 628.91 MW). The result also varies with which weeks are included. In a paired block bootstrap, I resampled 14-day calendar stretches with replacement 5,000 times, preserving missing days and pairing each day’s two errors. The middle 95% of simulated MAE advantages for persistence ranged from **−17.41 to +33.55 MW**. Both winners are plausible under this sensitivity check. Two years and one block length leave considerable uncertainty about future performance.

## How quickly does load change?

Autocorrelation compares the measured peak on each day with the peak a fixed number of calendar days earlier. A value close to +1 means higher days tend to line up with higher days. Zero means little straight-line relationship. Each pair requires both quality-controlled (QC) measurements. A missing date never turns a two-day gap into a one-day gap.

| Lag (days) | 2014–2022 pairs | Correlation | 2021–2022 pairs | Correlation |
|---:|---:|---:|---:|---:|
| 1 | 3,056 | 0.977 | 699 | 0.956 |
| 2 | 3,037 | 0.955 | 697 | 0.905 |
| 3 | 3,021 | 0.934 | 694 | 0.855 |
| 7 | 3,016 | 0.882 | 690 | 0.745 |
| 14 | 3,001 | 0.828 | 682 | 0.604 |
| 28 | 2,986 | 0.730 | 668 | 0.361 |

For each consecutive pair, subtract yesterday’s peak from today’s and take the absolute value. Across 2014–2022 the **mean change was 314.07 MW and the median was 223 MW**. Within 2021–2022 the mean was **411.43 MW** and the median **295 MW**. Half the changes were at or below the median. Large jumps pull the mean upward. These are one-day changes. Persistence usually spans two days because yesterday is still in progress at issuance.

Growth and seasonality can raise correlations across long periods. Even within validation, two days earlier correlated more strongly with the target than the same weekday a week earlier (0.905 versus 0.745). The individual validation correlations use all available pairs within that period, so the counts differ from the matched forecasting sample.

## Why 628 dates qualified

I recreated the five predictions using the [baseline definitions](../src/baselines.py), fitted both regressions on the same 2,016 original reports from January 9, 2014 through December 30, 2020, and checked all 15 pooled and yearly rows against the [original scores](baseline_results.csv). All observation counts, MAEs, RMSEs, percentage errors and biases matched. The 730 daily eligibility flags and persistence predictions also matched the saved validation interval file.

| First applicable reason | 2021 | 2022 | Total |
|---|---:|---:|---:|
| Missing QC target | 13 | 4 | 17 |
| Target available, missing original D−2 | 11 | 3 | 14 |
| Target and D−2 available, missing D−7 | 12 | 4 | 16 |
| Another gap in D−8 through D−2 | 40 | 15 | 55 |
| All models and target available | 289 | 339 | **628** |
| Calendar days | 365 | 365 | **730** |

Each row gets one reason in table order. Four of the 17 missing targets also had incomplete history. One missing load report can invalidate several seven-day windows. Of 713 measured days, persistence could score 713, seasonal naive 697, and each remaining model 628. Every comparison below uses the **same 628 dates**. The 85 measured days outside that set had a persistence MAE of 666.25 MW. Including them brings its MAE to **597.49 MW** across all 713.

The [daily audit CSV](persistence_error_analysis.csv) retains all 730 days. Filter `matched` for the comparison. `exclusion` gives the first reason and `missing_history_dates` lists every gap in the seven-day window. Model columns and signed errors are in MW. The two rank columns let you audit both samples. Blank measurements, errors and flags indicate unavailable evidence.

## What was knowable at 6 PM IST?

Let D denote the target date. At 18:00 India time on D−1, six hours remain in D−1. The rule takes the latest original peak dated D−2 or earlier. I replayed every validation forecast using only the history ending on D−2. **All 730 forecasts matched**, and all 628 shared forecasts used D−2 exactly. On 17 calendar dates the rule looked farther back, including 14 with measured targets. The oldest source was six days before D. The CSV records the assumed issue time and observation date for each forecast.

**Actual delivery by the cutoff remains unverified.** The historical load tables omit publication and revision times. I also queried Grid-India’s daily PSP catalogue for December 2020 through December 2022. Among 761 entries with dates in scope, 736 had a catalogue creation year of 2025 and 25 had 2026. Those later timestamps cannot confirm original availability. The date check verifies the calculation under an assumed reporting delay. If the newest usable report were D−3 or earlier every day, persistence MAE on the same 628 dates would rise to **718.13 MW**, about 130 MW higher. [Grid-India reports](https://grid-india.in/en/reports/daily-psp-report) · [Historical electricity audit](electricity_data_audit.md)

The original reports supply predictors and training labels because publisher corrections can use later readings. QC values supply scoring labels and descriptive load changes. On the 628 matched days, original and QC values agreed for both the source day and target day. That agreement cannot establish publication time.

## When did each baseline work best?

All entries after the day count are MAE in MW. Lower is better. Weekly means the original D−7 peak. Average uses all seven original peaks from D−8 through D−2. Linear and Ridge use standardized calendar features, D−2, D−7 and the seven-day average. Both fit squared errors. Ridge also discourages large coefficients using the original penalty of 1. Each feature’s mean and scale came from training alone.

| Month | Days | Persistence | Weekly | Average | Linear | Ridge |
|---|---:|---:|---:|---:|---:|---:|
| All | 628 | 588.2 | 1,026.9 | 751.9 | 596.4 | 596.8 |
| Jan | 62 | 644.1 | 1,194.3 | 873.6 | 676.8 | 677.6 |
| Feb | 48 | 300.4 | 314.4 | 247.1 | 364.6 | 364.4 |
| Mar | 54 | 556.8 | 768.4 | 559.5 | 503.4 | 502.6 |
| Apr | 36 | 297.9 | 449.9 | 321.6 | 281.8 | 281.6 |
| May | 61 | 781.8 | 1,138.1 | 836.5 | 795.7 | 795.5 |
| Jun | 41 | 731.6 | 1,331.1 | 908.0 | 780.9 | 781.8 |
| Jul | 54 | 755.9 | 1,255.6 | 923.4 | 735.5 | 735.6 |
| Aug | 62 | 796.8 | 1,475.6 | 1,121.2 | 770.7 | 771.5 |
| Sep | 45 | 740.0 | 1,662.7 | 1,173.4 | 715.2 | 716.8 |
| Oct | 53 | 555.4 | 1,197.7 | 877.8 | 506.3 | 507.0 |
| Nov | 59 | 388.8 | 851.4 | 605.2 | 445.1 | 445.6 |
| Dec | 53 | 389.7 | 495.6 | 410.2 | 460.7 | 460.9 |

| Group | Days | Persistence | Weekly | Average | Linear | Ridge |
|---|---:|---:|---:|---:|---:|---:|
| Monsoon | 202 | 760.0 | 1,429.1 | 1,036.7 | 751.0 | 751.8 |
| Post-monsoon | 112 | 467.7 | 1,015.3 | 734.2 | 474.1 | 474.6 |
| Pre-monsoon | 151 | 586.0 | 841.8 | 614.7 | 568.7 | 568.3 |
| Winter | 163 | 460.2 | 708.0 | 538.4 | 514.6 | 514.9 |
| Weekday | 446 | 612.8 | 1,016.5 | 742.4 | 614.2 | 614.4 |
| Weekend | 182 | 528.0 | 1,052.5 | 775.3 | 552.9 | 553.5 |
| Cold | 38 | 579.2 | 953.1 | 715.1 | 628.9 | 629.3 |
| Hot | 26 | 505.1 | 897.5 | 638.4 | 708.8 | 709.5 |
| Middle | 564 | 592.6 | 1,037.9 | 759.7 | 589.1 | 589.4 |
| Below high load | 200 | 755.0 | 1,265.3 | 968.9 | 707.1 | 707.4 |
| High load | 428 | 510.2 | 915.5 | 650.6 | 544.7 | 545.1 |
| Smaller change | 496 | 457.5 | 936.7 | 649.5 | 490.9 | 491.4 |
| Large change | 123 | 1,128.4 | 1,410.9 | 1,186.1 | 1,036.9 | 1,036.8 |
| Change unknown | 9 | 406.2 | 751.2 | 465.3 | 391.6 | 391.2 |

Persistence did particularly well in winter, on weekends and on hot days. The moving average led in February. The monsoon produced the largest seasonal MAE for every model. Groups overlap, and the hot sample contains only 26 dates.

- Winter covers December–February, pre-monsoon March–May, monsoon June–September and post-monsoon October–November. Weekends are Saturday and Sunday.
- Cold and hot use the bottom and top 5% of training daily mean temperatures, at or below 14.60 °C and at or above 35.5875 °C. Each of the six cities has equal weight.
- High load starts at 11,840.5 MW, the 90th percentile of the 2,016 original training labels. A percentile is a cutoff in sorted historical values. Load grew, so 428 validation dates crossed this historical threshold.
- Large daily change starts at 622.2 MW in either direction, the 90th percentile of available consecutive QC changes through December 30, 2020. Classification uses the measured outcome. This is a diagnostic group that cannot be known at forecast time.

## The 20 largest persistence misses

The table ranks **all 713 measured dates** by absolute error, breaking ties by earlier date. The second column gives rank among the 628 matched dates. A dash there identifies one of four dates lost from the five-model comparison. ΔT is the change in realised six-city mean temperature from D−2 to D. Rain is city-average daily precipitation. Both are retrospective ERA5 estimates. Positive errors indicate forecasts above the actual peak.

| Date | Matched rank | Forecast MW | Actual MW | Error MW | ΔT °C | Rain mm | Other flags |
|---|---:|---:|---:|---:|---:|---:|---|
| 2021-05-19 | 1 | 10,866 | 5,951 | +4,915 | -5.83 | 20.95 | — |
| 2022-07-01 | 2 | 14,968 | 10,741 | +4,227 | -5.55 | 26.48 | unusual history |
| 2022-06-19 | — | 14,655 | 10,561 | +4,094 | -2.50 | 2.47 | history incomplete |
| 2022-01-06 | 3 | 14,861 | 11,440 | +3,421 | -2.37 | 4.57 | — |
| 2021-05-21 | 4 | 5,951 | 9,215 | -3,264 | +7.28 | 0.13 | unusual history |
| 2021-09-11 | — | 11,876 | 8,780 | +3,096 | -2.27 | 19.70 | Khejarli's Martyrdom Day, history incomplete |
| 2022-07-02 | 5 | 13,323 | 10,390 | +2,933 | -3.30 | 8.57 | unusual history |
| 2022-06-20 | — | 13,013 | 10,119 | +2,894 | -2.27 | 7.93 | history incomplete |
| 2021-08-22 | 6 | 14,111 | 11,384 | +2,727 | -1.97 | 2.62 | Raksha Bandhan |
| 2022-06-30 | 7 | 15,850 | 13,323 | +2,527 | -3.27 | 2.85 | unusual history |
| 2021-05-18 | 8 | 10,981 | 8,612 | +2,369 | -8.47 | 23.22 | — |
| 2021-09-12 | — | 10,861 | 8,492 | +2,369 | -0.23 | 6.25 | history incomplete |
| 2021-12-28 | 9 | 15,314 | 13,064 | +2,250 | -2.13 | 8.48 | — |
| 2021-07-19 | 10 | 13,220 | 10,975 | +2,245 | -4.05 | 4.73 | unusual history |
| 2021-09-01 | 11 | 13,657 | 11,470 | +2,187 | -2.97 | 14.65 | — |
| 2021-01-05 | 12 | 13,368 | 11,188 | +2,180 | +1.73 | 1.55 | — |
| 2022-05-24 | 13 | 14,365 | 12,193 | +2,172 | -2.98 | 0.33 | — |
| 2022-07-05 | 14 | 9,872 | 12,000 | -2,128 | +3.23 | 7.83 | unusual history |
| 2022-10-08 | 15 | 13,242 | 11,140 | +2,102 | -3.15 | 36.75 | transition |
| 2021-11-19 | 16 | 14,213 | 12,158 | +2,055 | +0.05 | 5.47 | Guru Nanak's Birthday |

These four rows complete the top 20 for the matched sample.

| Date | Matched rank | Forecast MW | Actual MW | Error MW | ΔT °C | Rain mm | Other flags |
|---|---:|---:|---:|---:|---:|---:|---|
| 2022-01-10 | 17 | 10,256 | 12,305 | −2,049 | −3.70 | 0.00 | unusual history |
| 2021-05-25 | 18 | 8,716 | 10,718 | −2,002 | +4.38 | 0.00 | transition |
| 2021-09-02 | 19 | 13,109 | 11,148 | +1,961 | −1.03 | 9.78 | — |
| 2022-05-26 | 20 | 12,193 | 14,144 | −1,951 | +3.62 | 0.00 | transition, unusual history |

### Which conditions stood out?

| Diagnostic flag | Largest 20 of 713 | Other 693 | Largest 20 matched | Other 608 matched |
|---|---:|---:|---:|---:|
| Temperature moved at least 2.5 °C in two days | 12/20 | 60/693 | 14/20 | 49/608 |
| At least 1 mm of precipitation | 18/20 | 134/693 | 15/20 | 112/608 |
| Both temperature swing and precipitation | 10/20 | 7/693 | 9/20 | 6/608 |
| Listed Rajasthan holiday | 3/20 | 52/693 | 2/20 | 49/608 |
| Within seven days of a season boundary | 1/20 | 113/693 | 3/20 | 93/608 |
| Unusual D−2 load among complete histories | 6/16 | 137/612 | 8/20 | 135/608 |

The temperature threshold is the training 90th percentile of absolute two-day changes. The rainfall cutoff is a descriptive choice. Unusual history means the original D−2 load differed from the median of D−8 through D−3 by at least 968.7 MW, also a training 90th percentile. The median gives a reference less sensitive to a single odd reading. An unusual reading can be genuine. The broader Rajasthan calendar from Python’s holidays package was used only for this retrospective check. A listed holiday is an imperfect proxy for business closures. Season boundaries are March 1, June 1, October 1 and December 1.

**Rain and abrupt temperature shifts stand out most.** On May 19, 2021 the six-city temperature fell 5.83 °C over two days and precipitation averaged 20.95 mm. The forecast overshot by 4,915 MW. Two days later the rule copied that low peak as temperature rebounded 7.28 °C and undershot by 3,264 MW. One short episode can therefore produce several large errors. July 1, 2022 also combined cooling, rain and a 4,227 MW overprediction. The holiday and season-boundary counts give little evidence of a consistent explanation. These are associations and several dates belong to the same weather episode.

On the worst 20 matched days persistence averaged 2,583 MW of error versus 2,261 MW for Linear Regression. Across the remaining 608, the corresponding figures were 523 and 542 MW. Selecting the worst persistence days naturally favors alternatives, so the independent daily-change grouping above is more useful for comparing performance.

## Should the model predict a change?

Persistence assumes zero change. A correction model learns **target peak minus D−2 peak**, then adds its predicted change back to D−2. For example, a forecast change of −400 MW lowers a 12,000 MW starting point to 11,600 MW. I used the same training dates, original labels, standardized inputs and matched validation dates for both formulations.

| Training target | MAE (MW) | RMSE (MW) |
|---|---:|---:|
| Linear, absolute peak | 596.42 | 797.84 |
| Linear, change | 596.42 | 797.84 |
| Ridge, absolute peak | 596.76 | 798.16 |
| Ridge, change | 596.36 | 797.77 |

Ordinary linear regression already includes D−2. Subtracting it from the label and adding it back simply shifts its coefficient by one in original units. Ridge’s penalty changes slightly because a small correction favors staying close to persistence. Its 0.40 MW gain was small and both versions trailed persistence on MAE. Whether a nonlinear model benefits from learning changes remains an open question.

## Does temperature change carry more information?

**Retrospective analysis only.** All temperature experiments below use target-day realised weather. The response is the change from D−2 to D, matching the forecast horizon. On 628 shared validation days, its correlation with target-day mean temperature was **0.055**, versus **0.425** with the two-day temperature change. The same pattern held for consecutive-day changes on 619 matched days with yesterday’s measurement (0.028 versus 0.366).

I fitted simple linear corrections on training data only and added them to D−2. The controls are the same eight calendar and load inputs as before. The table measures errors after converting each prediction back to MW.

| Retrospective predictor | MAE (MW) | RMSE (MW) |
|---|---:|---:|
| Temperature level alone | 588.09 | 823.75 |
| Two-day temperature change alone | 556.85 | 756.72 |
| Calendar and load controls alone | 596.42 | 797.84 |
| Controls plus temperature level | 591.12 | 788.06 |
| Controls plus temperature change | 551.84 | 735.14 |

With the same controls, changing the temperature input from level to change reduced MAE by **39.28 MW**. This supports investigating temperature changes. Forecast errors in weather and reporting delays could reduce the benefit. These results cannot establish real-time forecasting skill.

## Reproduction and scope

Run `python scripts/05_analyze_persistence.py` using the project environment. The script reads the 2014–2022 calendar from the processed files, stops at December 31, 2022, checks archived validation results, writes the daily CSV and prints the diagnostic tables. It uses the project’s original load, QC and [weather definitions](../docs/feature_dictionary.md). The historical catalogue timing check was a separate online audit. Eight focused tests passed, including a day-by-day replay of the issuance rule.

## Recommendations for Prompt 07

1. Compare direct peak prediction with a correction to persistence using identical expanding time folds and matched dates. Keep persistence as the benchmark. Report both MAE and RMSE because they favor different models here.
2. Test a forecast temperature change measured against the latest temperature genuinely available at issuance. Compare it with forecast temperature level and precipitation. Keep realised-weather experiments separate and preserve the release time of every weather run.
3. Test whether the recent load’s deviation from its previous six-day median helps detect reversals. Track winter, monsoon, high-load and large-change errors separately. Audit reporting delays and forecast coverage, especially the days excluded by strict history windows. Use fresh independent dates to assess any changes selected from these findings.
