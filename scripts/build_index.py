#!/usr/bin/env python3
"""Build snapshot manifest and explicit holdings-as-of freshness metadata."""
import json
import datetime
from pathlib import Path

BASE = Path(__file__).parent.parent
DATA = BASE / 'data'
ETF_DIR = DATA / 'holdings'
CFTC_DIR = DATA / 'cftc'
TODAY = datetime.datetime.now(datetime.timezone.utc).date()
index = {'etfs': {}, 'freshness': {}, 'cftc': []}

def valid_snapshot_date(stem):
    try:
        parsed = datetime.datetime.strptime(stem, '%Y-%m-%d').date()
        return parsed.year <= TODAY.year and parsed <= TODAY
    except ValueError:
        return False

def freshness_for(date_text):
    age = (TODAY - datetime.date.fromisoformat(date_text)).days
    if age <= 3:
        status = 'fresh'
    elif age <= 7:
        status = 'check'
    elif age <= 15:
        status = 'stale'
    else:
        status = 'unusable'
    return {'as_of': date_text, 'age_days': age, 'status': status}

for etf_folder in sorted(ETF_DIR.iterdir()):
    if not etf_folder.is_dir():
        continue
    ticker = etf_folder.name
    files = sorted(f for f in etf_folder.glob('*.json') if valid_snapshot_date(f.stem))
    dates = [f.stem for f in files]
    index['etfs'][ticker] = dates
    index['freshness'][ticker] = freshness_for(dates[-1]) if dates else {'as_of': None, 'age_days': None, 'status': 'missing'}

cftc_files = sorted(f for f in CFTC_DIR.glob('*.json') if valid_snapshot_date(f.stem))
index['cftc'] = [f.stem for f in cftc_files]
out = DATA / 'index.json'
with open(out, 'w', encoding='utf-8') as f:
    json.dump(index, f, indent=2)
counts = {s: sum(1 for x in index['freshness'].values() if x['status'] == s) for s in ('fresh', 'check', 'stale', 'unusable', 'missing')}
print(f"index.json: {sum(len(v) for v in index['etfs'].values())} ETF snapshots; freshness={counts}")
