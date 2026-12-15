import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from baselines import FEATURES, development, metrics, rule_forecasts
from train import ALL_WEATHER, SCHEMAS, error_groups, expanding_folds, hinge

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"


def test_schema_and_temperature_knot():
    assert SCHEMAS["A"] == FEATURES
    assert len(SCHEMAS["B"]) == len(FEATURES) + 6
    assert all(k.startswith("jaipur_") for k in SCHEMAS["B"][len(FEATURES):])
    assert len(SCHEMAS["C"]) == len(FEATURES) + 36
    np.testing.assert_equal(hinge(np.array([15., 25., 30.])), [0, 0, 5])


def test_forward_folds():
    idx = pd.date_range("2014-01-09", "2020-12-30")
    for year, (train, val) in zip([2018, 2019, 2020], expanding_folds(idx), strict=True):
        assert idx[train].max() == pd.Timestamp(year, 1, 1) - pd.Timedelta(days=2)
        assert set(idx[val].year) == {year}
        assert train[0] == 0


def test_saved_experiments_and_scores():
    directory = ROOT / "models/traditional_ml"
    meta = json.loads((directory / "manifest.json").read_text())
    frame = development(DATA / "gridmind_dataset.csv", ["peak_load_mw", *FEATURES])
    frame = frame.join(development(DATA / "weather_combined.csv", ALL_WEATHER))
    raw = development(DATA / "electricity_clean.csv", ["peak_met_raw_mw"]).iloc[:, 0]
    val = frame.loc["2021":"2022"].dropna(subset=["peak_load_mw", *FEATURES])
    shared = rule_forecasts(raw).loc[val.index].dropna().index
    assert shared.strftime("%Y-%m-%d").tolist() == meta["validation_dates"]
    assert len(shared) == 628
    assert max(meta["training_dates"]) <= "2020-12-30"
    assert len(meta["candidates"]) == 10
    expected = pd.read_csv(ROOT / "reports/ml_validation_results.csv").set_index(["experiment", "model", "subset"])
    importance = pd.read_csv(ROOT / "reports/feature_importance.csv")
    groups = error_groups(val.peak_load_mw, meta["high_load_threshold_mw"])
    assert np.all(sum(groups[k].astype(int) for k in list(groups)[1:5]) == 1)
    assert meta["high_load_threshold_mw"] == pytest.approx(raw.loc[meta["training_dates"]].quantile(.9))
    for run in meta["candidates"]:
        exp, name = run["experiment"], run["model"]
        cols = run["features"]
        model = joblib.load(directory / run["artifact"])
        assert list(model.feature_names_in_) == cols
        predictions = model.predict(val[cols])
        for key, mask in groups.items():
            row = expected.loc[(exp, name, key)]
            for metric, value in metrics(val.peak_load_mw[mask], predictions[mask]).items():
                assert row[metric] == pytest.approx(value)
        subset = importance[(importance.experiment == exp) & (importance.model == name)]
        assert set(subset.feature) == set(cols)
        assert np.isfinite(subset.mae_increase_mw).all()
