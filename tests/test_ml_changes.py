from pathlib import Path
import runpy
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from baselines import FEATURES, metrics

ROOT = Path(__file__).resolve().parents[1]
experiment = runpy.run_path(str(ROOT / "scripts/06_train_changes.py"))


def test_load_history_ends_two_days_before_target():
    raw = pd.Series(np.arange(12) * 10., index=pd.date_range("2021-03-01", periods=12))
    last = experiment["load_features"](raw).iloc[-1]
    assert last.tolist() == pytest.approx([10, 20, 10, 35])
    raw.iloc[-2:] = 9999
    pd.testing.assert_series_equal(last, experiment["load_features"](raw).iloc[-1])
    raw.iloc[-5] = np.nan
    assert pd.isna(experiment["load_features"](raw).iloc[-1].safe_trend_7d_mw_per_day)


def test_seasonal_reference_is_training_only_and_weather_is_separate():
    dates = pd.date_range("2020-01-01", "2021-01-03")
    raw = pd.Series(100., index=dates)
    frame = pd.DataFrame(1., index=dates, columns=FEATURES)
    for i, columns in enumerate(experiment["TEMPS"].values()):
        for j, column in enumerate(columns):
            frame[column] = i + j
            frame.loc["2021-01-03", column] += i + j
    first = experiment["feature_sets"](frame, raw)
    last = first["E_full"].iloc[-1]
    assert last.retro_max_c_change_2d == 2.5
    assert last.retro_min_c_change_2d == 3.5
    assert last.retro_mean_c_change_2d == 4.5
    assert last.retro_mean_anomaly_c == 4.5
    frame.loc["2021-01-02", experiment["TEMPS"]["mean"]] = -100
    second = experiment["feature_sets"](frame, raw)
    assert second["E_full"].iloc[-1].retro_mean_anomaly_c == 4.5
    for name in ["D", "E_load"]:
        assert all(col.startswith("safe_") for col in first[name])
        pd.testing.assert_frame_equal(first[name], second[name])


def test_residual_sign_and_reconstruction():
    model = Mock()
    model.predict.return_value = np.array([-30., 40.])
    train = pd.DataFrame({experiment["LAG"]: [200., 300.]})
    valid = pd.DataFrame({experiment["LAG"]: [400., 500.]}, index=[3, 5])
    result = experiment["fit_predict"](model, train, pd.Series([190., 320.]), valid, True)
    assert model.fit.call_args.args[1].tolist() == [-10, 20]
    assert result.to_dict() == {3: 370., 5: 540.}


def test_saved_event_scores_and_shared_dates():
    daily = pd.read_csv(ROOT / "data/processed/ml_change_validation.csv", index_col="date")
    scores = pd.read_csv(ROOT / "reports/ml_change_results.csv")
    assert daily.index.is_unique and daily.index.is_monotonic_increasing
    assert daily.index.min() >= "2021-01-01" and daily.index.max() <= "2022-12-31"
    assert len(daily) == 628
    assert daily.large_change.equals(daily.large_rise | daily.large_fall)
    assert daily[["large_change", "smaller_change", "change_unknown"]].sum(axis=1).eq(1).all()
    for subset, count in [("all", 628), ("extreme_heat", 26), ("high_load", 428), ("large_change", 123)]:
        data = daily if subset == "all" else daily[daily[subset]]
        selected = scores.loc[scores.subset == subset]
        assert len(data) == count and len(selected) == 21
        for row in selected.itertuples():
            column = "persistence_mw" if row.method == "rule" else (
                f"{row.experiment}_{row.model.replace(' ', '_')}_{row.method}_mw")
            for key, value in metrics(data.peak_load_mw, data[column]).items():
                assert getattr(row, key) == pytest.approx(value)
