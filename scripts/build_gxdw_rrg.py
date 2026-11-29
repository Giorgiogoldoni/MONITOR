#!/usr/bin/env python3
"""Build a smoother weekly GXDW RRG and a damped 4-week linear predictor."""
import json, datetime, time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"data"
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
def linear_forecast(vals,steps=4,window=6,damp=.70):
 v=vals[-window:];m=len(v);xm=(m-1)/2;ym=sum(v)/m
 den=sum((i-xm)**2 for i in range(m))
 slope=sum((i-xm)*(y-ym) for i,y in enumerate(v))/den if den else 0
 return v[-1]+slope*steps*damp
def rrg(ticker,bench):
 if ticker not in prices or bench not in prices:return None
 a=dict(weekly(prices[ticker]));b=dict(weekly(prices[bench]));days=sorted(set(a)&set(b))
 if len(days)<40:return None
 rel=[float(a[d])/float(b[d]) for d in days]
 relbase=ema(rel,26)
 rs=[100*x/y for x,y in zip(rel,relbase)]
 smooth=ema(rs,5)
 mombase=ema(smooth,26)
 mom=[100*x/y for x,y in zip(smooth,mombase)]
 pts=[{"date":days[i],"x":round(smooth[i],3),"y":round(mom[i],3)} for i in range(26,len(days))]
 if len(pts)<6:return None
 px=round(linear_forecast([p["x"] for p in pts]),3)
 py=round(linear_forecast([p["y"] for p in pts]),3)
 return {"points":pts,"predictor":{"date":"+"+str(4)+"w","x":px,"y":py}}
out={"generated_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"holdings_asof":snap.get("date"),"source":snap.get("source"),"method":"weekly; RS EMA26 normalization; EMA5 smoothing; momentum EMA26; predictor linear regression last 6 weekly points, 4-week horizon, 0.70 slope damping","benchmarks":{}}
for bench in ["SPY","ACWI"]:
 arr=[]
 for t in tickers:
  p=rrg(t,bench)
  if p:arr.append({"ticker":t,**p})
 out["benchmarks"][bench]={"asof":max((x["points"][-1]["date"] for x in arr),default=None),"holdings":arr}
(DATA/"rrg").mkdir(parents=True,exist_ok=True)
(DATA/"rrg"/"gxdw.json").write_text(json.dumps(out,indent=2))
print("GXDW RRG saved", {b:len(v["holdings"]) for b,v in out["benchmarks"].items()})
