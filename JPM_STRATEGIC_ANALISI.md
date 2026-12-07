# JPMorgan Strategic Allocation Active UCITS ETF — dossier MONITOR

**Famiglia:** JPMorgan Strategic Allocation Active UCITS ETF (Ireland)  
**Lancio:** 21 gennaio 2026 · **TER:** 0,35% · **Valuta:** EUR · **Accumulo**  
**Quotazione:** Borsa Italiana, Deutsche Börse e SIX.

## I tre portafogli

| Ticker | ISIN | Profilo strategico di riferimento | Ruolo nel monitor |
|---|---|---:|---|
| JMAG | IE000MVWFDH1 | 80% azioni / 20% obbligazioni | crescita |
| JMAM | IE000TWAN2K7 | 60% azioni / 40% obbligazioni | bilanciato |
| JMAC | IE000FASRFS4 | 20% azioni / 70% obbligazioni / 10% liquidità | conservativo |

I target sono benchmark/allocazioni strategiche di riferimento; non sono da confondere con la composizione effettiva del portafoglio in una data specifica. La strategia è un ETF di ETF: usa ETF attivi JPM come componenti e prevede un processo disciplinato di ribilanciamento strategico regolare. Il monitor deve quindi distinguere il drift dei prezzi dalle variazioni di peso degli ETF sottostanti.

## Perché è rilevante

A differenza di un portafoglio buy-and-hold, qui l'oggetto principale è il cambiamento della combinazione di ETF sottostanti: passaggi tra azionario e obbligazionario, sostituzioni di componenti, variazioni di peso tra fondi azionari globali/USA/Europa/emergenti e fondi obbligazionari governativi/aggregate/credito.

La famiglia va analizzata separatamente da ACTEQ. ACTEQ è un fondo di fondi azionario Fineco con mandato e criteri diversi; non si devono mescolare le due serie.

## Baseline holdings individuate

Le fonti secondarie StockAnalysis/Finnhub riportano le seguenti date di portafoglio:

- JMAG: 31 ottobre 2026.
- JMAM: 31 agosto 2026.
- JMAC: 31 agosto 2026.

I dati sono archiviati come snapshot distinti in `data/holdings/{TICKER}/YYYY-MM-DD.json`. Le date non sono simultanee tra i tre fondi e non vanno confrontate trasversalmente come se fossero una fotografia unica.

### Lettura iniziale

**JMAG:** la parte principale è distribuita tra JPM Global Research Enhanced Equity, JPM US Research Enhanced Equity, JPM Global Aggregate Bond, US Value, Emerging Markets, US Growth ed Europe Research Enhanced. Il portafoglio osservato è coerente con un profilo growth, ma non coincide meccanicamente con il target 80/20 per effetto di componenti e classificazioni.

**JMAM:** combina Global Aggregate Bond e Global/US Research Enhanced Equity con fondi obbligazionari corporate/global government, high yield e componenti azionarie regionali. La struttura osservata è più bilanciata e con una presenza obbligazionaria più articolata.

**JMAC:** le prime posizioni sono Global Government Bond, Global Aggregate Bond e Global IG Corporate Bond, seguite da componenti azionarie globali e da obbligazioni euro a breve/ultra-short. La composizione è coerente con il profilo conservativo.

## Metodo MONITOR

1. Archiviare ogni file holdings con la **data di riferimento dichiarata dalla fonte**, non con il giorno di download.
2. Identificare i componenti tramite ticker e, quando disponibile, ISIN; evitare falsi ingressi/uscite dovuti a ticker diversi per la stessa share class.
3. Stimare il rendimento di mercato dei singoli ETF sottostanti nel periodo.
4. Confrontare il peso effettivo con il peso atteso in assenza di trading: il residuo `active_delta_pp` è una proxy del ribilanciamento.
5. Mostrare separatamente variazione grezza, residuo corretto per il drift e copertura prezzi.
6. Dichiarare nuovi ingressi/uscite solo quando gli snapshot sono completi e comparabili.

