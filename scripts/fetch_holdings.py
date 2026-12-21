#!/usr/bin/env python3
"""
RAPTOR ETF MONITOR — Holdings & CFTC Fetcher v4
═══════════════════════════════════════════════════════
ETF (tutti)  → CSV manuali in data/manual/TICKER.csv
               Formato investing.com: Nome,Simbolo,% Peso,...
               La data nel JSON = data del file CSV (mtime) o TODAY

CFTC COT     → CFTC.gov automatico, sempre
               File salvato con la data interna del report (martedì)
               Non dipende dal giorno in cui gira il workflow
═══════════════════════════════════════════════════════
PROCEDURA SETTIMANALE (5 min):
  1. Vai su investing.com, scarica il CSV per ogni ETF
  2. Rinomina il file: GMOM.csv, RPAR.csv, ... (maiuscolo)
  3. Carica in data/manual/ nel repo
  4. Esegui il workflow (o aspetta lunedì)
"""

import json
import sys
import datetime
import csv
import io
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import requests

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE     = Path(__file__).parent.parent
DATA     = BASE / "data"
ETF_DIR  = DATA / "holdings"
CFTC_DIR = DATA / "cftc"
MANUAL   = DATA / "manual"

for d in [ETF_DIR, CFTC_DIR, MANUAL]:
    d.mkdir(parents=True, exist_ok=True)

TODAY   = datetime.date.today().isoformat()
WEEKDAY = datetime.date.today().weekday()

ETFS = ["GMOM", "RPAR", "DBMF", "AOA", "AOR", "MAGR", "F701", "F703", "GAL", "AOK", "DWAW", "DWUS", "ACTEQ", "JMAG", "JMAM", "JMAC", "GXDW", "THRO", "XLSR", "PDP", "DWAS", "IWMO"]

# ── HTTP ───────────────────────────────────────────────────────────────────────

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; RAPTOR-ETF-Monitor/4.0)",
    "Accept":     "text/plain,text/csv,*/*",
})


def get(url, timeout=60):
    return SESSION.get(url, timeout=timeout)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"  ✓ salvato {path.relative_to(BASE)}")


def load_prev(etf):
    folder = ETF_DIR / etf
    if not folder.exists():
        return None
    files = sorted(folder.glob("*.json"))
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def parse_weight(s):
    """Converte '14,39%' o '14.39%' o '14.39' in float."""
    try:
        return round(float(str(s).replace("%", "").replace(",", ".").strip()), 4)
    except Exception:
        return 0.0


# ── Parser CSV investing.com ───────────────────────────────────────────────────
# Formato: Nome,Simbolo,% Peso,Rialzo,Prezzo,Var. %,Azioni
# (con BOM UTF-8 e virgola come separatore decimale)

def parse_investing_csv(text):
    """
    Parsa il CSV di investing.com.
    Restituisce lista di {name, ticker, weight}.
    """
    text = text.lstrip("\ufeff")  # rimuovi BOM
    reader = csv.DictReader(io.StringIO(text))
    holdings = []
    for row in reader:
        # Cerca colonna nome (può essere "Nome" o "Name")
        name = (
            row.get("Nome") or row.get("Name") or
            row.get("nome") or ""
        ).strip().strip('"')

        # Cerca colonna ticker (può essere "Simbolo" o "Symbol")
        ticker = (
            row.get("Simbolo") or row.get("Symbol") or
            row.get("simbolo") or ""
        ).strip().strip('"')

        # Cerca colonna peso (può essere "% Peso" o "Weight (%)" ecc.)
        weight_raw = (
            row.get("% Peso") or row.get("Weight (%)") or
            row.get("Peso") or row.get("Weight") or "0"
        )
        weight = parse_weight(weight_raw)

        if name and weight > 0:
            holdings.append({"name": name, "ticker": ticker, "weight": weight})

    return holdings




INVESCO_CSV = "https://www.invesco.com/us/financial-products/etfs/holdings/main/holdings/0?audienceType=Investor&action=download&ticker={ticker}"
XLSR_CSV = "https://tickerinside.com/api/v1/fund/xlsr.csv"

def parse_generic_csv(text, source):
    rows=list(csv.reader(text.lstrip("\ufeff").splitlines()))
    hi=next((i for i,row in enumerate(rows) if any("ticker" in c.lower() or "symbol" in c.lower() for c in row) and any("weight" in c.lower() or "%" in c for c in row)),None)
    if hi is None:return None
    hdr=[c.strip().lower() for c in rows[hi]]
    ti=next(i for i,c in enumerate(hdr) if "ticker" in c or "symbol" in c)
    ni=next((i for i,c in enumerate(hdr) if "name" in c or "description" in c),ti)
    wi=next(i for i,c in enumerate(hdr) if "weight" in c or "%" in c)
    holds=[]
    for row in rows[hi+1:]:
        if len(row)<=max(ti,ni,wi):continue
        raw=row[wi].strip().replace("%","").replace(",","")
        try:w=float(raw)
        except:continue
        tk=row[ti].strip();name=row[ni].strip()
        if tk and w>0:holds.append({"ticker":tk,"name":name,"weight":w})
    return {"date":TODAY,"source":source,"holdings":holds}

