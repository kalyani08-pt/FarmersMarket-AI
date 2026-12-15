import joblib
import pandas as pd
from .preprocess import ROOT, features

def next_month():
    # Only load your own locally trained model.
    name, model, y = joblib.load(ROOT/'models/lasalgaon.joblib')
    date = y.index[-1] + pd.offsets.MonthBegin()
    x = features(y.reindex(y.index.union([date]))).tail(1)
    return date.strftime('%Y-%m'), name, float(x.lag1.iloc[0] if model is None else model.predict(x)[0])

if __name__ == '__main__':
    print('Historical projection only (INR/quintal):', next_month())

