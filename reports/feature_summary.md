# GridMind feature summary

4,136 unique calendar days, 2013-01-01 through 2024-04-28. 3,893 supplied-peak labels and 243 missing labels. All rows are retained.

Set A contains 16 calendar and load predictors. 2,326 rows have both a label and every A predictor. Set B contains 25 retrospective weather predictors with 0 missing cells. One diagnostic column holds yesterday's full-day peak.

For target date D the forecast is issued at 18:00 Asia/Kolkata on D−1. Set A assumes the original report for D−2 is available by then. The archive has no publication timestamps. Set B describes realized weather on D. See the [feature dictionary](../docs/feature_dictionary.md) for exact windows, units, holiday coverage and feature selection.

| Field | Missing rows |
|---|---:|
| peak_load_mw | 243 |
| safe_day_of_week | 0 |
| safe_month | 0 |
| safe_day_of_year | 0 |
| safe_is_weekend | 0 |
| safe_is_fixed_national_holiday | 0 |
| safe_annual_sin | 0 |
| safe_annual_cos | 0 |
| safe_trend_days | 0 |
| safe_load_lag_2d_mw | 245 |
| safe_load_lag_7d_mw | 250 |
| safe_load_lag_14d_mw | 257 |
| safe_load_lag_28d_mw | 271 |
| safe_load_mean_7d_mw | 740 |
| safe_load_std_7d_mw | 740 |
| safe_load_mean_28d_mw | 1768 |
| safe_load_std_28d_mw | 1768 |
| diagnostic_load_lag_1d_mw | 244 |
| retro_jaipur_temp_max_c | 0 |
| retro_jaipur_temp_min_c | 0 |
| retro_jaipur_temp_mean_c | 0 |
| retro_jodhpur_temp_max_c | 0 |
| retro_jodhpur_temp_min_c | 0 |
| retro_jodhpur_temp_mean_c | 0 |
| retro_kota_temp_max_c | 0 |
| retro_kota_temp_min_c | 0 |
| retro_kota_temp_mean_c | 0 |
| retro_bikaner_temp_max_c | 0 |
| retro_bikaner_temp_min_c | 0 |
| retro_bikaner_temp_mean_c | 0 |
| retro_udaipur_temp_max_c | 0 |
| retro_udaipur_temp_min_c | 0 |
| retro_udaipur_temp_mean_c | 0 |
| retro_ajmer_temp_max_c | 0 |
| retro_ajmer_temp_min_c | 0 |
| retro_ajmer_temp_mean_c | 0 |
| retro_six_city_temp_mean_c | 0 |
| retro_six_city_temp_max_c | 0 |
| retro_six_city_relative_humidity_mean_pct | 0 |
| retro_six_city_precipitation_sum_mm | 0 |
| retro_cooling_degree_days_25c | 0 |
| retro_cooling_degree_days_30c | 0 |
| retro_cooling_degree_days_35c | 0 |
