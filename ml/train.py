import json
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from .preprocess import ROOT, prices, features

def candidates():
    return {
        'Last month': None,
        'Linear regression': LinearRegression(),
        'Random forest': RandomForestRegressor(n_estimators=250, min_samples_leaf=3, random_state=42),
        'Gradient boosting': GradientBoostingRegressor(max_depth=2, learning_rate=.05, random_state=42)
    }

def evaluate(x, y, start, end):
    train = x.loc[x.index < pd.Timestamp(start)]
    window = x.loc[start:end]
    assert train.index.max() < window.index.min()
    actual = y.loc[window.index]
    metrics, out = {}, actual.to_frame('actual')
    for name, model in candidates().items():
        if model is None:
            pred = window.lag1.to_numpy()
        else:
            model.fit(train, y.loc[train.index])
            pred = model.predict(window)
        out[name] = pred
        metrics[name] = dict(mae=float(mean_absolute_error(actual, pred)),
                             rmse=float(np.sqrt(mean_squared_error(actual, pred))),
                             r2=float(r2_score(actual, pred)))
    return metrics, out

def main():
    y = prices()
    x = features(y)
    valid, _ = evaluate(x, y, '2015-01', '2017-12')
    winner = min(valid, key=lambda k: valid[k]['mae'])
    test, out = evaluate(x, y, '2018-01', '2020-12')
    report = dict(selected=winner, validation=valid, test=test,
                  history=[dict(month=d.strftime('%Y-%m'), actual=float(row.actual),
                                forecast=float(row[winner])) for d,row in out.iterrows()])
    for folder in ('reports', 'models'):
        (ROOT / folder).mkdir(exist_ok=True)
    out.to_csv(ROOT/'reports/backtest.csv', index_label='month')
    model = candidates()[winner]
    if model is not None:
        model.fit(x, y.loc[x.index])
    joblib.dump((winner, model, y), ROOT/'models/lasalgaon.joblib')
    path = ROOT/'reports/lasalgaon.json'
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(report, allow_nan=False, indent=2), encoding='utf8')
    tmp.replace(path)
    print('Selected by validation MAE:', winner)
    print(pd.DataFrame(test).T)

if __name__ == '__main__':
    main()