def fetch_invesco(ticker):
    try:
        r=get(INVESCO_CSV.format(ticker=ticker));r.raise_for_status();d=parse_generic_csv(r.text,"issuer/Invesco official CSV")
        if d and d["holdings"]:return d
    except Exception as e:print(f"{ticker} Invesco CSV unavailable: {e}")
    return None

IWMO_CSV = "https://www.blackrock.com/uk/professionals/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf/latest-holdings.csv"

def fetch_iwmo():
    """Scarica il CSV holdings ufficiale iShares/BlackRock di IWMO."""
    try:
        r = SESSION.get(IWMO_CSV, timeout=60, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36", "Referer": "https://www.blackrock.com/uk/professionals/en/products/270051/ishares-edge-msci-world-momentum-factor-ucits-etf", "Accept": "text/csv,application/octet-stream,*/*"})
        r.raise_for_status()
        raw = r.text.lstrip("\ufeff")
        rows = list(csv.reader(io.StringIO(raw)))
        asof = None
        header_idx = None
        for i, row in enumerate(rows):
            joined = ",".join(row).strip()
            m = re.search(r"(?:Fund\s+)?Holdings\s+as\s+of\s*[, :]?\s*([A-Za-z]{3}\s+\d{1,2},\s+\d{4}|\d{1,2}[- ]?[A-Za-z]{3}[- ]?\d{2,4})", joined, re.I)
            if m:
                token = re.sub(r"[- ]+", "-", m.group(1).strip())
                for fmt in ("%b %d, %Y", "%d-%b-%y", "%d-%b-%Y", "%d-%b-%y"):
                    try:
                        asof = datetime.datetime.strptime(token, fmt).date().isoformat()
                        break
                    except ValueError:
                        continue
            cells = [c.strip().lower() for c in row]
            if any(c in ("ticker", "symbol", "issuer ticker") for c in cells) and any("weight" in c for c in cells):
                header_idx = i
                break
        if header_idx is None:
            print("IWMO: official BlackRock CSV header not recognised")
            return None
        header = [c.strip().lower() for c in rows[header_idx]]
        ti = next(i for i,c in enumerate(header) if c in ("ticker", "symbol", "issuer ticker"))
        ni = next((i for i,c in enumerate(header) if c in ("name", "security name", "description")), None)
        wi = next(i for i,c in enumerate(header) if "weight" in c)
        si = next((i for i,c in enumerate(header) if c == "sector"), None)
        holdings = []
        for row in rows[header_idx+1:]:
            if len(row) <= max(ti, wi, ni if ni is not None else ti):
                continue
            ticker = row[ti].strip()
            if not ticker:
                continue
            try:
                weight = float(row[wi].strip().replace("%", "").replace(",", ""))
            except ValueError:
                continue
            if weight <= 0:
                continue
            item = {"ticker": ticker, "name": row[ni].strip() if ni is not None else ticker, "weight": round(weight, 6)}
            if si is not None and len(row) > si:
                item["sector"] = row[si].strip()
            holdings.append(item)
        if len(holdings) < 50:
            print(f"IWMO: official CSV parsed only {len(holdings)} holdings; refusing incomplete snapshot")
            return None
        if not asof:
            print("IWMO: holdings date not found in official CSV; refusing undated snapshot")
            return None
        weight_sum = sum(x["weight"] for x in holdings)
        if not 90.0 <= weight_sum <= 110.0:
            print(f"IWMO: official BlackRock weight sum {weight_sum:.2f}% outside 90-110%; refusing snapshot")
            return None
        print(f"IWMO: {len(holdings)} official BlackRock holdings; as-of {asof}; weight sum {weight_sum:.2f}%")
        return {"date": asof, "source": "issuer/BlackRock official latest-holdings.csv", "source_url": IWMO_CSV, "holdings": holdings, "holdings_count": len(holdings), "weight_sum_pct": round(weight_sum, 4)}
    except Exception as e:
        print(f"IWMO official CSV unavailable: {e}")
        return None


def fetch_xlsr():
    try:
        r=get(XLSR_CSV);r.raise_for_status();d=parse_generic_csv(r.text,"TickerInside CSV (secondary source; issuer holdings cross-check)")
        if d and d["holdings"]:return d
    except Exception as e:print(f"XLSR CSV source unavailable: {e}")
    return None

# ── Official automatic feeds for rotation radar ───────────────────────────────
ROTATION_AUTO = {"THRO": "https://www.ishares.com/us/products/325384/ishares-u-s-thematic-rotation-active-etf/latest-holdings.csv"}

def parse_issuer_csv(ticker, text):
    rows=list(csv.reader(text.lstrip("\ufeff").splitlines()))
    if ticker=="THRO":
        date=None; hi=None
        for i,row in enumerate(rows):
            if row and row[0].strip().lower()=="fund holdings as of":
                try: date=datetime.datetime.strptime(row[1].strip(),"%b %d, %Y").date().isoformat()
                except: pass
            if row and row[0].strip().lower()=="ticker" and any("weight" in c.lower() for c in row):hi=i;break
        if hi is None:return None
        h=[x.strip().lower() for x in rows[hi]]; ti=h.index("ticker");ni=h.index("name");wi=next(i for i,x in enumerate(h) if "weight" in x)
        holds=[]
        for row in rows[hi+1:]:
            if len(row)<=max(ti,ni,wi):continue
            try:w=float(row[wi].replace(",","").replace("%",""))
            except:continue
            if row[ti].strip() and w>0:holds.append({"ticker":row[ti].strip(),"name":row[ni].strip(),"weight":w})
        return {"date":date or TODAY,"source":"issuer/BlackRock-iShares official CSV","holdings":holds}
    if ticker=="GXDW":
        hi=next((i for i,row in enumerate(rows) if any("ticker" in c.lower() for c in row) and any("%" in c or "weight" in c.lower() for c in row)),None)
        if hi is None:return None
        h=[x.strip().lower() for x in rows[hi]];ti=next(i for i,x in enumerate(h) if "ticker" in x);ni=next((i for i,x in enumerate(h) if "name" in x),min(ti+1,len(h)-1));wi=next(i for i,x in enumerate(h) if "%" in x or "weight" in x)
        holds=[]
        for row in rows[hi+1:]:
            if len(row)<=max(ti,ni,wi):continue
            try:w=float(row[wi].replace("%","").replace(",",""))
            except:continue
            if row[ti].strip() and w>0:holds.append({"ticker":row[ti].strip(),"name":row[ni].strip(),"weight":w})
        return {"date":TODAY,"source":"issuer/Global X official CSV","holdings":holds}
    return None

def fetch_gxdw():
    try:
        r=get("https://www.globalxetfs.com/funds/gxdw");r.raise_for_status()
    except Exception as e:
        print(f"GXDW official page unavailable (rate limit or request error): {e}; fallback manual CSV")
        return None
    found=re.findall(r"GXDW_full-holdings_(\d{8})\.csv",r.text)
    for ds in sorted(set(found),reverse=True)[:3]:
        try:
            u=f"https://assets.globalxetfs.com/funds/holdings/GXDW_full-holdings_{ds}.csv";resp=get(u);resp.raise_for_status();d=parse_issuer_csv("GXDW",resp.text)
            if d and d["holdings"]:d["date"]=datetime.datetime.strptime(ds,"%Y%m%d").date().isoformat();return d
        except Exception as e:print(f"GXDW feed {ds}: {e}")
    print("GXDW: official dated CSV not discovered; fallback manual CSV")
    return None

TICKERINSIDE_CSV = "https://tickerinside.com/api/v1/fund/{ticker}.csv"

def fetch_tickerinside(ticker):
    """Fallback feed with date/source metadata."""
    try:
        r=get(TICKERINSIDE_CSV.format(ticker=ticker.lower()));r.raise_for_status()
        rows=list(csv.DictReader(io.StringIO(r.text.lstrip("\ufeff"))))
        holdings=[]; dates=[]; layers=[]
        for row in rows:
            tk=(row.get("ticker") or row.get("symbol") or "").strip()
            raw=row.get("weight_pct") or row.get("weight") or "0"
            try:w=float(str(raw).replace("%","").replace(",",""))
            except:continue
            if tk and w>0:
                holdings.append({"ticker":tk,"name":row.get("name") or row.get("security") or tk,"weight":round(w,6)})
            date=row.get("holdings_as_of") or row.get("date")
            if date:dates.append(date)
            layer=row.get("source_layer")
            if layer:layers.append(layer)
        if not holdings:return None
        snap=max(dates) if dates else TODAY
        source=f"TickerInside CSV (as-of {snap})"
        if layers:source+=f"; source_layer={sorted(set(layers))[0]}"
        print(f"{ticker}: {len(holdings)} holdings via TickerInside; as-of {snap}")
        return {"date":snap,"source":source,"holdings":holdings}
    except Exception as e:
        print(f"{ticker} TickerInside fallback unavailable: {e}")
        return None


# ── JPMorgan Strategic Allocation UCITS ETF-of-ETFs ──────────────────────────
JPM_STRATEGIC_PAGES = {
    "JMAG": "https://stockanalysis.com/quote/bit/JMAG/holdings/",
    "JMAM": "https://stockanalysis.com/quote/bit/JMAM/holdings/",
    "JMAC": "https://stockanalysis.com/quote/bit/JMAC/holdings/",
}

class _HoldingsTableParser(HTMLParser):
    """Minimal stdlib parser for the holdings table; no brittle regex over markup."""
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None
    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None
            self.cell = None

def fetch_jpm_strategic(ticker):
    """Secondary holdings feed (StockAnalysis/Finnhub), date-stamped and completeness checked.
    It records the ETF-of-ETFs positions, not look-through equity/bond securities.
    """
    url = JPM_STRATEGIC_PAGES[ticker]
    try:
        r = SESSION.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (compatible; RAPTOR-ETF-Monitor/1.0)", "Accept": "text/html"})
        r.raise_for_status()
        html = r.text
        m = re.search(r"As of\s+([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})", html, re.I)
        if not m:
            print(f"{ticker}: StockAnalysis holdings date not found; refusing undated data")
            return None
        asof = datetime.datetime.strptime(m.group(1), "%b %d, %Y").date().isoformat()
        parser = _HoldingsTableParser()
        parser.feed(html)
        header = None
        for row in parser.rows:
            low = [x.lower() for x in row]
            if any("symbol" in x for x in low) and any("weight" in x for x in low) and any("name" in x for x in low):
                header = low
                break
        if header is None:
            print(f"{ticker}: holdings table not found")
            return None
        si = next(i for i,x in enumerate(header) if "symbol" in x)
        ni = next(i for i,x in enumerate(header) if "name" in x)
        wi = next(i for i,x in enumerate(header) if "weight" in x)
        holdings = []
        for row in parser.rows:
            if row == header or len(row) <= max(si,ni,wi):
                continue
            symbol, name, raw_weight = row[si].strip(), row[ni].strip(), row[wi].strip()
            if not name or name.lower() in ("name", "symbol"):
                continue
            if "accounting adjustment" in name.lower():
                continue
            wm = re.search(r"-?\d+(?:,\d{3})*(?:\.\d+)?", raw_weight)
            if not wm:
                continue
            weight = float(wm.group(0).replace(",", ""))
            if weight <= 0:
                continue
            market = re.match(r"(BIT|ETR|LON|SWX):\s*([A-Z0-9.]+)", symbol, re.I)
            if market:
                code = market.group(1).upper()
                tk = market.group(2).upper()
                suffix = {"BIT": ".MI", "ETR": ".DE", "LON": ".L", "SWX": ".SW"}[code]
                price_ticker = tk + suffix
            elif name.upper() in ("EURO", "CASH", "CASH AND CASH EQUIVALENT") or symbol.upper() == "EURO":
                tk, price_ticker = "CASH_EUR", None
            elif symbol and symbol.lower() not in ("n/a", "na", "-"):
                tk = symbol.upper()
                price_ticker = tk
            else:
                continue
            holdings.append({"ticker": tk, "name": name, "weight": round(weight, 6), "price_ticker": price_ticker})
        if len(holdings) < 5:
            print(f"{ticker}: only {len(holdings)} holdings parsed; refusing incomplete table")
            return None
        total = sum(x["weight"] for x in holdings)
        partial = total < 95.0
        print(f"{ticker}: {len(holdings)} ETF/fund holdings; as-of {asof}; sum {total:.2f}%; partial={partial}")
        return {"date": asof, "source": "StockAnalysis/Finnhub secondary holdings table; cross-check with JPM factsheet",
                "source_url": url, "partial": partial, "holdings": holdings,
                "holdings_count": len(holdings), "weight_sum_pct": round(total, 4)}
    except Exception as e:
        print(f"{ticker}: StockAnalysis holdings unavailable: {e}")
        return None


def fetch_rotation_auto(ticker):
    if ticker == "MAGR":
        return fetch_magr_official()
    if ticker == "IWMO":
        return fetch_iwmo()

    if ticker=="GXDW":
        d=fetch_gxdw()
        return d or fetch_tickerinside(ticker)
    if ticker in ("PDP","DWAS"):
        d=fetch_invesco(ticker)
        return d or fetch_tickerinside(ticker)
    if ticker=="XLSR":
        d=fetch_xlsr()
        return d or fetch_tickerinside(ticker)
    try:
        r=get(ROTATION_AUTO[ticker]);r.raise_for_status();d=parse_issuer_csv(ticker,r.text)
        if d and d["holdings"]:return d
    except Exception as e:print(f"{ticker} issuer feed error: {e}")
    return None



# ── MAGR — iShares / BlackRock official holdings CSV ─────────────────────────
MAGR_HOLDINGS_PAGE = "https://www.blackrock.com/uk/individual/en/products/313190/ishares-growth-portfolio-ucits-etf-magr"
MAGR_HOLDINGS_CSV = "https://www.blackrock.com/uk/individual/en/products/313190/ishares-growth-portfolio-ucits-etf-magr/latest-holdings.csv"

def fetch_magr_official():
    """Fetch dated full holdings directly from BlackRock; reject incomplete/undated files."""
    try:
        r = SESSION.get(MAGR_HOLDINGS_CSV, timeout=60, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
            "Referer": MAGR_HOLDINGS_PAGE,
            "Accept": "text/csv,application/octet-stream,*/*",
        })
        r.raise_for_status()
        rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig", errors="replace"))))
        asof = None
        header_idx = None
        for i, row in enumerate(rows):
            joined = " ".join(row)
            m = re.search(r"(?:Fund\\s+)?Holdings\\s+as\\s+of\\s*[, :]?\\s*([A-Za-z]{3}\\s+\\d{1,2},\\s+\\d{4}|\\d{1,2}/\\d{1,2}/\\d{4}|\\d{1,2}[- ]?[A-Za-z]{3}[- ]?\\d{2,4})", joined, re.I)
            if m:
                token = m.group(1).strip()
                for fmt in ("%b %d, %Y", "%B %d, %Y", "%d/%m/%Y", "%d-%b-%Y", "%d-%b-%y", "%d %b %Y"):
                    try:
                        asof = datetime.datetime.strptime(token, fmt).date().isoformat()
                        break
                    except ValueError:
                        continue
            low = [c.strip().lower() for c in row]
            if any(c in ("ticker", "symbol", "issuer ticker") for c in low) and any("weight" in c for c in low):
                header_idx = i
                break
        if header_idx is None or not asof:
            print("MAGR: official BlackRock CSV missing recognised header/date; refusing snapshot")
            return None
        header = [c.strip().lower() for c in rows[header_idx]]
        ti = next(i for i,c in enumerate(header) if c in ("ticker", "symbol", "issuer ticker"))
        ni = next((i for i,c in enumerate(header) if c in ("name", "security name", "description")), None)
        wi = next(i for i,c in enumerate(header) if "weight" in c)
        holdings = []
        for row in rows[header_idx+1:]:
            if len(row) <= max(ti, wi, ni if ni is not None else ti):
                continue
            ticker = row[ti].strip()
            if not ticker:
                continue
            try:
                weight = float(row[wi].strip().replace("%", "").replace(",", ""))
            except ValueError:
                continue
            if weight <= 0:
                continue
            holdings.append({"ticker": ticker, "name": row[ni].strip() if ni is not None else ticker, "weight": round(weight, 6)})
        total = sum(x["weight"] for x in holdings)
        if len(holdings) < 10 or not 90.0 <= total <= 110.0:
            print(f"MAGR: rejected official CSV ({len(holdings)} rows, {total:.2f}% weight)")
            return None
        print(f"MAGR: {len(holdings)} official BlackRock holdings; as-of {asof}; weight sum {total:.2f}%")
        return {"date": asof, "source": "issuer/BlackRock official latest-holdings.csv",
                "source_url": MAGR_HOLDINGS_CSV, "holdings": holdings,
                "holdings_count": len(holdings), "weight_sum_pct": round(total, 4),
                "partial": total < 95.0}
    except Exception as e:
        print(f"MAGR official BlackRock CSV unavailable: {e}")
        return None

