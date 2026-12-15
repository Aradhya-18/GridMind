# Rajasthan daily weather audit

4,136 local calendar days from 2013-01-01 through 2024-04-28, inclusive. Six locations, 36 weather columns and 0 missing cells.

Source: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), ECMWF ERA5 reanalysis, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). ERA5 combines observations with a weather model to estimate conditions on a grid. Each CSV preserves the API's selected grid coordinates and local timezone (Asia/Kolkata). The combined file aligns the daily values by date and labels columns by city. Dates with missing electricity targets are included. Missing weather values stay blank.

All six variables are daily API aggregates. Temperatures and humidity are at 2 m. Temperature is in degrees Celsius, humidity is a percentage, precipitation is daily depth in mm, and shortwave radiation is daily solar energy in megajoules per square metre. For a next-day forecast, use forecasts issued by the prediction cutoff. Tomorrow's archive values describe weather realized afterward.

## Coverage by city and variable

| Column | Available days | Missing days |
|---|---:|---:|
| jaipur_temp_max_c | 4136 | 0 |
| jaipur_temp_min_c | 4136 | 0 |
| jaipur_temp_mean_c | 4136 | 0 |
| jaipur_relative_humidity_mean_pct | 4136 | 0 |
| jaipur_precipitation_sum_mm | 4136 | 0 |
| jaipur_shortwave_radiation_sum_mj_m2 | 4136 | 0 |
| jodhpur_temp_max_c | 4136 | 0 |
| jodhpur_temp_min_c | 4136 | 0 |
| jodhpur_temp_mean_c | 4136 | 0 |
| jodhpur_relative_humidity_mean_pct | 4136 | 0 |
| jodhpur_precipitation_sum_mm | 4136 | 0 |
| jodhpur_shortwave_radiation_sum_mj_m2 | 4136 | 0 |
| kota_temp_max_c | 4136 | 0 |
| kota_temp_min_c | 4136 | 0 |
| kota_temp_mean_c | 4136 | 0 |
| kota_relative_humidity_mean_pct | 4136 | 0 |
| kota_precipitation_sum_mm | 4136 | 0 |
| kota_shortwave_radiation_sum_mj_m2 | 4136 | 0 |
| bikaner_temp_max_c | 4136 | 0 |
| bikaner_temp_min_c | 4136 | 0 |
| bikaner_temp_mean_c | 4136 | 0 |
| bikaner_relative_humidity_mean_pct | 4136 | 0 |
| bikaner_precipitation_sum_mm | 4136 | 0 |
| bikaner_shortwave_radiation_sum_mj_m2 | 4136 | 0 |
| udaipur_temp_max_c | 4136 | 0 |
| udaipur_temp_min_c | 4136 | 0 |
| udaipur_temp_mean_c | 4136 | 0 |
| udaipur_relative_humidity_mean_pct | 4136 | 0 |
| udaipur_precipitation_sum_mm | 4136 | 0 |
| udaipur_shortwave_radiation_sum_mj_m2 | 4136 | 0 |
| ajmer_temp_max_c | 4136 | 0 |
| ajmer_temp_min_c | 4136 | 0 |
| ajmer_temp_mean_c | 4136 | 0 |
| ajmer_relative_humidity_mean_pct | 4136 | 0 |
| ajmer_precipitation_sum_mm | 4136 | 0 |
| ajmer_shortwave_radiation_sum_mj_m2 | 4136 | 0 |

## Source variables and browser downloads

- `temperature_2m_max` (°C) becomes `<city>_temp_max_c`.
- `temperature_2m_min` (°C) becomes `<city>_temp_min_c`.
- `temperature_2m_mean` (°C) becomes `<city>_temp_mean_c`.
- `relative_humidity_2m_mean` (%) becomes `<city>_relative_humidity_mean_pct`.
- `precipitation_sum` (mm) becomes `<city>_precipitation_sum_mm`.
- `shortwave_radiation_sum` (MJ/m²) becomes `<city>_shortwave_radiation_sum_mj_m2`.

- [Jaipur](https://archive-api.open-meteo.com/v1/archive?latitude=26.9124&longitude=75.7873&start_date=2013-01-01&end_date=2024-04-28&timezone=Asia%2FKolkata&models=era5&daily=temperature_2m_max%2Ctemperature_2m_min%2Ctemperature_2m_mean%2Crelative_humidity_2m_mean%2Cprecipitation_sum%2Cshortwave_radiation_sum&format=csv), requested at (26.9124, 75.7873).
- [Jodhpur](https://archive-api.open-meteo.com/v1/archive?latitude=26.2389&longitude=73.0243&start_date=2013-01-01&end_date=2024-04-28&timezone=Asia%2FKolkata&models=era5&daily=temperature_2m_max%2Ctemperature_2m_min%2Ctemperature_2m_mean%2Crelative_humidity_2m_mean%2Cprecipitation_sum%2Cshortwave_radiation_sum&format=csv), requested at (26.2389, 73.0243).
- [Kota](https://archive-api.open-meteo.com/v1/archive?latitude=25.2138&longitude=75.8648&start_date=2013-01-01&end_date=2024-04-28&timezone=Asia%2FKolkata&models=era5&daily=temperature_2m_max%2Ctemperature_2m_min%2Ctemperature_2m_mean%2Crelative_humidity_2m_mean%2Cprecipitation_sum%2Cshortwave_radiation_sum&format=csv), requested at (25.2138, 75.8648).
- [Bikaner](https://archive-api.open-meteo.com/v1/archive?latitude=28.0229&longitude=73.3119&start_date=2013-01-01&end_date=2024-04-28&timezone=Asia%2FKolkata&models=era5&daily=temperature_2m_max%2Ctemperature_2m_min%2Ctemperature_2m_mean%2Crelative_humidity_2m_mean%2Cprecipitation_sum%2Cshortwave_radiation_sum&format=csv), requested at (28.0229, 73.3119).
- [Udaipur](https://archive-api.open-meteo.com/v1/archive?latitude=24.5854&longitude=73.7125&start_date=2013-01-01&end_date=2024-04-28&timezone=Asia%2FKolkata&models=era5&daily=temperature_2m_max%2Ctemperature_2m_min%2Ctemperature_2m_mean%2Crelative_humidity_2m_mean%2Cprecipitation_sum%2Cshortwave_radiation_sum&format=csv), requested at (24.5854, 73.7125).
- [Ajmer](https://archive-api.open-meteo.com/v1/archive?latitude=26.4499&longitude=74.6399&start_date=2013-01-01&end_date=2024-04-28&timezone=Asia%2FKolkata&models=era5&daily=temperature_2m_max%2Ctemperature_2m_min%2Ctemperature_2m_mean%2Crelative_humidity_2m_mean%2Cprecipitation_sum%2Cshortwave_radiation_sum&format=csv), requested at (26.4499, 74.6399).

Run the collector with `--urls` for the matching local filenames.
