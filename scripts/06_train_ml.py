"""Run the traditional ML comparisons on development data only."""

import json
from pathlib import Path
import sys
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GridSearchCV

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, development, metrics
from train import (ALL_WEATHER, MODES, SCHEMAS, SEED, candidates, error_groups,
                   expanding_folds, piecewise, tree_pipeline)

DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models/traditional_ml"


def run():
    start = perf_counter()
    frame = development(DATA / "gridmind_dataset.csv", ["peak_load_mw", *FEATURES])
    raw = development(DATA / "electricity_clean.csv", ["peak_met_raw_mw"]).iloc[:, 0]
    frame = frame.join(development(DATA / "weather_combined.csv", ALL_WEATHER), validate="one_to_one")
    train = frame.loc["2014-01-09":"2020-12-30"].dropna(subset=FEATURES)
    train = train.loc[raw.reindex(train.index).notna()]
    y = raw.loc[train.index]
    val = frame.loc["2021":"2022"].dropna(subset=["peak_load_mw", *FEATURES])
    actual = val.peak_load_mw
    threshold = y.quantile(.90)
    groups = error_groups(actual, threshold)
    folds = list(expanding_folds(train.index))
    scores, importance, manifest = [], [], []
    MODELS.mkdir(parents=True, exist_ok=True)

    def score(exp, name, preds, mode):
        for group, mask in groups.items():
            scores.append(dict(experiment=exp, usage=mode, model=name, subset=group,
                               **metrics(actual[mask], np.asarray(preds)[mask])))

    # On shared eligible dates D−2 always exists. Verify all four reference metrics.
    score("reference", "Persistence", val.safe_load_lag_2d_mw, MODES["A"])
    prior = pd.read_csv(REPORTS / "baseline_results.csv")
    prior = prior[(prior.period == "2021-2022") & (prior.model == "Persistence")].iloc[0]
    for key in ("n", "mae_mw", "rmse_mw", "mape_pct", "bias_mw"):
        np.testing.assert_allclose(scores[0][key], prior[key])

    for exp, fields in SCHEMAS.items():
        specs = [(name, tree_pipeline(reg), grid, fields) for name, reg, grid in candidates()]
        if exp == "B":
            specs.append(("Piecewise linear", piecewise(), {}, FEATURES + ["jaipur_temp_mean_c"]))
        for name, pipe, grid, schema in specs:
            tick = perf_counter()
            search = GridSearchCV(pipe, grid, cv=folds, scoring="neg_mean_absolute_error",
                                  n_jobs=1, refit=True, error_score="raise")
            search.fit(train[schema], y)
            fitted = search.best_estimator_
            prediction = fitted.predict(val[schema])
            score(exp, name, prediction, MODES[exp])
            perm = permutation_importance(fitted, val[schema], actual,
                                          scoring="neg_mean_absolute_error", random_state=SEED,
                                          n_repeats=5, n_jobs=1)
            for field, avg, sd in zip(schema, perm.importances_mean, perm.importances_std):
                importance.append(dict(experiment=exp, usage=MODES[exp], model=name, feature=field,
                                       mae_increase_mw=avg, repeat_sd_mw=sd, repeats=5))
            artifact = f"{exp}_{name.lower().replace(' ', '_')}.joblib"
            joblib.dump(fitted, MODELS / artifact, compress=3)
            np.testing.assert_allclose(joblib.load(MODELS / artifact).predict(val[schema]), prediction)
            params = fitted.named_steps["regressor"].get_params()
            # Optional XGBoost unset values (NaN) become JSON null.
            params = {k: None if isinstance(v, float) and not np.isfinite(v) else v for k, v in params.items()}
            info = dict(experiment=exp, usage=MODES[exp], model=name, artifact=artifact, features=schema,
                        parameters=params, grid=grid, best_settings=search.best_params_,
                        cv_mae_mw=-search.best_score_, elapsed_seconds=perf_counter()-tick)
            if name == "Piecewise linear":
                coef = fitted.named_steps["regressor"].coef_
                info.update(slope_below_25=float(coef[-2]), slope_above_25=float(coef[-2]+coef[-1]))
            manifest.append(info)
            print(f"{exp} {name}: {info['elapsed_seconds']:.1f} s", flush=True)
    (MODELS / "manifest.json").write_text(json.dumps(dict(
        training_dates=train.index.strftime("%Y-%m-%d").tolist(), train_target=raw.name,
        issue="18:00 Asia/Kolkata on D-1", validation_target=actual.name,
        validation_dates=val.index.strftime("%Y-%m-%d").tolist(), seed=SEED,
        inner_validation_years=[2018, 2019, 2020], high_load_threshold_mw=threshold,
        candidates=manifest), indent=2, allow_nan=False), encoding="utf-8")
    results = pd.DataFrame(scores)
    imp = pd.DataFrame(importance)
    results.to_csv(REPORTS / "ml_validation_results.csv", index=False)
    imp.to_csv(REPORTS / "feature_importance.csv", index=False)
    elapsed = perf_counter() - start
    write_report(results, imp, manifest, threshold, elapsed, len(train))
    print(results[results.subset == "all"].to_string(index=False))
    print(f"Runtime through artifact verification and CSV export: {elapsed:.1f} s")