# ── GMOM — Cambria official full-holdings download ────────────────────────────
GMOM_HOLDINGS_PAGE = "https://www.cambriafunds.com/gmom-holdings"

def fetch_gmom_official():
    """Download and validate Cambria's own full-holdings CSV; fail closed."""
    try:
        page = SESSION.get(GMOM_HOLDINGS_PAGE, timeout=45)
        page.raise_for_status()
        html = page.text
        download_url = None
        for m in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.I | re.S):
            label = re.sub(r"<[^>]+>", " ", m.group(2))
            if "download" in label.lower() and "holding" in label.lower():
                from urllib.parse import urljoin
                download_url = urljoin(GMOM_HOLDINGS_PAGE, m.group(1).replace("&amp;", "&"))
                break
        if not download_url:
            for m in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>', html, re.I):
                around = html[max(0, m.start()-300):min(len(html), m.end()+500)]
                if "download holdings" in re.sub(r"<[^>]+>", " ", around).lower():
                    from urllib.parse import urljoin
                    download_url = urljoin(GMOM_HOLDINGS_PAGE, m.group(1).replace("&amp;", "&"))
                    break
        if not download_url:
            print("GMOM: official page reachable, but Download Holdings URL not exposed; refusing secondary-source substitution")
            return None
        resp = SESSION.get(download_url, timeout=60)
        resp.raise_for_status()
        raw = resp.content.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(raw)))
        asof = None
        header_idx = None
        for i, row in enumerate(rows):
            joined = " ".join(row)
            dm = re.search(r"Data\s+as\s+of\s*[:：]?\s*(\d{1,2}/\d{1,2}/\d{4}|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})", joined, re.I)
            if dm:
                token = dm.group(1)
                for fmt in ("%m/%d/%Y", "%b %d, %Y", "%B %d, %Y"):
                    try:
                        asof = datetime.datetime.strptime(token, fmt).date().isoformat()
                        break
                    except ValueError:
                        pass
            low = [c.strip().lower() for c in row]
            if any("ticker" in c for c in low) and any("identifier" in c for c in low) and any("percentage" in c or "net assets" in c for c in low):
                header_idx = i
                break
        if header_idx is None:
            print("GMOM: official CSV header not recognised; refusing snapshot")
            return None
        header = [c.strip().lower() for c in rows[header_idx]]
        ti = next(i for i,c in enumerate(header) if "ticker" in c)
        ni = next((i for i,c in enumerate(header) if c == "name" or "security name" in c), None)
        ii = next((i for i,c in enumerate(header) if "identifier" in c or "cusip" in c), None)
        wi = next((i for i,c in enumerate(header) if "percentage" in c or "net assets" in c), None)
        if wi is None:
            print("GMOM: weight column missing in official CSV")
            return None
        holdings = []
        for row in rows[header_idx+1:]:
            if len(row) <= max(ti, wi, ni if ni is not None else ti):
                continue
            ticker = row[ti].strip()
            name = row[ni].strip() if ni is not None else ticker
            ident = row[ii].strip() if ii is not None and len(row) > ii else ""
            try:
                weight = float(row[wi].strip().replace("%", "").replace(",", ""))
            except ValueError:
                continue
            if not name or weight == 0:
                continue
            item = {"ticker": ticker or ("CASH" if "cash" in name.lower() else "UNMAPPED"),
                    "name": name, "weight": round(weight, 6)}
            if ident:
                item["identifier"] = ident
            holdings.append(item)
        if not asof:
            print("GMOM: official CSV has no holdings-as-of date; refusing undated snapshot")
            return None
        if len(holdings) < 5:
            print(f"GMOM: only {len(holdings)} rows parsed from official CSV; refusing incomplete snapshot")
            return None
        total = sum(x["weight"] for x in holdings)
        if not 90.0 <= total <= 110.0:
            print(f"GMOM: official holdings weight sum {total:.2f}% outside 90-110%; refusing snapshot")
            return None
        print(f"GMOM: {len(holdings)} official Cambria rows; as-of {asof}; weight sum {total:.2f}%")
        return {"date": asof, "source": "issuer/Cambria official GMOM Full Holdings CSV",
                "source_url": download_url, "holdings": holdings,
                "holdings_count": len(holdings), "weight_sum_pct": round(total, 4),
                "partial": total < 95.0}
    except Exception as e:
        print(f"GMOM official Cambria download unavailable: {e}")
        return None


