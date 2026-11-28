# Architettura

Python 3.11+ permette di avviare la ricerca con dipendenze runtime zero. Valutare
Rust dopo aver profilato scansione delle geometrie e serializzazione su dati reali.

- **Contratti**  Problema, split, baseline e soglia definiti dal repository. Candidate
  serializzate interoperabili con massimo otto pesi, bias e un classificatore a soglia.
- **Sintesi**  Mutazioni su coefficienti e regole, ricombinazione di vettori ammessi.
  La ricerca deduplica per hash, registra i genitori e conserva classi di complessità.
- **Valutazione**  Il valutatore applica MAE e controlli di tipo. Sviluppo orienta la
  ricerca, validazione sceglie il campione, holdout confronta solo baseline e campione.
- **Memoria**  Journal SQLite incrementale, con tentativi salvati prima della
  valutazione. Ricevuta finale e stato completato atomici. Esperimenti interrotti
  ispezionabili, con ripresa automatica ancora aperta. Dettagli in EXPERIMENT_MEMORY.md.
- **Contenimento**  I programmi sono dati senza I/O e il costo per esempio è limitato
  dal contratto. Il wrapper HTTP è locale. Un sandbox OS per programmi arbitrari
  e il sistema di quote distribuite sono gate futuri.
- **Promozione**  Il risultato accettato può essere esportato come JSON versionato.
  Il chiamante seleziona esplicitamente l'artefatto, anche per tornare al precedente.
