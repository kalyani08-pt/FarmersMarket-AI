"""Pune Local variety, modal INR per quintal. Run from repository root."""
import json, os, hashlib, time
from urllib.request import Request
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

csv = Path("ml/pune.csv")
output = Path("frontend/src/components/pune.json")
crops = ["Onion", "Potato", "Tomato"]
hashes = ["74430fe70839da147fc316563a48a68b477516ce770a1d5c2597d8d13b3e281c",
          "65a848dfc4be3f84a911e5375abfa5d67481cf547c6a9ae382932d9166bb5e93",
          "3f768db13bf083749611bc12d4766cf04ab4b307e30429f05794552ad6ea8fe2"]


def archive():
    import duckdb
    parts = []
    for year, digest in enumerate(hashes, 2024):
        path = Path(f"{year}.parquet")
        if not path.exists():
            url = "https://huggingface.co/datasets/DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026/resolve/main/data/mandi_daily_by_year/"
            with urlopen(url + f"mandi_daily_{year}.parquet", timeout=120) as r:
                path.write_bytes(r.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Archive checksum mismatch")
        parts.append(duckdb.sql(f"""select arrival_date as day, commodity as crop,
            median(modal_price) as price from '{year}.parquet'
            where state='Maharashtra' and commodity in ('Onion','Tomato','Potato')
            and market in ('Pune','Pune APMC') and variety='Local'
            and min_price>0 and modal_price between min_price and max_price
            group by all""").df())
    return pd.concat(parts)


def refresh(data,key):
    url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?"
    fresh = []
    for crop in crops:
        offset = 0
        while True:
            query = urlencode({"api-key":key,"format":"json","limit":500,
                               "filters[state]":"Maharashtra","filters[commodity]":crop,"offset":offset})
            for attempt in range(2):
                try:
                    req = Request(url+query, headers={"Accept":"application/json","User-Agent":"FarmersMarketAI/1.0"})
                    with urlopen(req,timeout=12) as r:
                        page = json.load(r)
                    break
                except Exception as exc:
                    reason = getattr(exc, "reason", None)
                    print("OGD connection",type(exc).__name__, type(reason).__name__,
                          getattr(reason,"errno",None), getattr(reason,"verify_code",None),getattr(exc,"code",None))
                    if attempt==1 or getattr(exc,"code",None) in (401,403):
                        raise RuntimeError(f"OGD request failed for {crop}") from None
                    time.sleep(3*(attempt+1))
            if "records" not in page:
                raise RuntimeError(f"No records field returned for {crop}")
            print(crop, "page size", len(page["records"]), "offset", offset)
            for row in page["records"]:
                d = {k.lower():str(v).strip() for k,v in row.items()}
                if d.get("district")=="Pune" and d.get("market","").startswith("Pune"):
                    print("Pune rows",crop,d["market"],d["variety"],d["arrival_date"])
                if (d["state"]!="Maharashtra" or d["district"]!="Pune" or d["commodity"]!=crop
                        or d["market"] not in ("Pune","Pune APMC") or d["variety"]!="Local"):
                    continue
                day = pd.to_datetime(d["arrival_date"],format="%d/%m/%Y")
                p = float(d["modal_price"])
                if (pd.Timestamp("2026-04-21") <= day <= pd.Timestamp.now("Asia/Kolkata").tz_localize(None)
                        and 0 < float(d["min_price"]) <= p <= float(d["max_price"]) and np.isfinite(p)):
                    fresh.append((day,crop,p))
            offset += len(page["records"])
            if offset >= int(page["total"]):
                break
            if not page["records"] or offset>10000:
                raise ValueError("Incomplete feed")
    if not fresh:
        raise ValueError("No matching prices")
    new = pd.DataFrame(fresh,columns=["day","crop","price"]).groupby(["day","crop"],as_index=False).median()
    return pd.concat([data,new]).drop_duplicates(["day","crop"])


def published_prices(html, crop, today):
    """Parse only the Pune Local variety table, never nearby market listings."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    if not soup.title or not soup.title.get_text(strip=True).startswith(f"{crop} Mandi Bhav in Pune |"):
        raise ValueError("Unexpected market")
    table = soup.find("table")
    rows = [] if table is None else table.select("tr")
    def cells(tr):
        return [c.get_text(" ", strip=True) for c in tr.select("th,td")]
    if not rows or cells(rows[0]) != ["Variety","Modal Price","Min Price","Max Price","Update Date"]:
        raise ValueError("Unexpected price columns")
    result = {}
    for tr in rows[1:]:
        row = cells(tr)
        if not row or row[0] != crop+" Local":
            continue
        date = pd.to_datetime(row[4], format="%d %b, %Y")
        if not today-pd.Timedelta(days=30) <= date <= today:
            continue
        if not all(v.startswith("₹") for v in row[1:4]):
            raise ValueError("Unexpected currency")
        price, low, high = [float(v[1:].replace(",","")) for v in row[1:4]]
        if not (np.isfinite(high) and 0 < low <= price <= high):
            raise ValueError("Invalid price range")
        if result.setdefault(date,price) != price:
            raise ValueError("Conflicting reports")
    if not result:
        raise ValueError("No recent Pune data")
    return result


def daily(data, key, today):
    original = data
    if key:
        try:
            data = refresh(data,key)
        except (RuntimeError,ValueError,KeyError,TypeError):
            print("::warning::OGD unavailable. Checking Market Bhav.")
    for crop in crops:
        last = data.loc[data.crop==crop,"day"].max()
        if last >= today:
            continue
        url = f"https://www.marketbhav.com/mandi-bhav/{crop.lower()}/maharashtra/pune"
        try:
            for attempt in range(3):
                try:
                    with urlopen(url,timeout=12) as response:
                        rows = published_prices(response.read().decode("utf-8"),crop,today)
                    break
                except OSError as exc:
                    print("Market Bhav",crop,type(getattr(exc,"reason",exc)).__name__)
                    if attempt==2 or getattr(exc,"code",None) in (401,403,429):
                        raise
                    time.sleep(2**attempt)
            print(crop,"Market Bhav",max(rows).date(),rows[max(rows)])
            history = data[data.crop==crop].set_index("day").price
            overlap = [d for d in sorted(rows) if d in history.index][-3:]
            if overlap and not any(abs(history[d]-rows[d]) < 0.01 for d in overlap):
                raise ValueError("Price scale mismatch")
            new = [(d,crop,p) for d,p in rows.items() if d>last]
            if new:
                data = pd.concat([data,pd.DataFrame(new,columns=["day","crop","price"])])
        except (OSError,ValueError,IndexError) as exc:
            print(f"::warning::{crop} fallback failed ({type(exc).__name__})")
    ages = [(today-data.loc[data.crop==c,"day"].max()).days for c in crops]
    if max(ages)>3:
        print("::warning::Some market observations are stale",ages)
        if len(data)==len(original):
            raise RuntimeError("No newer data and stale market report")
    return data


def forecast(s,h):
    daily = s.asfreq("D")
    angle = daily.index.dayofyear*2*np.pi/365.25
    X = pd.DataFrame(dict(last=daily,week=daily.rolling(7,2).mean(),
                          month=daily.rolling(28,5).mean(),sin=np.sin(angle),cos=np.cos(angle))).dropna()
    delta = pd.Timedelta(days=h)
    y = s.reindex(X.index+delta).set_axis(X.index)
    def block(a,b):
        dates = X.index[(X.index>=a)&(X.index+delta<b)&y.notna()]
        if len(dates)<20:
            raise ValueError("Insufficient observations")
        return dates
    train = block("2024-01-01","2024-11-01")
    val = block("2024-11-01","2025-03-01")
    cal = block("2025-03-01","2025-07-01")
    test = block("2025-07-01","2026-04-21")
    models = {"Last price":None,"Linear regression":LinearRegression(),
              "Random forest":RandomForestRegressor(n_estimators=100,min_samples_leaf=4,random_state=42),
              "Gradient boosting":GradientBoostingRegressor(max_depth=2,random_state=42)}
    def predict(m,dates):
        return X.loc[dates,"last"].to_numpy() if m is None else m.predict(X.loc[dates]).clip(0)
    for m in models.values():
        if m is not None:
            m.fit(X.loc[train],y.loc[train])
    scores = {k:mean_absolute_error(y.loc[val],predict(m,val)) for k,m in models.items()}
    best = min(scores,key=scores.get)
    m = models[best]
    radius = np.quantile(abs(y.loc[cal]-predict(m,cal)),.9,method="higher")
    actual = y.loc[test]
    metrics = {}
    for name,model in models.items():
        p = predict(model,test)
        metrics[name] = [round(float(v),3) for v in (mean_absolute_error(actual,p),
                         np.sqrt(mean_squared_error(actual,p)),r2_score(actual,p))]
    coverage = float((abs(actual-predict(m,test))<=radius).mean())
    day = s.index[-1]
    estimate = round(float(predict(m,[day])[0]),2) if day in X.index else None
    print(s.name,h,len(test),best,metrics[best],coverage)
    return dict(date=(day+delta).date().isoformat(),estimate=estimate,radius=round(float(radius),2),
                coverage=round(coverage,3),model=best,validation=scores,metrics=metrics,n=len(test))


if __name__=="__main__":
    data = pd.read_csv(csv,parse_dates=["day"]) if csv.exists() else archive()
    if os.getenv("PUNE_REFRESH")=="1" or os.getenv("OGD_API_KEY"):
        today = pd.Timestamp.now("Asia/Kolkata").tz_localize(None).normalize()
        data = daily(data,os.getenv("OGD_API_KEY"),today)
    data = data.sort_values(["day","crop"])
    if data.duplicated(["day","crop"]).any() or not (data.price>0).all():
        raise ValueError("Invalid series")
    report = {}
    for crop in crops:
        s = data[data.crop==crop].set_index("day").price.rename(crop)
        print(crop, "last report", s.index[-1].date(), "observations", len(s))
        history = [[d.date().isoformat(),v] for d,v in s.loc[s.index[-1]-pd.Timedelta(days=60):].items()]
        report[crop] = dict(history=history,outlook=[forecast(s,h) for h in (7,30)])
    output.write_text(json.dumps(report,allow_nan=False,indent=2)+"\n")
    data.to_csv(csv,index=False)