# ── Lettura CSV manuali ────────────────────────────────────────────────────────

def fetch_manual(ticker):
    """
    Legge data/manual/TICKER.csv e lo converte in snapshot JSON.
    La data dello snapshot = data di modifica del file (quando l'hai scaricato).
    """
    csv_path = MANUAL / f"{ticker}.csv"
    if not csv_path.exists():
        print(f"    ✗ file non trovato: {csv_path.relative_to(BASE)}")
        return None

    # Data snapshot = data ultima modifica del file CSV
    # Git checkout resets mtimes; use the upload commit date instead.
    rel_path = csv_path.relative_to(BASE).as_posix()
    try:
        git_date = subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel_path], cwd=BASE, capture_output=True, text=True, check=True).stdout.strip()
        mtime = git_date or datetime.date.fromtimestamp(csv_path.stat().st_mtime).isoformat()
    except Exception:
        mtime = datetime.date.fromtimestamp(csv_path.stat().st_mtime).isoformat()

    text = csv_path.read_text(encoding="utf-8-sig")  # utf-8-sig gestisce BOM
    holdings = parse_investing_csv(text)

    if not holdings:
        print(f"    ✗ nessuna holding nel CSV di {ticker}")
        return None

    print(f"    → {len(holdings)} holdings da CSV manuale (data file: {mtime})")
    return {
        "date":     mtime,
        "source":   "manual/investing.com",
        "holdings": holdings,
    }


