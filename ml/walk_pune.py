"""Offline rolling-origin experiment. No network, credentials or production writes."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parent
END = pd.Timestamp("2026-04-21")
START = pd.Timestamp("2024-11-01")
CAL = pd.Timestamp("2025-03-01")
TEST = pd.Timestamp("2025-07-01")


def predictors(series):
    daily = series.asfreq("D")
    prior = daily.shift().rolling(28, min_periods=5).median()
    flagged = ((daily > 3*prior) | (daily < prior/3)) & daily.notna()
    # Limit predictor influence only. Retain original prices as labels and baseline.
    clean = daily.mask(flagged, prior)
    week = clean.rolling(7, min_periods=2)
    month = clean.rolling(28, min_periods=5)
    angle = daily.index.dayofyear * 2*np.pi/365.25
    x = pd.DataFrame(dict(price=clean, recent=week.median(), level=month.median(),
                          spread=month.std(), trend=week.mean()-month.mean(),
                          seasonal_sin=np.sin(angle), seasonal_cos=np.cos(angle)))
    return x.dropna(), flagged[flagged].index


def folds(x, series, days, end=END, begin=START):
    delay = pd.Timedelta(days=days)
    y = series.reindex(x.index+delay).set_axis(x.index)
    batches = []
    for start in pd.date_range(begin, end, freq="MS"):
        stop = min(start + pd.offsets.MonthBegin(), end)
        boundary = CAL if start<CAL else TEST if start<TEST else end
        train = x.index[(x.index+delay < start) & y.notna()]
        origins = x.index[(x.index>=start) & (x.index<stop) &
                          (x.index+delay<boundary) & y.notna()]
        if origins.empty:
            continue
        if len(train)<50 or train.max()+delay >= origins.min():
            raise ValueError("Insufficient or overlapping training data")
        a, b = x.loc[train], x.loc[origins]
        out = pd.DataFrame({"actual":y.loc[origins], "Last price":series.loc[origins],
                            "Guarded price":b.price, "Weekly median":b.recent})
        # Model proportional moves with bounded input ratios.
        def ratios(z):
            v = z.div(z.price,axis=0).clip(-4,4)
            for col in ["seasonal_sin","seasonal_cos"]:
                v[col] = z[col]
            return v.drop(columns="price")
        ridge = Ridge(alpha=10).fit(ratios(a),np.log(y.loc[train]/a.price))
        out["Relative ridge"] = b.price*np.exp(ridge.predict(ratios(b)).clip(-1,1))
        forest = ExtraTreesRegressor(n_estimators=48, min_samples_leaf=6,
                                     random_state=42, n_jobs=1)
        forest.fit(a,y.loc[train])
        out["Extra trees"] = forest.predict(b)
        batches.append(out)
    return pd.concat(batches)


def evaluate(series, days):
    x, flagged = predictors(series)
    data = folds(x,series,days)
    val = data.loc[data.index<CAL]
    cal = data.loc[(data.index>=CAL)&(data.index<TEST)]
    test = data.loc[data.index>=TEST]
    if min(len(val),len(cal),len(test))<20:
        raise ValueError("Too few matched observations")
    scores = {m:mean_absolute_error(val.actual,val[m]) for m in data.columns[1:]}
    chosen = min(scores,key=scores.get)
    radius = np.quantile(abs(cal.actual-cal[chosen]),.9,method="higher")
    metrics = {}
    for name in scores:
        metrics[name] = dict(mae=mean_absolute_error(test.actual,test[name]),
                             rmse=np.sqrt(mean_squared_error(test.actual,test[name])),
                             r2=r2_score(test.actual,test[name]))
    return dict(selected=chosen, counts=[len(val),len(cal),len(test)],
                flags=[str(d.date()) for d in flagged if d<END],
                validation_mae=scores, test=metrics, radius=radius,
                coverage=float((abs(test.actual-test[chosen])<=radius).mean()))


def main():
    df = pd.read_csv(ROOT/"pune.csv",parse_dates=["day"])
    if df.duplicated(["crop","day"]).any() or not (np.isfinite(df.price)&(df.price>0)).all():
        raise ValueError("Invalid data")
    results = {}
    for crop, rows in df.groupby("crop"):
        series = rows.set_index("day").price.sort_index()
        full = series
        series = series[series.index<END]
        results[crop] = {}
        for days in (7,30):
            r = evaluate(series,days)
            if days==7:
                x,_ = predictors(full)
                recent = folds(x,full,days,pd.Timestamp("2026-12-17"),pd.Timestamp("2026-11-01"))
                r["recent"] = {"n":len(recent), "mae":mean_absolute_error(recent.actual,recent[r["selected"]]),
                               "baseline":mean_absolute_error(recent.actual,recent["Last price"])}
                print(crop,r["recent"])
            results[crop][str(days)] = r
            print(crop,days,r["selected"],r["counts"],r["flags"],
                  round(r["test"]["Last price"]["mae"],2),
                  round(r["test"][r["selected"]]["mae"],2),round(r["coverage"],2))
    (ROOT/"walk_results.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
