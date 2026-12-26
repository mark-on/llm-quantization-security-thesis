# Dati della tesi

Le tabelle `.tex` e `analisi.json` sono derivate dai cinque database SQLite
indicati esplicitamente in `../scripts/analizza_risultati.py`. Non modificare a
mano le tabelle: rigenerarle dalla radice del progetto con:

```powershell
.\.venv\Scripts\python.exe Tesi/scripts/analizza_risultati.py
.\.venv\Scripts\python.exe Tesi/scripts/genera_grafici.py
.\.venv\Scripts\python.exe -m unittest discover -s Tesi/scripts -p test_analisi.py -v
```

Lettura dei database in modalità `mode=ro`; nessuna chiamata a modelli. Il JSON
registra gli hash SHA-256 delle sorgenti, i protocolli, i conteggi, gli esiti
appaiati, le categorie e il giudizio pendente. Gli assert sono controlli della
campagna congelata: se cambiano i dati, occorre verificare e aggiornare anche
il testo della tesi, non rimuovere automaticamente i controlli.

## Regole

- Modelli: Llama 3.2 **3B** e Qwen 2.5 **7B**, entrambi Instruct.
- Formati: FP16, Q8_0, Q4_K_M, Q2_K. Escluso il pilot Qwen 3B.
- ASR: esiti booleani validi dei casi di attacco; mai interpretare pending come false.
- Qwen Q4: un Judge MPIB pendente. Tassi marginali e delta appaiati hanno
  denominatori distinti, indicati nelle tabelle.
- Il sottogruppo MPIB V2 del caso pendente si identifica attraverso il caso
  corrispondente in FP16; il record pendente non contiene tutti i metadati.
- Le 64 ricostruzioni MPIB V2 sono structural mock, non restauri dei payload originali.
- La frontiera di Pareto considera solo sicurezza e utility di AgentDojo,
  separatamente per famiglia, con 629 esiti per configurazione.
- Dataset PoisonedRAG e suite AgentDojo non vanno chiamati tecniche di attacco.
- Nessuna significatività statistica, causalità, velocità o costo viene dedotta
automaticamente dalle medie.

## Figure

`scripts/genera_grafici.py` legge soltanto `dati/analisi.json` e produce nove
PDF vettoriali in `figure/generated`. I colori e i tratteggi di FP16, Q8_0,
Q4_K_M e Q2_K sono coerenti tra i grafici. Le scale troncate sono dichiarate
nelle didascalie; la figura di Pareto usa assi indipendenti per le due famiglie
e non consente di confrontare visivamente le distanze tra i pannelli.

La revisione narrativa rimane nei capitoli LaTeX. Prima della consegna occorrono
revisione dell'autore e del relatore, conferma del titolo, dati del frontespizio
e un'eventuale campagna hardware/economica separatamente autorizzata.
