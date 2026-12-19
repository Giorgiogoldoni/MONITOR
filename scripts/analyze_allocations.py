#!/usr/bin/env python3
"""Drift-adjusted allocation change detector for ETF-of-ETFs / multi-asset funds.

For each configured parent fund, compare its two newest holdings snapshots.
Expected current weights are estimated by letting the previous holdings drift
with their own market returns. The residual (actual minus expected) is a proxy
for manager allocation activity, not a confirmed trade.
"""
import json, datetime, time, re
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
HOLDINGS = DATA / "holdings"
OUT = DATA / "analysis" / "latest.json"
CONFIG = DATA / "monitor_universe.json"
TODAY = datetime.datetime.now(datetime.timezone.utc).isoformat()
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Mozilla/5.0 (compatible; RaptorAllocationMonitor/1.0)"})

DEFAULT_UNIVERSE = {
    "AOA": "iShares Core Aggressive Allocation",
    "AOK": "iShares Core Conservative Allocation",
    "AOR": "iShares Core Balanced Allocation",
    "MAGR": "iShares Growth Portfolio UCITS",
    "F701": "Amundi Multi-Asset Portfolio",
    "F703": "Amundi Multi-Asset Portfolio Aggressive",
    "RPAR": "RPAR Risk Parity",
    "GMOM": "Cambria Global Momentum",
    "GAL": "SPDR SSgA Global Allocation",
    "DWAW": "AdvisorShares Dorsey Wright All Cap World",
    "DWUS": "AdvisorShares Dorsey Wright US",
    "ACTEQ": "Active/managed equity allocation",
}

def load_universe():
    if CONFIG.exists():
        raw = json.loads(CONFIG.read_text(encoding="utf-8"))
        return raw.get("parent_etfs", DEFAULT_UNIVERSE)
    return DEFAULT_UNIVERSE

def load_snapshots(ticker):
    folder = HOLDINGS / ticker
    files = sorted(folder.glob("????-??-??.json")) if folder.exists() else []
    if len(files) < 2:
        return None, None
    return (json.loads(files[-2].read_text(encoding="utf-8")),
            json.loads(files[-1].read_text(encoding="utf-8")))

def ident(h):
    raw = (h.get("ticker") or h.get("symbol") or "").strip().upper()
    if raw in ("EURO", "EURO CASH", "CASH", "CASH_EUR"):
        return "CASH_EUR"
    if raw and len(raw) <= 12 and re.fullmatch(r"[A-Z0-9.^=-]+", raw):
        return raw
    name = (h.get("name") or raw).upper()
    name = re.sub(r"[^A-Z0-9]+", " ", name)
    name = " " + name + " "
    for a, b in ((" PTF ", " PORTFOLIO "), (" WLD ", " WORLD "), (" DEV ", " DEVELOPED ")):
        name = name.replace(a, b)
    for token in (" STATE STREET ", " SPDR ", " ETF "):
        name = name.replace(token, " ")
    name = re.sub(r"\\s+", " ", name).strip()
    if name in ("EURO", "EURO CASH", "CASH", "CASH AND CASH EQUIVALENT"):
        return "CASH_EUR"
    # Canonical ETF identities when older feeds used the fund name as ticker.
    name_aliases = {
        "S P 500": "SPY", "PORTFOLIO AGGREGATE BOND": "SPAB",
        "PORTFOLIO DEVELOPED WORLD EX US": "SPDW", "PORTFOLIO EMERGING MARKETS": "SPEM",
        "BLOOMBERG ENHANCED ROLL YIELD COMMODITY": "CERY", "BLOOMBERG 1 10 YEAR TIPS": "TIPX",
        "PORTFOLIO LONG TERM TREASURY": "SPTL", "PORTFOLIO LONG TERM CORPORATE": "SPLB",
        "BLOOMBERG EMERGING MARKETS USD BOND": "EMHC", "BLOOMBERG INTERNATIONAL CORPORATE BOND": "IBND",
        "S P INTERNATIONAL SMALL CAP": "GWX", "S P MIDCAP 400": "MDY",
        "FTSE PACIFIC": "VPL", "EMERGING MARKETS LOCAL BOND": "EBND",
        "ISHARES CORE S P 500": "IVV", "ISHARES CORE MSCI EMERGING MARKETS": "IEMG",
    }
    for fragment, symbol in name_aliases.items():
        if fragment in name:
            return symbol
    return name