# ── Strategic delta ────────────────────────────────────────────────────────────

def compute_strategic_delta(current, prev):
    if not prev:
        return []

    def key(h):
        return (h.get("ticker") or h.get("name", "")).strip()

    prev_map = {key(h): h["weight"] for h in prev.get("holdings", []) if key(h)}
    deltas = []
    for h in current.get("holdings", []):
        k = key(h)
        if not k:
            continue
        prev_w = prev_map.get(k, 0.0)
        delta  = round(h["weight"] - prev_w, 4)
        if abs(delta) >= 1.5:
            deltas.append({
                "ticker":      h.get("ticker", ""),
                "name":        h.get("name", k),
                "prev_weight": round(prev_w, 4),
                "curr_weight": round(h["weight"], 4),
                "delta":       delta,
                "direction":   "▲ AUMENTO" if delta > 0 else "▼ RIDUZIONE",
            })
    return sorted(deltas, key=lambda x: abs(x["delta"]), reverse=True)


# ── CFTC COT — automatico, sempre ─────────────────────────────────────────────
# URL corretta: file TXT diretto (non ZIP)
# URL corretta: file TXT diretto (non ZIP)
CFTC_URL_FUT = "https://www.cftc.gov/dea/newcot/FinFutWk.txt"   # Futures only
CFTC_URL_COM = "https://www.cftc.gov/dea/newcot/FinComWk.txt"   # Futures + Options

