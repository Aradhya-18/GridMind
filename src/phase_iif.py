"""Temperature corrections for the frozen Phase II-E equal ensemble."""
from datetime import timedelta
import json

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from forecast_weather import CITIES, PREVIOUS, daily_means, eligible_temperature

FIELD = "temperature_2m_previous_day2"


def archived_temperatures(folder):
    columns = {}
    for city, coordinates in CITIES.items():
        path = folder / f"coverage_{city}_2021_2022.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        p = record["params"]
        if (record["endpoint"] != PREVIOUS or p["models"] != "gfs_seamless"
                or (p["latitude"], p["longitude"]) != coordinates or p["hourly"] != FIELD
                or p["start_date"] != "2020-12-31" or p["end_date"] != "2022-12-31"):
            raise ValueError(f"Unexpected archive for {city}")
        columns[city] = daily_means(record, FIELD).loc["2021":"2022"]
    return pd.DataFrame(columns).reindex(pd.date_range("2021-01-01", "2022-12-31"))


def features(temperatures):
    if not temperatures.index.equals(pd.date_range(temperatures.index.min(), temperatures.index.max())):
        raise ValueError("Require a complete daily calendar")
    cities = temperatures[list(CITIES)].replace([np.inf, -np.inf], np.nan)
    mean = cities.mean(axis=1, skipna=False)
    hot = (mean-25).clip(lower=0)
    return pd.DataFrame(dict(mean_c=mean, above25_c=hot, change_c=mean.diff(2),
                             hot_change_c=hot.diff(2)))


def verified_features(day, records):
    """Use only dated, pre-cutoff named snapshots. No archive or ERA5 fallback."""
    rows = {}
    for target in (day-timedelta(days=2), day):
        group = records.get(target, {})
        if set(group) != set(CITIES):
            raise ValueError("Need six city snapshots")
        values = {city: eligible_temperature(group[city], city, target) for city in CITIES}
        if len({rec["params"]["run"] for rec in group.values()}) != 1:
            raise ValueError("Require the same run across cities")
        rows[pd.Timestamp(target)] = values
    return features(pd.DataFrame.from_dict(rows, orient="index").asfreq("D")).iloc[[-1]]


def replay(base, raw, era, archive):
    """No quality-controlled labels enter model fitting or the weather inputs."""
    if not base.index.equals(pd.date_range("2018-01-01", "2022-12-31")):
        raise ValueError("Unexpected Phase II-E dates")
    errors = raw.reindex(base.index) - base
    history = features(era).reindex(base.index)
    proxy = features(archive).reindex(base.index)
    result, audit = [], []
    for year in range(2019, 2023):
        cutoff = pd.Timestamp(year-1, 12, 30)
        train = history.loc[:cutoff].dropna().index.intersection(errors.dropna().index)
        fit = make_pipeline(StandardScaler(), Ridge(alpha=1.))
        fit.fit(history.loc[train], errors.loc[train])
        frame = base.loc[str(year)].to_frame("Equal")
        frame["Bias control"] = frame.Equal + errors.loc[train].mean()
        for name, matrix in [("ERA5 retrospective", history), ("GFS unverified", proxy)]:
            valid = matrix.loc[frame.index].dropna()
            frame[name] = np.nan
            if len(valid):
                frame.loc[valid.index, name] = frame.Equal.loc[valid.index] + fit.predict(valid)
        result.append(frame)
        audit.append(dict(year=year, train_n=len(train), first_label=train.min(), last_label=train.max(),
                          cutoff=cutoff, mean_error_mw=errors.loc[train].mean()))
    return pd.concat(result), pd.DataFrame(audit)
