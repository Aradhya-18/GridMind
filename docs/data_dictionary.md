# Rajasthan daily electricity data

One row in `data/processed/electricity_clean.csv` represents one calendar date in Rajasthan. Electricity comes from the **Rajasthan** column of five separate tables in [Hunt and Bloomfield's Zenodo release, version 1.0](https://zenodo.org/records/14983362). The supplied file named Rajasthan.csv contains daily weather summaries. Electricity and weather have different start and end dates.

| Clean field | Type and unit | Source and meaning |
|---|---|---|
| date | ISO date, YYYY-MM-DD | Calendar day in the source report, including an empty row for every gap between first and last electricity dates. |
| peak_met_raw_mw | nullable decimal, MW | peak_met_MW.csv. Highest reported power supplied during the day, before publisher QC. |
| peak_met_qc_mw | nullable decimal, MW | corrected_peak_met_MW.csv. Publisher's quality-controlled supplied peak. Initial target on the day being predicted. |
| peak_unmet_raw_mw | nullable decimal, MW | peak_unmet_MW.csv. Largest reported power shortfall during the day. The release lists only the original series. |
| energy_met_raw_mu | nullable decimal, MU | daily_energy_met_MU.csv. Total electrical energy supplied over the day. |
| energy_met_qc_mu | nullable decimal, MU | corrected_daily_energy_met_MU.csv. Publisher's corrected daily energy. |

**MW measures power**, the rate at which energy is delivered. **MWh measures energy**. Delivering 100 MW steadily for two hours delivers 200 MWh. One Indian electricity unit is one kilowatt-hour, so **1 MU** (a million units) equals 1,000,000 kWh, or **1,000 MWh**. For example, 175.6 MU in 24 hours corresponds to average power of about 7,317 MW. The peak can be higher because power varies during the day.

A zero unmet peak means the report recorded no shortfall. Demand includes power customers wanted but could not receive, and reported shortfalls may miss suppressed demand. At a given instant, supplied power plus an accurately measured shortfall gives demand at that instant. The largest supplied power and the largest shortfall can occur at different times. Adding their daily maxima cannot establish the actual peak demand.

An empty numeric cell means no usable value for that field and day. Original and QC values remain separate. See the [audit](../reports/electricity_data_audit.md) for conflict handling, the limits of using revised data for forecasting and the weather schema.

In the summary, source counts include repeated reports. Daily counts include calendar gaps. Minimum, median (middle reading) and maximum use available values only. In the record log, each entry identifies a day, field and reason. For repeated reports, source_stem identifies the CSV and csv_line counts the header as line 1. For publisher corrections, value holds the published replacement and the raw field for the same date holds the original. A day can have several entries.
