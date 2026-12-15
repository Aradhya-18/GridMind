# Final evaluation of Rajasthan daily peak load met

The frozen comparison covers 2023-01-01 through 2024-04-28. Of 484 calendar days, 483 had measured QC peaks and 476 qualified for all four operational models. Missing original reports can remove a day from the shared comparison even when its target was measured. The 2024 sample ends in April.

## Day-ahead results on matched dates

| model | n | mae_mw | rmse_mw | mape_pct | bias_mw | improvement_pct |
| --- | --- | --- | --- | --- | --- | --- |
| Persistence | 476 | 655.31 | 1,015.59 | 4.84 | -12.89 | 0.00 |
| Seasonal naive | 476 | 1,179.41 | 1,636.62 | 8.76 | 6.91 | -79.98 |
| Linear Regression | 476 | 640.69 | 954.26 | 4.69 | -87.52 | 2.23 |
| Random Forest | 476 | 804.60 | 1,125.09 | 5.71 | -174.75 | -22.78 |

MAE measures the average size of a miss. RMSE gives larger misses more weight. MAPE expresses the daily miss as a percentage of the measured peak. Positive bias means overprediction. Positive improvement means a reduction in MAE relative to persistence. Original D−2 reporting latency is assumed because historical receipt and revision times are unavailable.

![Operational MAE](figures/final_operational_mae.png)

## Season, extreme heat and unusually high load

The table gives MAE in MW. High load starts at 13,784.00 MW, the 90th percentile of the 2,644 original refit labels. Extreme heat starts at 35.44 °C, the 95th percentile of the six-city development daily mean. A growing load can exceed the historical threshold frequently. Subgroup counts overlap. Full metrics by group appear in [the score table](final_model_comparison.csv).

| group | n | Linear Regression | Persistence | Random Forest | Seasonal naive |
| --- | --- | --- | --- | --- | --- |
| extreme_heat | 3 | 415.07 | 279.33 | 363.94 | 1,225.67 |
| high_load | 306 | 549.29 | 528.91 | 761.76 | 957.93 |
| monsoon_JJAS | 122 | 884.04 | 936.85 | 929.83 | 1,721.84 |
| post_monsoon_ON | 61 | 453.05 | 481.69 | 564.94 | 912.90 |
| pre_monsoon_MAM | 143 | 653.27 | 684.90 | 690.96 | 1,279.50 |
| winter_DJF | 150 | 507.07 | 468.72 | 908.54 | 751.21 |

![Mean signed persistence error by month](figures/final_monthly_bias.png)

## Weather experiments

The frozen operational Jaipur challenger had zero eligible archived GFS forecasts for this test period under its receipt-time rule. Its load forecast accuracy is unknown. The separate Jaipur regression below uses realised temperature from the target day. Its score measures a retrospective comparison on matched dates.

| model | n | mae_mw | rmse_mw | mape_pct | bias_mw | improvement_pct |
| --- | --- | --- | --- | --- | --- | --- |
| Jaipur realised temperature | 476 | 647.24 | 905.05 | 4.63 | -224.98 | 1.23 |

## Ten largest misses by the preselected persistence model

| date | peak_load_mw | Persistence | signed_error_mw |
| --- | --- | --- | --- |
| 2024-02-06 | 16,736.00 | 7,976.00 | -8,760.00 |
| 2023-06-18 | 9,311.00 | 14,445.00 | 5,134.00 |
| 2023-05-26 | 10,327.00 | 14,910.00 | 4,583.00 |
| 2023-05-25 | 11,928.00 | 16,355.00 | 4,427.00 |
| 2023-01-30 | 12,671.00 | 16,910.00 | 4,239.00 |
| 2023-09-17 | 10,600.00 | 14,371.00 | 3,771.00 |
| 2023-06-17 | 12,474.00 | 15,444.00 | 2,970.00 |
| 2024-03-02 | 13,859.00 | 16,813.00 | 2,954.00 |
| 2023-06-06 | 13,167.00 | 10,292.00 | -2,875.00 |
| 2023-06-26 | 12,113.00 | 14,733.00 | 2,620.00 |

The [protocol](../docs/evaluation_protocol.md) fixes all choices. Further improvements require new independent data.
