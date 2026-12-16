"""Fixed Phase II-C residual learners. All inputs are numeric, in calendar order."""
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer


def gam(columns):
    linear = {"weekend", "holiday", "age"}
    curves = [name for name in columns if name not in linear]
    splines = SplineTransformer(n_knots=5, degree=3, knots="uniform",
                                extrapolation="constant", include_bias=False)
    design = ColumnTransformer([("curves", splines, curves)], remainder="passthrough")
    return make_pipeline(design, Ridge(alpha=1.0))


def candidates(columns):
    return {
        "CatBoost": CatBoostRegressor(iterations=80, depth=4, learning_rate=.06, random_seed=42,
                                      loss_function="RMSE", has_time=True, thread_count=2,
                                      verbose=False, allow_writing_files=False),
        "LightGBM": LGBMRegressor(n_estimators=80, learning_rate=.06, random_state=42,
                                  objective="regression", num_leaves=15, max_depth=4,
                                  min_child_samples=20, n_jobs=2, verbosity=-1,
                                  deterministic=True, force_col_wise=True),
        "GAM": gam(columns),
        "HistGradientBoosting": HistGradientBoostingRegressor(
            max_iter=80, learning_rate=.06, random_state=42, loss="squared_error",
            max_leaf_nodes=15, max_depth=4, min_samples_leaf=20, early_stopping=False),
    }
