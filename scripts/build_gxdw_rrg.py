#!/usr/bin/env python3
"""Build weekly GXDW constituent RRG data from Yahoo Finance adjusted prices."""
import json, datetime, time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
idx=json.loads((DATA/"index.json").read_text())
dates=sorted(idx.get("etfs",{}).get("GXDW",[]))
if not dates: raise SystemExit("GXDW holdings snapshot missing")
snap=json.loads((DATA/"holdings"/"GXDW"/(dates[-1]+".json")).read_text())
tickers=sorted({str(h.get("ticker","")).strip().upper() for h in snap.get("holdings",[]) if h.get("ticker")})
if not tickers: raise SystemExit("GXDW holdings have no tickers")
symbols=sorted(set(tickers+["SPY","ACWI"]))
s=requests.Session();s.headers.update({"User-Agent":"Mozilla/5.0 (compatible; MONITOR-GXDW-RRG/1.0)"})
prices={}
for symbol in symbols:
 try:
  r=s.get("https://query1.finance.yahoo.com/v8/finance/chart/"+symbol,params={"range":"2y","interval":"1d","events":"div,splits"},timeout=30);r.raise_for_status()
  z=r.json()["chart"]["result"][0];vals=z["indicators"]["adjclose"][0]["adjclose"]
  prices[symbol]=[(datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat(),float(v)) for t,v in zip(z["timestamp"],vals) if v]
  print(symbol,len(prices[symbol]),"daily bars")
 except Exception as e: print("WARN",symbol,e)
 time.sleep(.2)
def weekly(data):
 out={}
 for d,v in data:
  x=datetime.date.fromisoformat(d);k=f"{x.isocalendar().year}-W{x.isocalendar().week:02d}";out[k]=(d,v)
 return [out[k] for k in sorted(out)]
def ema(a,n):
 alpha=2/(n+1);out=[];p=None
 for x in a:p=x if p is None else alpha*x+(1-alpha)*p;out.append(p)
 return out
def rrg(ticker,bench):
 if ticker not in prices or bench not in prices:return []
 a=dict(weekly(prices[ticker]));b=dict(weekly(prices[bench]));days=sorted(set(a)&set(b))
 if len(days)<35:return []
 rel=[a[d][1]/b[d][1] for d in days];base=ema(rel,13);rs=[100*x/y for x,y in zip(rel,base)]
 smooth=ema(rs,3);mb=ema(smooth,13);mom=[100*x/y for x,y in zip(smooth,mb)]
 return [{"date":days[i],"x":round(smooth[i],3),"y":round(mom[i],3)} for i in range(26,len(days))]
out={"generated_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"holdings_asof":snap.get("date"),"source":snap.get("source"),"benchmarks":{}}
for bench in ["SPY","ACWI"]:
 arr=[]
 for t in tickers:
  p=rrg(t,bench)
  if p:arr.append({"ticker":t,"points":p})
 out["benchmarks"][bench]={"asof":max((x["points"][-1]["date"] for x in arr),default=None),"holdings":arr}
(DATA/"rrg").mkdir(parents=True,exist_ok=True)
(DATA/"rrg"/"gxdw.json").write_text(json.dumps(out,indent=2))
print("GXDW RRG saved", {b:len(v["holdings"]) for b,v in out["benchmarks"].items()})