**Soglie di lettura:** il cruscotto Movimenti importanti consente di filtrare da 0,50 punti percentuali; la soglia è un filtro di attenzione, non una conferma di trade. Per considerare un movimento robusto richiedere coerenza tra più rilevazioni e copertura prezzi sufficiente.

## Primo esito quantitativo (snapshot 31 ottobre 2026)

- **JMAM:** confronto 31/08 → 31/10; copertura prezzi 99,7%; drift adjustment disponibile. Le variazioni grezze più visibili sono JGIE (+0,36 punti) e JEEM (-0,40 punti), ma i residui corretti sono rispettivamente circa -0,12 e -0,05 punti: compatibili soprattutto con il drift dei prezzi, non con una rotazione materiale.
- **JMAC:** confronto 31/08 → 31/10; copertura prezzi 99,6%; drift adjustment disponibile. Non emerge una variazione materiale alla soglia di 0,50 punti.
- **JMAG:** un solo snapshot (31/10); nessun segnale fino alla seconda rilevazione.

Questa prima lettura non conferma movimenti attivi significativi tra agosto e ottobre per JMAM e JMAC. È un esito del monitor, non una previsione né una raccomandazione.

## Limiti attuali

- Le holdings sono ottenute da StockAnalysis/Finnhub, fonte secondaria che dichiara di derivare i dati holdings dagli emittenti. Non è un feed ufficiale JPM. L'ultimo snapshot disponibile al momento della verifica è del 31/10/2026, quindi non va presentato come portafoglio corrente al 7 dicembre.
- Le baseline iniziali erano disomogenee; il fetch automatico ha ora acquisito per tutti e tre i fondi uno snapshot del 31 ottobre 2026. JMAM e JMAC dispongono anche della baseline del 31 agosto; JMAG ha un solo snapshot e resta in attesa della seconda data. Il confronto operativo resta per singolo fondo.
- Il feed automatico salva soltanto una tabella con data e holdings riconoscibili; se data, intestazioni o numero di posizioni non superano i controlli, rifiuta lo snapshot.
- I ticker di quotazione dei componenti sono normalizzati quando il mercato è dichiarato; i simboli privi di prezzo restano esclusi dal calcolo drift, senza sostituire i dati mancanti con zero.
- Non sono ancora prodotti segnali operativi finché ogni fondo non dispone di almeno due snapshot omogenei e la copertura prezzi è sufficiente.

## Fonti

- [JPMorgan JMAG — pagina ufficiale](https://am.jpmorgan.com/it/it/asset-management/adv/products/jpm-strategic-allocation-growth-active-ucits-etf-eur-acc-ie000mvwfdh1)
- [JPMorgan JMAM — pagina ufficiale](https://am.jpmorgan.com/it/it/asset-management/adv/products/jpm-strategic-allocation-moderate-active-ucits-etf-eur-acc-ie000twan2k7)
- [JPMorgan JMAC — pagina ufficiale](https://am.jpmorgan.com/pt/en/asset-management/institutional/products/jpm-strategic-allocation-conservative-active-ucits-etf-eur-acc-ie000fasrfs4)
- [JPMorgan product list 2026 — ISIN, benchmark e TER](https://am.jpmorgan.com/content/dam/jpm-am-aem/emea/regional/en/regulatory/product-list/etf-product-list-emea.pdf)
- [JMAG holdings — StockAnalysis/Finnhub](https://stockanalysis.com/quote/etr/JMAG/holdings/)
- [JMAM holdings — StockAnalysis/Finnhub](https://stockanalysis.com/quote/bit/JMAM/holdings/)
- [JMAC holdings — StockAnalysis/Finnhub](https://stockanalysis.com/quote/bit/JMAC/holdings/)

*Aggiornato il 7 dicembre 2026. Le holdings storiche sono fotografie secondarie datate, non una raccomandazione d'investimento.*
