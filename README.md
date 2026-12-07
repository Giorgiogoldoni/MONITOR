# RAPTOR ETF MONITOR

Dashboard di monitoraggio holdings multi-asset, ETF di rotazione attiva e CFTC COT data.

## Struttura

```
monitor/
├── .github/workflows/fetch_holdings.yml   # GitHub Actions — fetch giornaliero
├── scripts/
│   ├── fetch_holdings.py                  # Fetcher Python
│   ├── build_index.py                     # Generatore index.json
├── data/
│   ├── index.json                         # Manifest snapshot disponibili
│   ├── holdings/
│   │   ├── GMOM/  RPAR/  DBMF/
│   │   ├── AOA/   AOR/  MAGR/
│   │   ├── F701/  F703/
│   │   └── (ogni file = YYYY-MM-DD.json)
│   └── cftc/
│       └── (ogni file = YYYY-MM-DD.json, venerdì)
└── index.html                             # Dashboard
```

## Setup

### 1. Crea il repository su GitHub
```bash
git init
git remote add origin https://github.com/TUOUSER/monitor.git
```

### 2. Abilita GitHub Pages
Settings → Pages → Source: **Deploy from branch** → Branch: `main` → Folder: `/ (root)`

### 3. Configura BASE_URL nella pagina HTML
In `index.html`, riga ~180:
```js
const BASE_URL = 'https://TUOUSER.github.io/monitor';
```

### 4. Crea le cartelle data iniziali
```bash
mkdir -p data/holdings/{GMOM,RPAR,DBMF,AOA,AOR,MAGR,F701,F703}
mkdir -p data/cftc
echo '{"etfs":{},"cftc":[]}' > data/index.json
git add . && git commit -m "init" && git push
```

### 5. Esecuzione manuale iniziale (opzionale)
```bash
pip install requests
python scripts/fetch_holdings.py
python scripts/build_index.py
git add data/ && git commit -m "data: primo fetch" && git push
```

## ETF Monitorati

| Ticker | Nome | Mercato | Frequenza |
|--------|------|---------|-----------|
| GMOM | Cambria Global Momentum | USA | Daily |
| RPAR | RPAR Risk Parity | USA | Daily |
| DBMF | iMGP DBi Managed Futures | USA | Daily |
| AOA  | iShares Core Aggressive Alloc. | USA | Weekly |
| AOR  | iShares Core Moderate Alloc. | USA | Weekly |
| MAGR | iShares Growth Portfolio UCITS | UCITS | Weekly |
| F701 | Amundi Multi-Asset Portfolio | UCITS | Monthly |
| F703 | Amundi Multi-Asset Portfolio AGG | UCITS | Monthly |
| GXDW | Global X Dorsey Wright Thematic Rotation | USA | Monthly |
| THRO | iShares U.S. Thematic Rotation Active | USA | Active / changing |
| XLSR | State Street US Sector Rotation | USA | Typically monthly |
| PDP | Invesco Dorsey Wright Momentum | USA | Quarterly |
| DWAS | Invesco Dorsey Wright SmallCap Momentum | USA | Quarterly |

**ETF di rotazione aggiunti:** GXDW, THRO, XLSR, PDP e DWAS. Il fetcher legge ancora CSV manuali da `data/manual/TICKER.csv`: il ticker è inserito nel monitor, ma i dati storici iniziano soltanto quando viene caricato il primo CSV holdings.

## Logica Movimenti Strategici

Una variazione di peso è classificata come **strategica** (non solo drift di mercato) quando supera **±1.5 punti percentuali** rispetto allo snapshot precedente.

## CFTC COT

Dati scaricati ogni venerdì dal report **Traders in Financial Futures (TFF)** — CFTC.gov.
Mercati monitorati: S&P 500, Nasdaq 100, Treasury 10Y, Treasury 2Y, Gold, Crude Oil, EUR/USD, Copper.
Categoria principale: **Leveraged Funds** (= CTA + Hedge Fund sistematici).

## Note Tecniche

- Le URL di fetch delle holdings sono hardcoded in `fetch_holdings.py`. Se un emittente cambia endpoint, aggiornare lì.
- Il fetch di F701/F703 usa justETF API — verificare periodicamente la disponibilità.
- MAGR usa l'endpoint iShares UK — può richiedere aggiustamento User-Agent.
- In caso di CORS issues su GitHub Pages, i dati vengono serviti dallo stesso repo (no fetch cross-origin).

