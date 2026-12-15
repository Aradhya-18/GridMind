# Rajasthan daily peak electricity load, 2014–2022

The development calendar contains 3,287 dates and 3,139 available peak-load labels. The 148 blank labels stay missing. Each mean gives equal weight to available days. Missing days can change group averages. We measure the highest **supplied power** each day in megawatts (MW). Total electricity consumed over the day would need an energy measure. All weather is same-day historical ERA5 weather. Selection by local date preceded numeric parsing. No test-period values entered the analysis.

## Growth and the recurring seasonal pattern

| Year | Measured days | Mean peak (MW) |
| --- | --- | --- |
| 2014 | 354 | 8,443 |
| 2015 | 351 | 8,797 |
| 2016 | 350 | 9,048 |
| 2017 | 335 | 9,361 |
| 2018 | 359 | 10,242 |
| 2019 | 361 | 10,732 |
| 2020 | 316 | 11,506 |
| 2021 | 352 | 12,066 |
| 2022 | 361 | 13,480 |

The annual mean rose every year in this sample, increasing by 59.7% from 2014 to 2022. The line below shows shorter seasonal swings within that upward trend.

![Monthly mean of daily peaks](figures/monthly_peak.png)

| Calendar month | Measured days | Mean peak (MW) |
| --- | --- | --- |
| 1 | 270 | 11,406 |
| 2 | 239 | 11,701 |
| 3 | 264 | 10,062 |
| 4 | 258 | 9,056 |
| 5 | 274 | 10,089 |
| 6 | 256 | 10,381 |
| 7 | 271 | 9,576 |
| 8 | 261 | 9,401 |
| 9 | 249 | 9,879 |
| 10 | 266 | 10,079 |
| 11 | 259 | 11,321 |
| 12 | 272 | 12,010 |

| Day type | Measured days | Mean peak (MW) |
| --- | --- | --- |
| Weekday | 2236 | 10,432 |
| Weekend | 903 | 10,359 |

December had the highest pooled monthly mean and April the lowest. Weekday peaks averaged 73 MW higher than weekends, under 1% of the weekday mean. These comparisons pool years with different load levels and coverage.

## Weather and daily peaks

Pearson’s correlation, r, runs from −1 to +1. Its sign gives the direction of a straight-line association and its magnitude gives the strength. A curved relationship can have a small r. Rainfall here uses daily total precipitation. Weather summaries use the six cities defined in the feature dictionary.

| Weather measure | Paired days | Pearson r |
| --- | --- | --- |
| City-average temperature (°C) | 3139 | -0.296 |
| Hottest city maximum (°C) | 3139 | -0.240 |
| Mean humidity (%) | 3139 | -0.084 |
| Mean precipitation (mm) | 3139 | -0.252 |

Cold means the coolest 5% of development weather dates (at or below 14.58 °C); hot means the warmest 5% (at or above 35.44 °C). Ties at the boundaries are included. Counts below require an available load measurement.

| Temperature group | Measured days | Mean peak (MW) |
| --- | --- | --- |
| Cold | 159 | 11,824 |
| Hot | 164 | 10,953 |
| Middle | 2816 | 10,299 |

Wetter days tended to have lower peaks. Humidity alone had a weaker straight-line association. Both measures change with season, so these comparisons cannot isolate an effect of rain or humidity. Both temperature extremes averaged above the middle group. The cold group had the highest mean even though load also rises at the hot end of the temperature graph.

![Daily peaks and two-degree averages](figures/temperature_peak.png)

## Does temperature add information after accounting for calendar and load history?

All six descriptive fits use the same 3,037 days with temperature, target and D−2 original peak available. Raw fits start with an overall mean. Adjusted fits start with separate calendar-month and weekday effects, a linear time trend and the reported peak two calendar days earlier. The straight line adds one temperature slope. The bent line allows a different slope above 25 °C, the first cooling threshold in the feature dictionary. Both slopes meet at 25 °C. Least squares chooses the lines that minimize the sum of squared differences between actual and fitted peaks.

| Controls | Baseline R² | Straight-line R² | Bent-line R² | Below 25 °C (MW/°C) | Above 25 °C (MW/°C) |
| --- | --- | --- | --- | --- | --- |
| Raw | 0.0000 | 0.0890 | 0.1474 | -248.9 | +60.0 |
| Adjusted | 0.9202 | 0.9243 | 0.9316 | -36.7 | +143.8 |

R² is the fraction of day-to-day variation around the overall mean explained on these same dates. Compare within each row to judge what temperature adds beyond its baseline. An extra slope can improve an in-sample fit even if it adds little forecasting skill. The adjusted slopes compare days with similar controls. D−2 load already carries information about recent weather.

Below 25 °C the downward slope became much shallower with controls. Above 25 °C the upward slope became steeper. The adjusted bent line added 1.13 percentage points of explained variation over calendar, trend and load history alone. Omitting each year in turn gave adjusted slopes of -44 to -32 MW/°C below 25 °C and +133 to +158 above it. This checks sensitivity to a single year. It is neither an uncertainty interval nor a forecast evaluation.

## Seasonal load before, during and after the 2020–2021 COVID period

This table compares the same calendar months in each year. January–February provides an early-year reference for the broader March–May 2020 disruption window. Monthly averages within each window are weighted by the number of observed days.

| Year | Period | Jan–Feb mean MW (days) | Mar–May mean MW (days) |
| --- | --- | --- | --- |
| 2017 | Earlier comparison | 9,686 (46) | 8,981 (79) |
| 2018 | Earlier comparison | 10,766 (59) | 9,500 (92) |
| 2019 | Earlier comparison | 11,986 (57) | 10,269 (92) |
| 2020 | COVID | 13,633 (60) | 9,813 (90) |
| 2021 | COVID | 13,623 (58) | 10,906 (87) |
| 2022 | Later comparison | 14,546 (59) | 13,501 (91) |

From 2019 to 2020 the Jan–Feb mean changed by +13.7% and the Mar–May mean by -4.4%. The spring mean recovered above its 2019 value in 2021. The evidence points to a temporary spring departure from the rising annual pattern. It cannot establish a permanent structural break or attribute the change to COVID restrictions. Weather, supply constraints, economic activity and reporting coverage could all affect the comparison.

## Limits for the next stage

Nearby days share weather and load conditions. Treating each as an independent experiment could overstate confidence. These comparisons describe associations. The QC target includes retrospective edits, and D−2 reporting availability is assumed. For later forecast comparisons, move forward through time inside development, use only weather forecasts available by the 6 PM issue time, and report error separately on revised dates. Keep the reserved period sealed during hypothesis testing and selection.

## Three hypotheses to test

1. **Hot-weather curvature.** Above 25 °C, an extra degree is associated with a steeper rise in peak load than below it. Test whether a bent temperature term using archived day-ahead weather forecasts reduces mean absolute prediction error in later development blocks versus a straight term with identical controls.
2. **Winter seasonality.** December–February peaks have a recurring seasonal component beyond long-term growth. Test whether adding calendar-month effects to trend and D−2 load reduces winter prediction error across successive development years.
3. **Spring 2020 disruption.** March–May 2020 supplied peaks were unusually low even after accounting for season, trend and weather. Fit a descriptive baseline using pre-2020 development data and compare its spring 2020 errors with errors in other spring windows. A departure would warrant investigation of reporting and supply changes as well as pandemic-related activity.
