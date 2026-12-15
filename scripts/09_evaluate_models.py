"""Run the frozen final protocol from the project root with the project interpreter."""

import hashlib
import json
from pathlib import Path
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, metrics, persistence_from_history, rule_forecasts
from train import error_groups

DATA = ROOT / "data/processed"
REPORT = ROOT / "reports"
MODELS = ROOT / "models"
OPS = ["Persistence", "Seasonal naive", "Linear Regression", "Random Forest"]
RETRO = "Jaipur realised temperature"
HEAT = "retro_six_city_temp_mean_c"
TARGET = "peak_load_mw"


def read_daily(name, fields):
    data = pd.read_csv(DATA / name, usecols=["date", *fields], parse_dates=["date"]).set_index("date")
    if not data.index.equals(pd.date_range(data.index.min(), data.index.max())):
        raise ValueError(f"Expected one consecutive row per day in {name}")
    return data


def table(frame):
    rows = [frame.columns, ["---"] * len(frame.columns), *frame.itertuples(index=False, name=None)]
    return "\n".join("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v)
                                       for v in row) + " |" for row in rows)


def run():
    daily = read_daily("gridmind_dataset.csv", [TARGET, *FEATURES, HEAT, "retro_jaipur_temp_mean_c"])
    daily = daily.rename(columns={"retro_jaipur_temp_mean_c": "jaipur_temp_mean_c"})
    history = read_daily("electricity_clean.csv", ["peak_met_raw_mw"])
    if not history.index.equals(daily.index):
        raise ValueError("Mismatched electricity calendars")
    raw = history.peak_met_raw_mw
    rules = rule_forecasts(raw)
    for field, expected in [(FEATURES[-3], raw.shift(2)), (FEATURES[-2], rules["Seasonal naive"]),
                            (FEATURES[-1], rules["Moving average"])]:
        np.testing.assert_allclose(daily[field], expected, equal_nan=True)
    train = daily.loc["2014-01-09":"2022-12-30"].dropna(subset=FEATURES)
    train = train.loc[raw.loc[train.index].notna()]
    labels = raw.loc[train.index]
    high = labels.quantile(.90)
    heat = daily.loc["2014":"2022", HEAT].quantile(.95)
    test = daily.loc["2023":"2024-04-28"]
    eligible = test.dropna(subset=FEATURES)
    pred = test[[TARGET]].join(rules[["Seasonal naive"]])
    pipeline = make_pipeline(FunctionTransformer(persistence_from_history))
    pipeline.fit(history.loc[:"2022-12-30"])
    artifact = MODELS / "final_persistence.joblib"
    joblib.dump(pipeline, artifact)
    pred["Persistence"] = joblib.load(artifact).transform(history)
    configs = [
        ("Linear Regression", make_pipeline(StandardScaler(), LinearRegression()), FEATURES),
        ("Random Forest", clone(joblib.load(MODELS / "traditional_ml/A_random_forest.joblib")), FEATURES),
        (RETRO, clone(joblib.load(MODELS / "traditional_ml/B_piecewise_linear.joblib")),
         FEATURES + ["jaipur_temp_mean_c"]),
    ]
    for name, model, fields in configs:
        model.fit(train[fields], labels)
        pred.loc[eligible.index, name] = model.predict(eligible[fields])
    pred["matched"] = pred[OPS].notna().all(axis=1) & pred[TARGET].gt(0)
    pred["extreme_heat"] = test[HEAT].ge(heat)
    pred["high_load"] = pred[TARGET].ge(high).where(pred[TARGET].notna())
    pred["operational_weather_mw"] = np.nan
    pred.to_csv(REPORT / "test_predictions.csv")
    common = pred.loc[pred.matched]
    rows = []
    groups = error_groups(common[TARGET], high)
    groups["extreme_heat"] = common.extreme_heat
    for group, mask in groups.items():
        sample = common.loc[mask]
        for name in [*OPS, RETRO]:
            subset = sample.dropna(subset=[name])
            result = dict(n=0, mae_mw=np.nan, rmse_mw=np.nan, mape_pct=np.nan, bias_mw=np.nan)
            gain = np.nan
            if len(subset):
                result = metrics(subset[TARGET], subset[name])
                reference = metrics(subset[TARGET], subset.Persistence)["mae_mw"]
                gain = 100 * (1 - result["mae_mw"] / reference) if reference else np.nan
            rows.append(dict(group=group, model=name, mode="retrospective" if name == RETRO else "operational",
                             **result, improvement_pct=gain))
    rows.append(dict(group="all", model="Archived Jaipur forecast", mode="operational weather", n=0))
    scores = pd.DataFrame(rows)
    scores.to_csv(REPORT / "final_model_comparison.csv", index=False)
    digest = hashlib.sha256((ROOT / "docs/evaluation_protocol.md").read_bytes()).hexdigest()
    meta = dict(model="Persistence", selection="Lowest pooled 2021-2022 validation MAE",
                issue="18:00 Asia/Kolkata on D-1", latency="Assume D-2 complete and published",
                method="transform", input="Date-indexed continuous daily peak_met_raw_mw in MW, including target date row",
                output="Latest available original peak on or before D-2 in MW", fitted_parameters=0,
                protocol_sha256=digest, refit_label_cutoff="2022-12-30", refit_days=len(train))
    (MODELS / "final_persistence.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    errors = common.Persistence - common[TARGET]
    largest = common.loc[errors.abs().nlargest(10).index, [TARGET, "Persistence"]].copy()
    largest["signed_error_mw"] = errors
    overall = scores[scores.group == "all"].drop(columns=["group"])
    operational = overall[overall["mode"] == "operational"]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.barh(operational.model, operational.mae_mw, color="#216785")
    ax.set_xlabel("Mean absolute error (MW), matched dates")
    fig.tight_layout()
    fig.savefig(REPORT / "figures/final_operational_mae.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 3.5))
    monthly = errors.resample("MS").mean()
    ax.bar(monthly.index, monthly, width=20, color="#216785")
    ax.axhline(0, color="black", linewidth=.7)
    ax.set_ylabel("Persistence bias (MW)")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(REPORT / "figures/final_monthly_bias.png", dpi=150)
    plt.close(fig)
    sub = scores[(scores.group != "all") & (scores["mode"] == "operational")]
    subgroup = sub.pivot(index=["group","n"], columns="model", values="mae_mw").reset_index()
    report = f"""# Final evaluation of Rajasthan daily peak load met

The frozen comparison covers {test.index.min():%Y-%m-%d} through {test.index.max():%Y-%m-%d}. Of {len(test)} calendar days, {test[TARGET].notna().sum()} had measured QC peaks and {len(common)} qualified for all four operational models. Missing original reports can remove a day from the shared comparison even when its target was measured. The 2024 sample ends in April.

## Day-ahead results on matched dates

{table(operational.drop(columns="mode"))}

MAE measures the average size of a miss. RMSE gives larger misses more weight. MAPE expresses the daily miss as a percentage of the measured peak. Positive bias means overprediction. Positive improvement means a reduction in MAE relative to persistence. Original D−2 reporting latency is assumed because historical receipt and revision times are unavailable.

![Operational MAE](figures/final_operational_mae.png)

## Season, extreme heat and unusually high load

The table gives MAE in MW. High load starts at {high:,.2f} MW, the 90th percentile of the {len(labels):,} original refit labels. Extreme heat starts at {heat:.2f} °C, the 95th percentile of the six-city development daily mean. A growing load can exceed the historical threshold frequently. Subgroup counts overlap. Full metrics by group appear in [the score table](final_model_comparison.csv).

{table(subgroup)}

![Mean signed persistence error by month](figures/final_monthly_bias.png)

## Weather experiments

The frozen operational Jaipur challenger had zero eligible archived GFS forecasts for this test period under its receipt-time rule. Its load forecast accuracy is unknown. The separate Jaipur regression below uses realised temperature from the target day. Its score measures a retrospective comparison on matched dates.

{table(overall[overall["mode"] == "retrospective"].drop(columns="mode"))}

## Ten largest misses by the preselected persistence model

{table(largest.rename_axis("date").set_axis(largest.index.strftime("%Y-%m-%d")).rename_axis("date").reset_index())}

The [protocol](../docs/evaluation_protocol.md) fixes all choices. Further improvements require new independent data.
"""
    (REPORT / "final_evaluation.md").write_text(report, encoding="utf-8")
    print(overall.to_string(index=False))


if __name__ == "__main__":
    run()