* ACTEQ: inserito nel monitor. L'acquisizione automatica delle holdings Fineco deve essere validata separatamente; fino ad allora è supportato il caricamento CSV manuale. La frequenza di pubblicazione delle holdings deve essere verificata sulla fonte ufficiale.

## Movimenti importanti

Dashboard per filtrare rotazioni significative, ingressi e possibili uscite tra gli ultimi snapshot: [movimenti.html](movimenti.html). Soglie configurabili da 0,50 a 2 punti percentuali; snapshot parziali segnalati.

## Excel storico holdings

Workbook con un foglio per ETF, pesi storici per snapshot, variazioni in punti percentuali, nuove/assenti e riepilogo. Generato automaticamente dal workflow. File: [exports/MONITOR_ETF_Holdings.xlsx](exports/MONITOR_ETF_Holdings.xlsx). L'esecuzione produce anche un artifact scaricabile (conservato 90 giorni).

## Rotation Radar

Dashboard dedicata ai cinque ETF di rotazione: [apri Rotation Radar](rotation.html). Evidenzia nuovi ingressi, uscite da verificare, variazioni di peso e convergenza tra fondi.

## Allocation Activity Monitor (ETF-of-ETFs)

La pagina [Movimenti importanti](movimenti.html) legge l'analisi generata in `data/analysis/latest.json`.
Lo script `scripts/analyze_allocations.py` confronta gli ultimi due snapshot dei fondi multi-asset configurati in `data/monitor_universe.json` e stima il peso atteso di ogni posizione in assenza di ribilanciamento, applicando il rendimento di mercato del singolo ETF sottostante. La differenza tra peso osservato e peso atteso è `active_delta_pp`: una proxy del flusso decisionale del gestore, non la prova di un ordine eseguito.

**Regole di qualità:** entrate/uscite sono candidate solo quando entrambi gli snapshot appaiono completi; il drift corretto viene mostrato solo con copertura prezzi almeno dell'80% e almeno il 70% del peso precedente valorizzato. Se i prezzi non sono disponibili, il report mantiene il delta grezzo e lo marca come non corretto. Fonte prezzi: Yahoo Finance chart adjusted close.

Il workflow schedulato esegue l'analisi dopo l'acquisizione holdings. La lista dei fondi analizzati è configurabile in `data/monitor_universe.json`.

**Aggiornamento tecnico:** il calcolo del drift usa copertura ponderata per peso (non solo numero di simboli) e prova i suffissi di quotazione più comuni per gli ETF UCITS. Le posizioni prive di prezzo affidabile restano escluse dalla correzione, senza generare segnali artificiali.

## JPMorgan Strategic Allocation — monitoraggio ETF-of-ETFs

La famiglia JPM Strategic Allocation Active comprende tre portafogli UCITS ad accumulazione quotati anche a Borsa Italiana: JMAG (80% azioni / 20% obbligazioni), JMAM (60/40) e JMAC (20% azioni / 70% obbligazioni / 10% liquidità). Tutti hanno TER 0,35% e sono stati lanciati il 21 gennaio 2026. I pesi indicati sono allocazioni strategiche di riferimento, non vincoli che descrivono ogni snapshot.

La pagina [JPM Strategic](jpm.html) documenta il mandato, le holdings iniziali e le fonti. I tre fondi sono inseriti nell'universo di monitoraggio e nello script di acquisizione: il feed holdings usato è StockAnalysis/Finnhub (secondario), con data di portafoglio obbligatoria e controllo della somma dei pesi. Il confronto drift-adjusted è una proxy dell'attività di allocazione, non prova di un ordine. Fino a quando non si accumulano due snapshot omogenei per fondo, nessun alert viene prodotto.

## ACTEQ — dossier strategico

ACTEQ (Fineco AM Active Portfolios 100% Equity UCITS ETF, IE000CB2BST9) è un fondo di fondi a gestione attiva. Il supplemento ufficiale prevede rotazioni dell'asset allocation e gestione attiva dei pesi tra fondi sottostanti: è quindi un candidato prioritario per intercettare decisioni del gestore, non un buy-and-hold.

Il dossier [Dossier web ACTEQ](acteq.html) e [analisi completa](ACTEQ_ANALISI.md) documenta il mandato, i criteri quantitativi/qualitativi dichiarati, la concentrazione delle esposizioni osservate e i limiti dei dati disponibili. L'ultimo campione secondario reperito (30/11/2026) mostra 25 posizioni su 51; non è omogeneo con il vecchio top 10 del 24/11/2026. ACTEQ resta escluso dai segnali automatici finché non avremo almeno due snapshot completi e comparabili.
