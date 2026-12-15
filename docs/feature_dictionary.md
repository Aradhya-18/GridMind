# GridMind daily feature dictionary

The key `date` is the target day D on the Asia/Kolkata calendar. The builder expands the electricity date range to consecutive days before joining weather or shifting load. Blanks stay unknown, including dates with no electricity target.

**Label.** `peak_load_mw` copies `peak_met_qc_mw` for D. It is the retrospectively quality-controlled peak power supplied to Rajasthan, in megawatts. The audit found publisher corrections that used future readings. All load predictors therefore use the original reported series, `peak_met_raw_mw`.

## Set A — calendar and available load history

Select A with `df.filter(regex="^safe_")`. The working issue time is **6 PM IST on D−1**. Day D−1 still has six hours left. We assume that D−2's completed original report has arrived by issuance. Release times and historical revisions are unavailable, so this is a latency assumption for research. In deployment, check the actual publication timestamp for every input, leaving late records blank until available.

| Field after the safe_ prefix | Meaning |
|---|---|
| day_of_week, month, day_of_year | Monday = 0 through Sunday = 6, January = 1 through December = 12, and January 1 = day 1. |
| is_weekend | 1 on Saturday or Sunday, otherwise 0. |
| is_fixed_national_holiday | 1 on Republic Day (January 26), Independence Day (August 15) or Gandhi Jayanti (October 2). Zero means outside this fixed subset. State, movable and specially declared holidays require historical notification calendars. [Government holiday calendar](https://www.ursc.gov.in/holidays.jsp) |
| annual_sin, annual_cos | Coordinates on a circle representing time of year. Angle = 2π × (day of year − 1) / days in year, with 366 in leap years. December 31 and January 1 are neighbors. |
| trend_days | Whole days since the first electricity calendar date, starting at zero. |
| load_lag_{2,7,14,28}d_mw | Original daily peak exactly that many calendar days before D, in MW. |
| load_mean_{7,28}d_mw | Arithmetic mean of the last 7 or 28 complete eligible days. For 7, use D−8 through D−2 inclusive. For 28, use D−29 through D−2. Any missing day makes the result blank. |
| load_std_{7,28}d_mw | Sample standard deviation in MW over the same strict windows. It measures spread. Square each difference from the window mean, sum, divide by the number of days minus one, then take the square root. |

`diagnostic_load_lag_1d_mw` preserves the requested prior-day full load for inspection. It sits outside both feature sets because the daily peak could still change after 6 PM. Keep the date, label and diagnostic outside the predictor matrix.

## Set B — retrospective same-day historical weather

Select B with `df.filter(regex="^retro_")`. Each city contributes one sixth to averages: Jaipur, Jodhpur, Kota, Bikaner, Udaipur and Ajmer. Every aggregate requires all six readings. These ERA5 estimates describe D after it happened. Using them to explain historical associations is appropriate. A day-ahead weather predictor would need a forecast issued by the cutoff.

| Field after the retro_ prefix | Meaning |
|---|---|
| {city}_temp_{max,min,mean}_c | That city's daily maximum, minimum or mean air temperature, °C. |
| six_city_temp_mean_c | Arithmetic mean of the six city daily mean temperatures, °C. |
| six_city_temp_max_c | Hottest of the six city daily maxima, °C. |
| six_city_relative_humidity_mean_pct | Equal-city average of daily mean relative humidity, %. |
| six_city_precipitation_sum_mm | Equal-city average of each city's daily accumulated precipitation, mm. This uses the archive's total precipitation as the available rainfall measure. It includes any snowfall water equivalent. |
| cooling_degree_days_{25,30,35}c | For each city subtract the base temperature from its daily mean and keep the positive excess (zero if cooler). Average the six excesses. Units are °C·days for one day. Computing excess first means a cool city cannot cancel a hot city's contribution. |
