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


def recent(data):
    """Read published Pune reports, validating market, date, variety and units."""
    import re
    from bs4 import BeautifulSoup
    rows = []
    today = pd.Timestamp.now("Asia/Kolkata").tz_localize(None).normalize()
    for crop in crops:
        url = f"https://todaymarketrates.com/mandi/{crop.lower()}/pune-maharashtra/"
        with urlopen(url,timeout=20) as r:
            page = BeautifulSoup(r.read().decode("utf8"),"html.parser")
        title = page.title.get_text(strip=True)
        match = re.search(r"\((\d{1,2} [A-Za-z]{3} \d{4})\)",title)
        if not (match and title.startswith(crop) and "Pune Mandi" in title and "per kg" in title):
            raise ValueError("Market or unit mismatch")
        end = pd.to_datetime(match[1],format="%d %b %Y")
        tables = page.select("table")
        if not tables[0].get_text(" ",strip=True).startswith("Variety Grade Min Max Modal Local Local"):
            raise ValueError("Check variety")
        if not tables[1].get_text(" ",strip=True).startswith("Date Modal Min Max"):
            raise ValueError("Check columns")
        for tr in tables[1].select("tr"):
            cells = [c.get_text(strip=True) for c in tr.select("td,th")]
            if not cells or cells[0]=="Date":
                continue
            day = pd.to_datetime(f"{cells[0]} {end.year}",format="%d %b %Y")
            if day>end:
                day -= pd.DateOffset(years=1)
            modal,low,high = [round(float(v.replace(",","").removeprefix("₹"))*100,2) for v in cells[1:]]
            if end-pd.Timedelta(days=30)<=day<=end<=today and 0<low<=modal<=high and np.isfinite(high):
                rows.append((day,crop,modal))
    if len({r[1] for r in rows})!=3:
        raise ValueError("Incomplete recent reports")
    print("Matched public reports",len(rows))
    return pd.concat([data,pd.DataFrame(rows,columns=["day","crop","price"])]).drop_duplicates(["day","crop"])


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
    if os.getenv("OGD_API_KEY"):
        try:
            data = refresh(data,os.environ["OGD_API_KEY"])
        except (RuntimeError, ValueError, KeyError) as exc:
            print("::warning::OGD unavailable. Using published Pune reports",type(exc).__name__)
            data = recent(data)
    elif os.getenv("GITHUB_ACTIONS"):
        data = recent(data)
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
