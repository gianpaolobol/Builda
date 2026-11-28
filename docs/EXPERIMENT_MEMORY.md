# Memoria degli esperimenti

Ogni esecuzione valida apre un journal SQLite con un ID, versione dei dati,
seed, budget, baseline e hash dei file Python del pacchetto. Il journal salva
ogni candidato prima della valutazione e ne aggiorna il punteggio alla fine.
Rifiuti e duplicati sono conservati. La ricevuta finale e lo stato completed
vengono confermati nella stessa transazione. Le tabelle runs e attempts restano
compatibili con i chiamanti preesistenti.

```sh
python -m builda run calibration --database experiments.sqlite --budget 64
python -m builda history --database experiments.sqlite --limit 20
python -m builda inspect ID --database experiments.sqlite
```

| Stato | Significato |
| --- | --- |
| unfinished | Esecuzione aperta senza conclusione registrata. Può essere attiva oppure interrotta bruscamente. |
| failed | Eccezione intercettata durante l'esecuzione. Il tipo è registrato. |
| interrupted | Interruzione Python intercettata, compresi KeyboardInterrupt e SystemExit. |
| completed | Ricevuta finale e candidati finali confermati in SQLite. Il campo accepted esprime il gate di qualità separato. |
| legacy | Ricevuta di un database precedente all'introduzione del journal. |

La lettura usa SQLite in sola lettura e lascia assente un file inesistente.
I nuovi esperimenti aggiungono le tabelle senza cambiare i record precedenti.
Con processi concorrenti gli ID indipendenti mantengono separati i tentativi.
Il database deve risiedere in un filesystem con le garanzie di locking e
durabilità richieste da SQLite.

Gli esperimenti incompleti sono ispezionabili. La ripresa automatica dal punto
di arresto, comprensiva di stato RNG e popolazione, resta da implementare.
Se un processo termina durante una valutazione, l'ultimo candidato può rimanere
evaluating. Il journal conserva solo il tipo dell'eccezione per i fallimenti,
mentre il chiamante locale può osservare i dettagli tramite la propria console.

L'hash code_sha256 identifica i file .py del pacchetto installato. Il campo
git_revision conserva lo SHA dichiarato dal chiamante quando disponibile.
Le dipendenze, la versione Python e l'ambiente restano parte del manifesto di
benchmark. Il salvataggio incrementale aggiunge I/O a ogni proposta, che entra
nel tempo della ricerca. I tempi storici anteriori al journal richiedono questa
distinzione nel confronto.