COT_MARKETS = {
    "S&P 500":      "13874A",
    "Nasdaq 100":   "20974+",
    "Treasury 10Y": "043602",
    "Treasury 2Y":  "042601",
    "Gold":         "088691",
    "Crude Oil":    "067651",
    "EUR/USD":      "099741",
    "Copper":       "085692",
}

COT_ALIASES = {
    "20974+": ["20974+", "20974P", "209740"],
    "067651": ["067651", "067652"],
}


def code_matches(cftc_code, target):
    return any(a in cftc_code for a in COT_ALIASES.get(target, [target]))


def parse_cftc_date(raw):
    """
    Converte la data CFTC (formato YYMMDD o YYYY-MM-DD) in ISO YYYY-MM-DD.
    Es: '260513' → '2026-05-13'
    """
    raw = str(raw).strip()
    if len(raw) == 6 and raw.isdigit():
        # YYMMDD
        yy, mm, dd = raw[:2], raw[2:4], raw[4:6]
        year = int("20" + yy)
        return f"{year}-{mm}-{dd}"
    if len(raw) == 10 and "-" in raw:
        return raw  # già ISO
    return TODAY  # fallback


def fetch_cftc_file(url):
    """
    Scarica un file TFF CFTC (Futures Only o Futures+Options).
    Restituisce (data, dict risultati) o (None, None) in caso di errore.
    """
    print(f"    GET {url}")
    try:
        r = get(url)
        r.raise_for_status()
        text = r.text.lstrip("\ufeff")

        reader = csv.reader(io.StringIO(text))
        results = {}
        report_date = None

        def to_int(s):
            try: return int(str(s).replace(",","").strip())
            except: return 0

        for cols in reader:
            if len(cols) < 17:
                continue
            market_name = cols[0].strip().strip('"')
            cftc_code   = cols[3].strip().strip('"')
            if report_date is None:
                report_date = parse_cftc_date(cols[1].strip())
            for label, code in COT_MARKETS.items():
                if label in results:
                    continue
                if code_matches(cftc_code, code) or code in market_name:
                    try:
                        ll  = to_int(cols[15])
                        ls  = to_int(cols[16])
                        al  = to_int(cols[12])
                        as_ = to_int(cols[13])
                        results[label] = {
                            "market":      market_name,
                            "report_date": report_date or TODAY,
                            "lev_long":    ll,
                            "lev_short":   ls,
                            "lev_net":     ll - ls,
                            "asset_long":  al,
                            "asset_short": as_,
                        }
                    except Exception as ex:
                        print(f"    ⚠ parse '{label}': {ex}")

        if not results:
            print("    ✗ nessun mercato trovato")
            return None, None

        print(f"    → {len(results)}/{len(COT_MARKETS)} mercati · data: {report_date}")
        return report_date, results

    except Exception as e:
        print(f"    ✗ {e}")
        return None, None


