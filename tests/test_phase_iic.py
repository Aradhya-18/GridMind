"""Synthetic development-only tests for the Phase II-C learners."""
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits

import phase_ii
from phase_iic import candidates, gam


def test_additive_effects():
    x = pd.DataFrame({"lag2": np.arange(50.), "weekend": np.arange(50) % 2})
    model = gam(x.columns).fit(x, x.lag2**2 + 3*x.weekend)
    pairs = pd.DataFrame({"lag2": [10, 10, 30, 30], "weekend": [0, 1, 0, 1]})
    y = model.predict(pairs)
    np.testing.assert_allclose(y[1]-y[0], y[3]-y[2])
    assert np.isfinite(y).all()


def test_new_estimators_ignore_future_and_handle_missing_features():
    dates = pd.date_range("2014-01-01", "2022-12-31")
    raw = pd.Series(11000 + 300*np.sin(np.arange(len(dates))/7), index=dates)
    raw.iloc[100] = np.nan
    point, variants = phase_ii.feature_sets(raw)
    features = variants["Extended"]
    train, days = phase_ii.split(raw-point, 2018)
    raw.loc["2017-12-31":] = 90000
    _, future = phase_ii.feature_sets(raw)
    changed = future["Extended"]
    pd.testing.assert_frame_equal(features.loc[:days[0]], changed.loc[:days[0]])
    with threadpool_limits(limits=2):
        for model in candidates(features.columns).values():
            pipe = make_pipeline(SimpleImputer(strategy="median").set_output(transform="pandas"), model)
            pipe.fit(features.loc[train.index], train)
            test = features.loc[days[:3]].copy()
            test.iloc[1, 5:] = np.nan
            result = pipe.predict(test)
            assert result.shape == (3,) and np.isfinite(result).all()
            np.testing.assert_allclose(result[0], pipe.predict(changed.loc[days[:1]])[0])
