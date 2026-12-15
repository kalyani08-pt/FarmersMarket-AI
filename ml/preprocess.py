from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent

def prices():
    d = pd.read_csv(ROOT / 'data/lasalgaon.csv')
    d.index = pd.to_datetime(d.month, format='%Y-%m')
    y = d.price.astype(float).sort_index()
    if not y.index.equals(pd.date_range('2001-01','2020-12',freq='MS')) or not np.isfinite(y).all() or (y <= 0).any():
        raise ValueError('Expected one positive price per month from Jan 2001 through Dec 2020')
    return y

def features(y):
    x = pd.DataFrame({f'lag{k}': y.shift(k) for k in (1,2,3,12)})
    x['mean3'] = y.shift().rolling(3).mean()
    phase = 2*np.pi*y.index.month/12
    x['sin'], x['cos'] = np.sin(phase), np.cos(phase)
    return x.iloc[12:]

