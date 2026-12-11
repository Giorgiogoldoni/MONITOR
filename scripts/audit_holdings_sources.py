#!/usr/bin/env python3
"""Read-only source probe for five ETF holdings feeds. Never writes repository data."""
import csv, io, re
from datetime import datetime
from urllib.parse import urljoin
from html.parser import HTMLParser
from io import BytesIO

import requests
from openpyxl import load_workbook

S = requests.Session()
S.headers.update({"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36","Accept":"text/html,application/xhtml+xml,text/csv,application/octet-stream,*/*"})

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.href=None; self.text=[]; self.items=[]
    def handle_starttag(self, tag, attrs):
        if tag=="a":
            self.href=dict(attrs).get("href"); self.text=[]
    def handle_data(self, data):
        if self.href is not None: self.text.append(data)
    def handle_endtag(self, tag):
        if tag=="a" and self.href is not None:
            self.items.append((" ".join(" ".join(self.text).split()), self.href)); self.href=None; self.text=[]

def probe_cambria():
    u="https://www.cambriafunds.com/gmom-holdings"
    print("\n[GMOM] Cambria official page")
    try:
        r=S.get(u,timeout=45); print("HTTP",r.status_code,"bytes",len(r.content),"type",r.headers.get("content-type"))
        r.raise_for_status()
        p=Links(); p.feed(r.text)
        hits=[(t,h) for t,h in p.items if "holding" in (t+" "+h).lower() or "download" in (t+" "+h).lower()]
        print("download/holdings anchors:",hits[:20] or "NONE")
        for token in ("download holdings","holdings.csv","full-holdings","data as of"):
            print("html contains",repr(token),token in r.text.lower())
        for m in re.finditer(r".{0,100}(?:download.?holdings|holdings\.csv|full.?holdings).{0,180}",r.text,re.I|re.S):
            print("html fragment:",re.sub(r"\\s+"," ",m.group(0))[:300])
    except Exception as e: print("ERROR",repr(e))

def probe_ishares(ticker, urls, min_rows):
    print(f"\n[{ticker}] iShares official CSV")
    for u in urls:
        try:
            r=S.get(u,timeout=60,headers={"Referer":u.rsplit("/",1)[0]+"/"})
            print("URL",u,"HTTP",r.status_code,"bytes",len(r.content),"type",r.headers.get("content-type"))
            if not r.ok: continue
            raw=r.content.decode("utf-8-sig",errors="replace")
            rows=list(csv.reader(io.StringIO(raw)))
            hi=None; asof=None
            for i,row in enumerate(rows):
                joined=" ".join(row)
                m=re.search(r"(?:Fund\\s+)?Holdings\\s+as\\s+of\\s*[, :]?\\s*([A-Za-z]{3}\\s+\\d{1,2},\\s+\\d{4})",joined,re.I)
                if m:
                    try: asof=datetime.strptime(m.group(1),"%b %d, %Y").date().isoformat()
                    except ValueError: pass
                low=[x.strip().lower() for x in row]
                if any(x in ("ticker","issuer ticker","symbol") for x in low) and any("weight" in x for x in low):
                    hi=i; break
            if hi is None:
                print("PARSE FAIL: header not found; first lines:",rows[:4]); continue
            h=[x.strip().lower() for x in rows[hi]]
            ti=next(i for i,x in enumerate(h) if x in ("ticker","issuer ticker","symbol"))
            wi=next(i for i,x in enumerate(h) if "weight" in x)
            ni=next((i for i,x in enumerate(h) if x in ("name","security name")),None)
            si=next((i for i,x in enumerate(h) if x=="sector"),None)
            ii=next((i for i,x in enumerate(h) if x=="isin"),None)
            holdings=[]
            for row in rows[hi+1:]:
                if len(row)<=max(ti,wi): continue
                try: w=float(row[wi].replace("%","").replace(",","").strip())
                except: continue
                if w>0: holdings.append((row[ti].strip(),row[ni].strip() if ni is not None and len(row)>ni else "",w))
            total=sum(x[2] for x in holdings)
            print("PARSED asof",asof,"rows",len(holdings),"weight_sum_pct",round(total,4),"columns",h)
            print("top5",holdings[:5])
            if len(holdings)<min_rows: print("QUALITY FAIL: too few rows")
            elif not asof: print("QUALITY WARN: date missing")
            elif not (90<=total<=110): print("QUALITY FAIL: weight sum outside 90-110")
            else: print("QUALITY PASS")
            return
        except Exception as e: print("ERROR",repr(e))
    print("ALL URL VARIANTS FAILED")

def probe_acteq():
    u="https://finecoassetmanagement.com/documents/Holdings/IE000CB2BST9.xlsx"
    print("\n[ACTEQ] Fineco official XLSX",u)
    try:
        r=S.get(u,timeout=60); print("HTTP",r.status_code,"bytes",len(r.content),"type",r.headers.get("content-type")); r.raise_for_status()
        wb=load_workbook(BytesIO(r.content),read_only=True,data_only=True)
        print("sheets",wb.sheetnames)
        for ws in wb.worksheets:
            print("sheet",ws.title,"dimensions",ws.max_row,ws.max_column)
            for row in ws.iter_rows(min_row=1,max_row=min(ws.max_row,8),values_only=True): print(" ",row)
        print("WORKBOOK OPEN PASS")
    except Exception as e: print("ERROR",repr(e))

if __name__=="__main__":
    probe_cambria()
    probe_acteq()
    probe_ishares("MAGR",[
      "https://www.ishares.com/it/investitori-privati/it/prodotti/313190/ishares-growth-portfolio-ucits-etf-magr/latest-holdings.csv",
      "https://www.ishares.com/uk/professionals/en/products/313190/ishares-growth-portfolio-ucits-etf-magr/latest-holdings.csv",
      "https://www.ishares.com/uk/individual/en/products/313190/ishares-growth-portfolio-ucits-etf-magr/latest-holdings.csv"],5)
    probe_ishares("IWMO",[
      "https://www.ishares.com/uk/professionals/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf/latest-holdings.csv",
      "https://www.ishares.com/uk/professionals/en/products/270051/iwmo/latest-holdings.csv",
      "https://www.ishares.com/uk/individual/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf/latest-holdings.csv"],50)
    probe_ishares("SWDA",[
      "https://www.ishares.com/uk/professionals/en/products/251882/ishares-core-msci-world-ucits-etf-swda/latest-holdings.csv",
      "https://www.ishares.com/uk/professionals/en/products/251882/ishares-core-msci-world-ucits-etf/latest-holdings.csv",
      "https://www.ishares.com/it/investitori-privati/it/prodotti/251882/ishares-core-msci-world-ucits-etf/latest-holdings.csv"],500)
