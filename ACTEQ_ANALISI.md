# ACTEQ — dossier di monitoraggio

**Fondo:** Fineco AM Active Portfolios 100% Equity UCITS ETF  
**Ticker:** ACTEQ · **ISIN:** IE000CB2BST9  
**Lancio:** 20 giugno 2025 · **TER:** 0,70% · **Valuta:** EUR · **Accumulo**  
**Gestione:** attiva, approccio fund-of-funds.

## Perché è rilevante per MONITOR

ACTEQ non è un semplice ETF buy-and-hold: il supplemento ufficiale dichiara che il gestore ruota l'asset allocation in funzione delle condizioni di mercato e gestisce attivamente i pesi tra i fondi sottostanti. È quindi uno dei fondi più interessanti del radar MONITOR.

## Regole di gestione dichiarate

Fineco AM seleziona e monitora i fondi sottostanti con un processo quantitativo e qualitativo. I criteri quantitativi citati nel supplemento sono:

- rendimenti corretti per il rischio;
- consistenza della performance e correlazione rispetto al benchmark/mercato;
- cattura dei rialzi e dei ribassi (up/down market capture);
- active share;
- tracking error;
- costi/expense ratio.

La parte qualitativa include analisi del processo e del team, incontri e conference call con i gestori, visite e analisi della documentazione legale. Vengono inoltre considerate liquidità, rischio e impatto sul portafoglio. Il gestore può preferire fondi sui quali dispone di maggiore controllo del rischio.

**Implicazione per MONITOR:** non dobbiamo cercare soltanto rotazioni geografiche. Dobbiamo rilevare sia cambi di peso tra fondi, sia sostituzioni di ETF/provider, sia cambi di esposizione effettiva dopo look-through.

## Vincoli e flessibilità

Il supplemento del 3 giugno 2025 prevede:
- fino al 100% in fondi con esposizione azionaria globale;
- fino al 10% in fondi obbligazionari;
- fino al 15% in strategie alternative/absolute return;
- fino al 10% in fondi monetari;
- possibilità di detenere liquidità/depositi e utilizzare derivati per investimento, copertura e riduzione del rischio.

Le percentuali sono limiti di mandato e non vanno sommate come target obbligatori. L'allocazione può ruotare nel tempo. Non è previsto un benchmark da replicare.

## Lettura del portafoglio osservato

### Snapshot secondario al 30 novembre 2026

StockAnalysis, che attribuisce i dati a Finnhub, mostra **25 posizioni su 51**. I primi 17 strumenti elencati sono ETF; gli altri sono prevalentemente poste di liquidità, crediti e costi. Il campione ETF visibile è il seguente:

| Esposizione / gruppo | ETF visibili | Peso aggregato |
|---|---|---:|
| S&P 500 | SP5C, XDPU, CSPX, SPXS | 42,78% |
| MSCI World | MWRD, XDWD, SWDA | 30,25% |
| Emergenti | EIMI | 10,79% |
| Europa | MEUD, SMEA | 8,84% |
| Giappone | IJPA | 3,19% |
| Pacifico ex Giappone | CPXJ | 1,39% |
| Tematici | DOCT, ECOM, RENW, BCHN | 3,03% |

I pesi aggregati sono calcolati sommando i pesi pubblicati per i singoli ETF visibili; possono differire marginalmente dal 100% per arrotondamenti e poste non-ETF.

### Cosa emerge

1. **Concentrazione USA significativa.** Il 42,78% è allocato direttamente in quattro ETF S&P 500. A questo si aggiunge l'esposizione USA già contenuta nei tre ETF MSCI World. Il peso economico USA effettivo è quindi sensibilmente superiore al 42,78%.
2. **Duplicazione degli indici.** La presenza contemporanea di ETF Amundi, Xtrackers, iShares e Invesco sullo stesso indice non equivale a diversificazione geografica: in larga parte replica esposizioni sottostanti sovrapposte. Potrebbe riflettere una scelta di provider, share class, liquidità o implementazione; non possiamo ancora stabilirne la ragione.
3. **Emergenti presenti ma non dominanti.** EIMI pesa il 10,79% nello snapshot osservato.
4. **Satellite tematici piccoli.** Healthcare technology, e-commerce/logistica, clean energy e blockchain sommano circa il 3,03%.
5. **Non è un portafoglio statico.** Il mandato consente rotazioni e modifiche attive; la fotografia di un singolo giorno non descrive il processo decisionale.
6. **Normalizzazione ticker necessaria.** Nello snapshot del 24/11 Investing.com compariva LYP7 per Amundi Core S&P 500 Swap; il campione del 30/11 usa SP5C per un ETF con denominazione simile. Prima di classificarlo come sostituzione bisogna confrontare gli ISIN: potrebbe essere un listing/ticker alternativo dello stesso strumento.

## Qualità dei dati e decisione operativa

- Snapshot repository 24 novembre 2026: top 10 da Investing.com, esplicitamente parziale.
- Snapshot secondario 30 novembre 2026: 25 posizioni su 51, fonte StockAnalysis/Finnhub.
- Le due fotografie hanno date e fonti differenti: **non vanno confrontate come se fossero una serie omogenea**.
- ACTEQ resta escluso dai segnali automatici di drift-adjusted finché non si ottengono almeno due snapshot completi e comparabili.
- Non dichiarare ingressi/uscite sulla base di un top 10 o di un estratto parziale.

### Sviluppo richiesto per il monitor

1. Ottenere la lista completa delle 51 posizioni con data di riferimento e fonte coerente, preferibilmente dal gestore.
2. Archiviare snapshot con data di portafoglio distinta dalla data di download.
3. Normalizzare i ticker/listing (es. SP5C/LYP7) e identificare gli indici replicati, per non scambiare una diversa quotazione dello stesso ETF per una nuova posizione.
4. Calcolare il look-through per area geografica, paese, indice, settore e fattore.
5. Stimare il drift di mercato prima di classificare una variazione come decisione attiva.
6. Segnalare le modifiche persistenti e materiali, non il rumore giornaliero.

**Stato:** fondo strategicamente interessante; dati holdings attuali insufficienti per segnali automatici affidabili. Priorità alta di acquisizione dati.

## Fonti

- [Supplemento ufficiale Fineco AM del 3 giugno 2025](https://images.fineco.it/cms/mail/immagini/2025/docs/FINECO-AM-ACTIVE-PORTFOLIOS-100EQUITY-UCITS-ETF.pdf)
- [Pagina prodotto Fineco AM](https://finecoassetmanagement.com/it/archives/products/fineco-am-active-portfolios-100-equity-ucits-etf)
- [Scheda Borsa Italiana](https://www.borsaitaliana.it/borsa/etf/scheda/IE000CB2BST9-ETFP.html?lang=it)
- [Snapshot holdings StockAnalysis/Finnhub](https://stockanalysis.com/quote/bit/ACTEQ/holdings/)
- [Holdings Investing.com](https://www.investing.com/etfs/acteq-holdings)