def fetch_cftc():
    """
    Scarica TFF Futures Only + Futures+Options Combined.
    Salva due file:
      data/cftc/YYYY-MM-DD.json          (futures only)
      data/cftc/YYYY-MM-DD_combined.json (futures + options)
    """
    report_date_f, results_f = fetch_cftc_file(CFTC_URL_FUT)
    report_date_c, results_c = fetch_cftc_file(CFTC_URL_COM)

    report_date = report_date_f or report_date_c
    if not report_date:
        return None, None

    # Merge: futures only come base, combined come campo aggiuntivo
    merged = {}
    all_labels = set(list(results_f.keys()) + list(results_c.keys()))
    for label in all_labels:
        base = results_f.get(label) or results_c.get(label)
        combined = results_c.get(label)
        if base:
            entry = dict(base)
            if combined:
                entry["lev_long_com"]  = combined["lev_long"]
                entry["lev_short_com"] = combined["lev_short"]
                entry["lev_net_com"]   = combined["lev_net"]
            merged[label] = entry

    if not merged:
        return None, None

    return {"date": report_date, "source": CFTC_URL_FUT, "markets": merged}, report_date


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print(f"\n{'='*55}")
    print(f"  RAPTOR ETF MONITOR v4 — {TODAY}")
    print(f"  Weekday: {WEEKDAY} (0=Lun … 6=Dom)")
    print(f"{'='*55}\n")

    ok_count = err_count = skip_count = 0

    # ── ETF Holdings da CSV manuali ───────────────────────────────────────────
    print("  ── ETF HOLDINGS (CSV manuali) ──\n")
    for ticker in ETFS:
        (ETF_DIR / ticker).mkdir(parents=True, exist_ok=True)
        # GMOM: prefer the issuer's full holdings download; fail closed if unavailable.
        if ticker == "GMOM":
            auto = fetch_gmom_official()
            if auto and auto.get("holdings"):
                snap_date = auto["date"]
                out_path = ETF_DIR / ticker / (snap_date + ".json")
                if not out_path.exists():
                    auto["strategic_changes"] = compute_strategic_delta(auto, load_prev(ticker))
                    save_json(out_path, auto)
                    ok_count += 1
                else:
                    skip_count += 1
                continue
            print("  → GMOM: official full-holdings feed unavailable or failed validation; preserving existing snapshots")
            skip_count += 1
            continue
        # JPM Strategic Allocation: feed holdings ETF-of-ETFs (secondary, date-stamped).
        if ticker in JPM_STRATEGIC_PAGES:
            auto = fetch_jpm_strategic(ticker)
            if auto and auto.get("holdings"):
                snap_date = auto["date"]
                out_path = ETF_DIR / ticker / (snap_date + ".json")
                if not out_path.exists():
                    auto["strategic_changes"] = compute_strategic_delta(auto, load_prev(ticker))
                    save_json(out_path, auto)
                    ok_count += 1
                else:
                    skip_count += 1
            else:
                skip_count += 1
            continue
        # Priorita feed automatici per i fondi con feed dedicato; fallback CSV manuale.
        if ticker in ("MAGR", "GXDW", "THRO", "PDP", "DWAS", "XLSR", "IWMO"):
            auto = fetch_rotation_auto(ticker)
            if auto and auto.get("holdings"):
                snap_date = auto["date"]
                out_path = ETF_DIR / ticker / (snap_date + ".json")
                if not out_path.exists():
                    auto["strategic_changes"] = compute_strategic_delta(auto, load_prev(ticker))
                    save_json(out_path, auto)
                    ok_count += 1
                else:
                    skip_count += 1
                continue
        csv_path = MANUAL / f"{ticker}.csv"

        if not csv_path.exists():
            print(f"  → {ticker}: ⚠ CSV non trovato in data/manual/{ticker}.csv — skip")
            skip_count += 1
            continue

        print(f"  → {ticker}...")
        data = fetch_manual(ticker)

        if not data or not data.get("holdings"):
            print(f"  ✗ {ticker}: nessun dato estratto dal CSV")
            err_count += 1
            continue

        # Usa la data del file come nome snapshot
        snap_date = data["date"]
        out_path  = ETF_DIR / ticker / f"{snap_date}.json"

        if out_path.exists():
            print(f"  → {ticker}: snapshot {snap_date} già presente, skip")
            skip_count += 1
            continue

        data["strategic_changes"] = compute_strategic_delta(data, load_prev(ticker))
        save_json(out_path, data)
        ok_count += 1

    # ── CFTC — sempre, usa data interna del report ────────────────────────────
    print(f"\n  ── CFTC COT (automatico) ──\n  → Fetching...")
    cot, report_date = fetch_cftc()

    if cot and report_date:
        cftc_path = CFTC_DIR / f"{report_date}.json"
        if cftc_path.exists():
            print(f"  → CFTC: report {report_date} già presente, skip")
            skip_count += 1
        else:
            save_json(cftc_path, cot)
            ok_count += 1
    else:
        print("  ✗ CFTC: nessun dato recuperato")
        err_count += 1

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n{'='*55}")
    print(f"  DONE — OK: {ok_count}  SKIP: {skip_count}  ERRORI: {err_count}")
    print(f"{'='*55}\n")

    # Esce con errore solo se tutti gli ETF sono mancanti (nessun CSV caricato)
    # Non blocca se alcuni ETF mancano — il CFTC deve sempre girare
    if err_count > 0 and ok_count == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