def metric_table(rows):
    lines = ["| Experiment | Model | Group | Days | MAE MW | RMSE MW | MAPE % | Bias MW |",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for r in rows.itertuples():
        lines.append(f"| {r.experiment} | {r.model} | {r.subset} | {r.n} | {r.mae_mw:.1f} | "
                     f"{r.rmse_mw:.1f} | {r.mape_pct:.2f} | {r.bias_mw:+.1f} |")
    return "\n".join(lines)


def write_report(results, imp, manifest, threshold, elapsed, ntrain):
    pooled = results[results.subset == "all"]
    best = pooled[pooled.experiment != "reference"].sort_values("mae_mw").groupby("experiment").head(1)
    a = best[best.experiment == "A"].iloc[0]
    reference = pooled[pooled.experiment == "reference"].iloc[0]
    pw = next(i for i in manifest if i["model"] == "Piecewise linear")
    lines = ["# Traditional ML validation for Rajasthan", "",
             f"Set A's lowest MAE was {a.mae_mw:.1f} MW ({a.model}). Its MAE minus persistence MAE "
             f"was {a.mae_mw-reference.mae_mw:+.1f} MW. Negative differences favor the ML candidate.", "",
             "## Design", "",
             f"Training used {ntrain:,} eligible days from the baseline's 2014–2020 window, ending by December 30. "
             "Models learn the original reported peak; held-out 2021–2022 labels are the publisher's QC peak. "
             "At 6 PM IST on D−1 we assume the original D−2 report is available. Publication times are unknown. "
             "The development reader excludes 2023 onward before numeric conversion.", "",
             "A uses the eight baseline predictors. B adds Jaipur's realized daily minimum, maximum and mean temperature, "
             "relative humidity, precipitation and shortwave radiation. C adds those six measures for each of the six cities. "
             "**B and C are retrospective scientific benchmarks. Their target-day weather is available after forecast issuance.** "
             "Model comparisons use the same baseline-eligible dates. Schemas were fixed in advance. Any missing weather "
             "uses a median learned inside each training fold. No data-driven feature selection or validation-based preprocessing was used.", "",
             "Three expanding training folds predict 2018, 2019 and 2020 respectively using only earlier training rows. "
             "The last permitted training label is two calendar days before the start of each fold. "
             "Each tree family tries two depths and 80 trees per configuration. Selection minimizes the average fold MAE "
             "against original reported load. Each chosen pipeline is refitted on the full training window, then held fixed through validation.", "",
             "## How the models work", "",
             "A Random Forest trains many decision trees on resampled days and averages their predictions. "
             "Gradient Boosting builds small trees in order: each tree revises where the current prediction is too high or low. "
             "XGBoost also adds corrective trees, but penalizes complicated trees and uses grouped feature values to search for splits efficiently. "
             "Tree predictions can struggle when the validation period contains higher loads than the training period.", "",
             f"The interpretable B regression uses the eight controls, Jaipur's mean temperature T and max(T−25, 0). "
             f"Below 25 °C its slope is {pw['slope_below_25']:+.1f} MW per °C. Above 25 °C it is "
             f"{pw['slope_above_25']:+.1f} MW per °C at fixed controls. These describe associations.", "",
             "## Overall scores", "", metric_table(pooled), "",
             "MAE averages absolute misses. RMSE squares each miss before averaging and taking the square root, "
             "giving large misses extra weight. MAPE averages the absolute miss divided by that day's actual load, expressed "
             "as a percentage. Bias averages prediction minus actual; negative values mean underprediction.", "",
             "## Seasonal and high-load performance", "",
             f"High load is actual validation peak ≥ {threshold:,.1f} MW, the 90th percentile of eligible original training labels. "
             "The threshold is fixed before validation. With rising demand, more than 10% of validation days may qualify. "
             "Winter is Dec–Feb, pre-monsoon Mar–May, monsoon Jun–Sep and post-monsoon Oct–Nov. "
             "The table shows the best A model alongside persistence. The results CSV contains every candidate and group.", "",
             metric_table(results[(results.subset != "all") & ((results.experiment == "reference") |
                          ((results.experiment == "A") & (results.model == a.model)))]), "",
             "## Permutation importance", "",
             "For each fitted candidate we shuffled one validation column five times. The mean increase in MAE (MW) "
             "measures how much that model relied on the column. A negative result means shuffling improved the score. "
             "Nearby cities and load lags share information, so one feature can substitute for another. "
             "Shuffling across seasons can create unrealistic days. Importance measures model reliance and cannot establish cause. "
             "The repeat spread in the CSV describes shuffling variability, not a confidence interval.", ""]
    for r in best.sort_values("experiment").itertuples():
        top = imp[(imp.experiment == r.experiment) & (imp.model == r.model)].nlargest(3, "mae_increase_mw")
        lines.append(f"- {r.experiment} ({r.model}): " + ", ".join(
            f"{v.feature} ({v.mae_increase_mw:+.1f} MW)" for v in top.itertuples()))
    lines += ["", f"Training, tuning, validation, importance, model reload checks and CSV export took {elapsed:.1f} seconds. "
              "The models/traditional_ml manifest records exact training and validation dates, ordered inputs, "
              "parameters, seed and candidate timings. Run scripts/06_train_ml.py with the project interpreter to reproduce."]
    (REPORTS / "ml_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