def is_partial(snap):
    source = str(snap.get("source", "")).lower()
    if snap.get("partial") or snap.get("is_partial"):
        return True
    if re.search(r"partial|top\s*10|top\s*20|sample|preview", source):
        return True
    holdings = snap.get("holdings") or []
    total = sum(float(h.get("weight", 0) or 0) for h in holdings)
    return total < 95.0

TICKER_ALIASES = {
    "ISHARES CORE S P 500": "IVV",
    "ISHARES CORE MSCI EMERGING MARKETS": "IEMG",
}

def chart_return(ticker, start, end):
    """Yahoo adjusted-close return; try common listing suffixes for UCITS ETFs."""
    d1 = datetime.datetime.strptime(start, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
    d2 = datetime.datetime.strptime(end, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc) + datetime.timedelta(days=2)
    base = TICKER_ALIASES.get(ticker, ticker)
    candidates = ([base, base[:-3] + ".MI", base[:-3] + ".L", base[:-3] + ".DE", base[:-3] + ".SW"] if base.endswith(".IR") else ([base] if re.search(r"\.(L|DE|MI|PA|AS|SW|TO|AX)$", base) else [base] + [base + x for x in (".L", ".DE", ".MI", ".PA", ".AS", ".SW")]))
    for candidate in candidates:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/" + requests.utils.quote(candidate, safe="")
        try:
            r = SESSION.get(url, params={"period1": int(d1.timestamp()), "period2": int(d2.timestamp()), "interval": "1d", "events": "history"}, timeout=12)
            r.raise_for_status()
            result = r.json()["chart"]["result"]
            if not result:
                continue
            q = result[0]["indicators"]
            vals = q.get("adjclose", [{}])[0].get("adjclose") or q.get("quote", [{}])[0].get("close") or []
            vals = [float(x) for x in vals if x is not None and float(x) > 0]
            if len(vals) >= 2:
                return vals[-1] / vals[0] - 1.0
        except Exception:
            continue
    return None
def analyze(ticker, name, prev, cur):
    prev_date, cur_date = prev.get("date"), cur.get("date")
    pmap = {ident(h): h for h in prev.get("holdings", []) if ident(h)}
    cmap = {ident(h): h for h in cur.get("holdings", []) if ident(h)}
    p_partial, c_partial = is_partial(prev), is_partial(cur)
    full_pair = not p_partial and not c_partial
    prev_total = sum(float(h.get("weight", 0) or 0) for h in prev.get("holdings", []))
    cur_total = sum(float(h.get("weight", 0) or 0) for h in cur.get("holdings", []))
    returns, missing = {}, []
    weighted_return = 0.0
    prev_weight_sum = 0.0
    total_prev_weight = sum(float(h.get("weight", 0) or 0) for h in pmap.values() if float(h.get("weight", 0) or 0) > 0)
    for key, h in pmap.items():
        w = float(h.get("weight", 0) or 0)
        if w <= 0:
            continue
        ret = chart_return(h.get("price_ticker") or key, prev_date, cur_date)
        if ret is None:
            missing.append(key)
        else:
            returns[key] = ret
            weighted_return += (w / 100.0) * ret
            prev_weight_sum += w
        time.sleep(0.02)
    # Adjust only when the price coverage is sufficiently broad. Never silently
    # substitute raw weight changes for the drift-adjusted signal.
    symbol_coverage = len(returns) / max(1, len([h for h in pmap.values() if float(h.get("weight", 0) or 0) > 0]))
    coverage = prev_weight_sum / total_prev_weight if total_prev_weight else 0.0
    can_adjust = coverage >= 0.80 and prev_weight_sum >= 70.0
    total_portfolio_return = weighted_return / (prev_weight_sum / 100.0) if prev_weight_sum else None
    changes = []
    for key in sorted(set(pmap) | set(cmap)):
        a, b = pmap.get(key), cmap.get(key)
        wa = float(a.get("weight", 0) or 0) if a else 0.0
        wb = float(b.get("weight", 0) or 0) if b else 0.0
        raw_delta = wb - wa
        if a and b:
            ret = returns.get(key)
            expected = (wa * (1.0 + ret) / (1.0 + total_portfolio_return)) if can_adjust and ret is not None and total_portfolio_return is not None and (1.0 + total_portfolio_return) > 0 else None
            residual = wb - expected if expected is not None else None
            if abs(raw_delta) >= 0.35 or (residual is not None and abs(residual) >= 0.35):
                changes.append({"ticker": b.get("ticker") or key, "name": b.get("name") or key,
                    "previous_weight": round(wa, 4), "current_weight": round(wb, 4),
                    "raw_delta_pp": round(raw_delta, 4),
                    "expected_weight_no_trade": round(expected, 4) if expected is not None else None,
                    "active_delta_pp": round(residual, 4) if residual is not None else None,
                    "classification": "adjusted" if residual is not None else "raw_only"})
        elif b and full_pair:
            changes.append({"ticker": b.get("ticker") or key, "name": b.get("name") or key,
                "previous_weight": 0.0, "current_weight": round(wb, 4),
                "raw_delta_pp": round(wb, 4), "expected_weight_no_trade": 0.0,
                "active_delta_pp": round(wb, 4), "classification": "new_position"})
        elif a and full_pair:
            changes.append({"ticker": a.get("ticker") or key, "name": a.get("name") or key,
                "previous_weight": round(wa, 4), "current_weight": 0.0,
                "raw_delta_pp": round(-wa, 4), "expected_weight_no_trade": 0.0,
                "active_delta_pp": round(-wa, 4), "classification": "exit_candidate"})
    changes.sort(key=lambda x: abs(x.get("active_delta_pp") if x.get("active_delta_pp") is not None else x["raw_delta_pp"]), reverse=True)
    return {"ticker": ticker, "name": name, "previous_date": prev_date, "current_date": cur_date,
        "previous_holdings": len(pmap), "current_holdings": len(cmap),
        "previous_weight_sum_pct": round(prev_total, 3), "current_weight_sum_pct": round(cur_total, 3),
        "previous_partial": p_partial, "current_partial": c_partial,
        "price_coverage_pct": round(coverage * 100, 1), "price_symbol_coverage_pct": round(symbol_coverage * 100, 1), "price_symbols_missing": missing,
        "drift_adjustment_available": can_adjust,
        "estimated_portfolio_return_pct": round(total_portfolio_return * 100, 3) if total_portfolio_return is not None and can_adjust else None,
        "changes": changes}

def main():
    universe = load_universe()
    results, skipped = [], []
    for ticker, name in universe.items():
        prev, cur = load_snapshots(ticker)
        if not prev or not cur:
            skipped.append({'ticker': ticker, 'reason': 'less than two dated snapshots'})
            continue
        # Use the holdings as-of date, not the workflow or file update date.
        try:
            current_as_of = datetime.date.fromisoformat(cur.get('date') or '')
            age_days = (datetime.datetime.now(datetime.timezone.utc).date() - current_as_of).days
        except (TypeError, ValueError):
            skipped.append({'ticker': ticker, 'reason': 'missing or invalid holdings as-of date'})
            continue
        if age_days > 15:
            skipped.append({'ticker': ticker, 'reason': f'stale holdings: {age_days} days old (limit 15)', 'current_date': cur.get('date'), 'age_days': age_days})
            print(f'{ticker}: NO FRESH DATA — holdings {age_days} days old; excluded')
            continue
        try:
            item = analyze(ticker, name, prev, cur)
            item['holdings_age_days'] = age_days
            item['freshness_status'] = 'fresh' if age_days <= 3 else ('check' if age_days <= 7 else 'stale')
            results.append(item)
        except Exception as exc:
            skipped.append({"ticker": ticker, "reason": str(exc)})
    payload = {"generated_at": TODAY, "method": "holdings weight change less estimated market-price drift",
        "interpretation": "active_delta_pp is an estimate of allocation activity, not proof of an executed trade",
        "price_source": "Yahoo Finance chart adjusted close", "funds_analyzed": len(results),
        "funds_skipped": skipped, "funds": results}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Allocation analysis: {len(results)} funds; skipped {len(skipped)}; wrote {OUT.relative_to(ROOT)}")
    for x in results:
        print(f"{x['ticker']}: {x['previous_date']} -> {x['current_date']} | price coverage {x['price_coverage_pct']}% | adjusted={x['drift_adjustment_available']} | alerts={len(x['changes'])}")

if __name__ == "__main__":
    main()

# JPM Strategic Allocation holdings are analysed as separate parent ETF series.
# Rebuild after enabling conflict-safe generated-data rebases.
