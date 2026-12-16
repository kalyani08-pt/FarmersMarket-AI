"""Retrospective Pune study. Run python ml/robust_pune.py from the research branch."""
import json
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from walk_pune import ROOT, TEST, CAL, predictors, folds


def estimate(table, days):
    # Require agreement from at least two methods before following a large move.
    point = table[["Guarded price", "Weekly median", "Relative ridge"]].median(axis=1)
    residual = abs(table.actual - point)
    # Index errors by observation date. Exclude even same-day outcomes.
    residual.index = residual.index + pd.Timedelta(days=days)
    radius = residual.rolling(60, min_periods=20).quantile(.90, interpolation="higher")
    radius = radius.reindex(point.index - pd.Timedelta(days=1), method="ffill").set_axis(point.index)
    return point, radius


def study(series, days):
    x, flagged = predictors(series)
    table = folds(x, series, days)
    table["Median blend"], radius = estimate(table, days)
    validation = table.loc[table.index < CAL]
    candidates = ["Last price", "Guarded price", "Weekly median", "Relative ridge", "Extra trees"]
    selected = min(candidates, key=lambda m: mean_absolute_error(validation.actual, validation[m]))
    test = table.loc[TEST:]
    r = radius.loc[test.index]
    if r.isna().any():
        raise ValueError("Insufficient mature errors for a complete comparison")
    error = abs(test.actual - test["Median blend"])
    scores = {}
    for m in dict.fromkeys(["Last price", selected, "Median blend"]):
        scores[m] = [float(v) for v in (mean_absolute_error(test.actual, test[m]),
                     np.sqrt(mean_squared_error(test.actual, test[m])), r2_score(test.actual, test[m]))]
    result = dict(n=len(test), previous=selected, scores=scores,
                  coverage=float((error <= r).mean()), mean_radius=float(r.mean()))
    # Diagnostic only. Never filter future target prices.
    ordinary = test.loc[~test.index.isin(flagged)]
    result["ordinary_origins"] = [len(ordinary)] + [
        float(mean_absolute_error(ordinary.actual, ordinary[m]))
        for m in ["Last price", "Median blend"]]
    if days == 7:
        recent = folds(x, series, days, pd.Timestamp("2026-12-17"), pd.Timestamp("2026-11-01"))
        pred, _ = estimate(recent, days)
        result["recent"] = [len(recent), float(mean_absolute_error(recent.actual, recent["Last price"])),
                            float(mean_absolute_error(recent.actual, pred))]
    return result


def main():
    df = pd.read_csv(ROOT/"pune.csv", parse_dates=["day"])
    if df.duplicated(["crop", "day"]).any() or not (np.isfinite(df.price) & (df.price > 0)).all():
        raise ValueError("Invalid price history")
    results = {}
    for crop, rows in df.groupby("crop"):
        series = rows.set_index("day").price.sort_index()
        for days in (7, 30):
            results[f"{crop} {days}"] = study(series, days)
    print(json.dumps(results, allow_nan=False))


if __name__ == "__main__":
    main()
