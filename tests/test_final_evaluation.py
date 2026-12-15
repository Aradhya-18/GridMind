import numpy as np
import pandas as pd
import pytest

from baselines import persistence_from_history


def test_persistence_pipeline_access_at_issue():
    history = pd.DataFrame({"peak_met_raw_mw": [20, np.nan, 50, 80, 100]},
                           index=pd.date_range("2022-12-29", periods=5))
    np.testing.assert_allclose(persistence_from_history(history), [np.nan, np.nan, 20, 20, 50],
                               equal_nan=True)
    with pytest.raises(ValueError):
        persistence_from_history(history.drop(history.index[1]))
