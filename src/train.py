"""Reproducible candidate definitions and calendar-based development folds."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from xgboost import XGBRegressor

from baselines import FEATURES

SEED = 42
CITIES = ("jaipur", "jodhpur", "kota", "bikaner", "udaipur", "ajmer")
WEATHER = ("temp_max_c", "temp_min_c", "temp_mean_c", "relative_humidity_mean_pct",
           "precipitation_sum_mm", "shortwave_radiation_sum_mj_m2")
ALL_WEATHER = [f"{city}_{field}" for city in CITIES for field in WEATHER]
SCHEMAS = {"A": list(FEATURES), "B": FEATURES + ALL_WEATHER[:6], "C": FEATURES + ALL_WEATHER}
MODES = {"A": "operational under D-2 latency assumption",
         "B": "retrospective Jaipur weather", "C": "retrospective six-city weather"}


def expanding_folds(index):
    for year in (2018, 2019, 2020):
        origin = pd.Timestamp(year, 1, 1)
        yield (np.flatnonzero(index <= origin - pd.Timedelta(days=2)),
               np.flatnonzero(index.year == year))


def candidates():
    common = dict(n_estimators=80, random_state=SEED)
    return [
        ("Random Forest", RandomForestRegressor(**common, min_samples_leaf=4, n_jobs=2),
         {"regressor__max_depth": [5, 10]}),
        ("Gradient Boosting", GradientBoostingRegressor(**common, learning_rate=.06),
         {"regressor__max_depth": [2, 3]}),
        ("XGBoost", XGBRegressor(**common, learning_rate=.06, n_jobs=2, tree_method="hist",
                                 objective="reg:squarederror"),
         {"regressor__max_depth": [2, 4]}),
    ]


def hinge(values):
    return np.maximum(values - 25.0, 0)


def piecewise():
    """The last coefficient measures a change of slope per degree above 25 °C."""
    temp = ["jaipur_temp_mean_c"]
    design = ColumnTransformer([
        ("controls_and_temperature", "passthrough", FEATURES + temp),
        ("above_25", FunctionTransformer(hinge), temp),
    ])
    return Pipeline([("design", design), ("median", SimpleImputer(strategy="median")),
                     ("regressor", LinearRegression())])


def tree_pipeline(estimator):
    return Pipeline([("median", SimpleImputer(strategy="median")), ("regressor", estimator)])


def error_groups(actual, threshold):
    months = actual.index.month
    return {"all": np.ones(len(actual), dtype=bool), "winter_DJF": months.isin([12, 1, 2]),
            "pre_monsoon_MAM": months.isin([3, 4, 5]), "monsoon_JJAS": months.isin([6, 7, 8, 9]),
            "post_monsoon_ON": months.isin([10, 11]), "high_load": actual >= threshold}
