# RAPTOR ETF MONITOR

Dashboard di monitoraggio holdings multi-asset, ETF di rotazione attiva e CFTC COT data.

## Struttura

```
monitor/
├── .github/workflows/fetch_holdings.yml   # GitHub Actions — fetch giornaliero
├── scripts/
│   ├── fetch_holdings.py                  # Fetcher Python
│   ├── build_index.py                     # Generatore index.json
│   └── analyze_allocations.py             # Analisi drift-corrected
├── data/
│   ├── index.json
│   ├── holdings/
│   └── analysis/latest.json
└── index.html
```

## Documentazione e dashboard

- [Movimenti importanti](movimenti.html): confronto delle variazioni di allocazione corrette per il drift di mercato.
- [Rotation Radar](rotation.html): rotazioni, ingressi/uscite e convergenze tra ETF.
- [Dossier ACTEQ](ACTEQ_ANALISI.md): mandato, criteri di selezione, concentrazione effettiva e stato dei dati.

## ACTEQ — priorità alta

ACTEQ (Fineco AM Active Portfolios 100% Equity UCITS ETF, IE000CB2BST9) è un fondo di fondi a gestione attiva. Il supplemento ufficiale prevede rotazioni dell'asset allocation e gestione attiva dei pesi tra fondi sottostanti. Per questo è un candidato prioritario del radar, non un buy-and-hold.

Il dossier ACTEQ documenta il processo di selezione dichiarato dal gestore e la lettura del portafoglio pubblicato al 30/11/2026. La rilevazione disponibile è parziale (25 posizioni su 51) e non omogenea con il vecchio snapshot Investing.com del 24/11/2026. ACTEQ resta quindi escluso dai segnali automatici finché non saranno disponibili almeno due snapshot completi e comparabili.

## Allocation Activity Monitor (ETF-of-ETFs)

Lo script `scripts/analyze_allocations.py` confronta gli ultimi due snapshot dei fondi configurati in `data/monitor_universe.json` e stima il peso atteso in assenza di ribilanciamento applicando il rendimento dei singoli ETF sottostanti. `active_delta_pp` è una stima dell'attività di allocazione, non la prova di un ordine eseguito.

Le entrate/uscite sono candidate solo quando gli snapshot appaiono completi. Il drift corretto è mostrato solo con copertura prezzi almeno dell'80% e almeno il 70% del peso precedente valorizzato. Le posizioni prive di prezzo affidabile restano escluse dalla correzione.

## Nota metodologica

Il monitor deve distinguere:
1. variazioni dei pesi dovute al mercato (price drift);
2. ribilanciamenti meccanici;
3. decisioni attive del gestore;
4. sostituzioni di ETF/listing che non rappresentano una nuova esposizione economica.

Le segnalazioni sono indicatori da verificare sulle fonti del gestore, non prove di transazioni.
