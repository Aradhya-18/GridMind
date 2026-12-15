"""Train through 2020, then issue daily rolling-origin forecasts in 2021–22."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from baselines import FEATURES, development, fit_regressions, metrics, rule_forecasts

DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
START = pd.Timestamp("2021-01-01")


def evaluate(frame, raw):
    rules = rule_forecasts(raw)
    # First eligible training row needs D−8 history within the training calendar.
    x = frame[FEATURES].loc["2014-01-09":START - pd.Timedelta(days=2)]
    x = x.loc[x.notna().all(axis=1) & raw.reindex(x.index).notna()]
    models = fit_regressions(x, raw.loc[x.index])
    predictions = []
    for day, features in frame.loc[START:, FEATURES].iterrows():
        row = rules.loc[day].to_dict()
        if features.notna().all():
            inputs = features.to_frame().T
            for name, model in models.items():
                row[name] = model.predict(inputs)[0]
        predictions.append(row)
    predicted = pd.DataFrame(predictions, index=frame.loc[START:].index)
    predicted["actual"] = frame["peak_load_mw"]
    matched = predicted.dropna()
    results = []
    for period, group in [("2021-2022", matched), *matched.groupby(matched.index.year)]:
        for name in [*rules, *models]:
            results.append(dict(period=str(period), model=name, **metrics(group.actual, group[name])))
    return pd.DataFrame(results), models, len(x)


def main():
    frame = development(DATA / "gridmind_dataset.csv", ["peak_load_mw", *FEATURES])
    raw = development(DATA / "electricity_clean.csv", ["peak_met_raw_mw"]).iloc[:, 0]
    results, models, ntrain = evaluate(frame, raw)
    results.to_csv(REPORTS / "baseline_results.csv", index=False)
    pooled = results.loc[results.period == "2021-2022"].sort_values("mae_mw")
    winner = pooled.iloc[0]
    labels = frame.loc[START:, "peak_load_mw"]
    lines = ["# Next-day validation of five load baselines", "",
        "Training spans 2014–2020. Validation and model selection span 2021–2022. "
        "The reserved period is 2023-01-01 through the archive end of 2024-04-28. "
        "Only development dates are admitted by the reader. No random splitting.", "",
        f"Daily rolling origins use fixed regression coefficients learned from {ntrain:,} complete training rows. "
        "At 18:00 IST on D−1, D−2 is the newest complete load assumed published. "
        "The first issue is 2020-12-31 at 18:00, so the latest permitted training label is dated 2020-12-30. "
        "During validation the origin advances daily and newly available original loads enter the history. "
        "Publication timestamps and as-issued revisions are unavailable, so operational availability is an assumption.", "",
        "The response is daily peak power supplied. Historical fitting uses original reported MW, because later QC revisions "
        "can use future readings. Validation scores compare against the released QC target peak_load_mw. "
        "The two series measure the same quantity but can differ on corrected days.", "",
        "## Forecast formulas", "",
        "- Persistence copies the most recent reported peak dated D−2 or earlier. When D−2 is blank it looks farther back.",
        "- Seasonal naive copies the original D−7 peak, using the same weekday one week earlier.",
        "- Moving average takes the sum of the seven original daily peaks D−8 through D−2 divided by seven. "
        "The Set A definition requires seven measurements. A gap makes the forecast missing.",
        "- Linear Regression predicts intercept + sum(coefficient × standardized feature). It chooses the coefficients "
        "that minimize the sum of squared training errors. Calendar terms describe annual seasonality, growth, weekends and fixed holidays. "
        "The lag and mean terms describe recent and weekly load history.",
        "- Ridge uses the same inputs and prediction formula and minimizes squared errors + α × sum of squared coefficients. "
        "The intercept is unpenalized. We fixed α = 1 before scoring. The penalty discourages large weights on overlapping load histories.", "",
        f"## Validation results\n\nOf {len(labels)} calendar dates, {labels.count()} had labels and {winner.n} "
        "had both a label and all five forecasts. Missing rows were excluded jointly. "
        "Scores describe that common sample. The CSV also gives separate scores for each validation year.", "",
        "| Model | Days | MAE (MW) | RMSE (MW) | MAPE (%) | Bias (MW) |", "|---|---:|---:|---:|---:|---:|"]
    for row in pooled.itertuples():
        lines.append(f"| {row.model} | {row.n} | {row.mae_mw:.2f} | {row.rmse_mw:.2f} | {row.mape_pct:.2f} | {row.bias_mw:+.2f} |")
    lines += ["", f"Selected by lowest pooled MAE: **{winner.model}**. Each day has equal weight. "
        "Use this as a development benchmark. The validation ranking is not a final-test result.", "",
        "For each day let e = forecast − actual. MAE is mean(|e|), the typical absolute miss. "
        "RMSE is sqrt(mean(e²)), giving larger misses more weight. MAPE is 100 × mean(|e| / actual), "
        "the average miss relative to each day's positive actual peak. Bias is mean(e): positive means overprediction.", "",
        "## Learned coefficients", "",
        "Both models use the same training-only feature means and standard deviations. A coefficient is the change in predicted MW "
        "for a one-training-standard-deviation increase in that feature, holding the rest fixed. "
        "For a binary flag, divide its coefficient by its training standard deviation to obtain the full 0-to-1 change. "
        "The intercept is predicted MW when all inputs equal their training averages. Correlated inputs make individual "
        "weights difficult to interpret as separate effects; these coefficients do not establish causation.", "",
        "| Input | Training SD | Linear (MW) | Ridge (MW) |", "|---|---:|---:|---:|"]
    linear, ridge = models.values()
    lines.append(f"| Intercept | — | {linear[-1].intercept_:.2f} | {ridge[-1].intercept_:.2f} |")
    for field, sd, a, b in zip(FEATURES, linear[0].scale_, linear[-1].coef_, ridge[-1].coef_):
        lines.append(f"| {field} | {sd:.3f} | {a:.2f} | {b:.2f} |")
    (REPORTS / "baseline_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Training rows: {ntrain}")
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
