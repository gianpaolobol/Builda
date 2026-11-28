# Avanzamento 28 novembre 2026

| Fase | Stato e prova |
| --- | --- |
| 1 | Ricognizione pubblica e matrice WorldCraft. Sorgente non reperito, post Instagram non osservato. |
| 2 | Moduli centrali di Arnis e Arnis-gen letti a commit fissati. Audit integrale e benchmark nativo aperti. |
| 3 | Registro comparativo e confronto sperimentale con cinque strategie e due riferimenti supervisionati. |
| 4 | Prototipo Python con schema chiuso, classificatore a soglia, evoluzione, valutazione, SQLite, API, CLI ed export. Test unitari e integrazione locale. |
| 5 | Acquisizione CTC/DTM verificata. Diagnostica su nove blocchi con 285 unità di test, MAE da 7,922 a 7,438 m. Guadagno 6,10%, inferiore alla soglia 20%. |
| 6 | Gate sintetico superato. Soglie definitive, coorte GIS riservata, RAM e costi comparabili ancora da verificare. |
| 7 | Revisione assistita da due proponenti Work reali e replay a parità di budget. Worker Forgia locale provato in [Forgia #62](https://github.com/gianpaolobol/Forgia/pull/62). Routing live, costi e code distribuite aperti. |
| 8 | Adattatore offline GeoJSON versionato verificato, con precedenza al valore misurato. Verifica del ramo di riferimento World Explorer. |
| 9 | Calibrazione sintetica indipendente dal GIS. Integrazioni specifiche Pianta Libera, Catasto Italia e Stampa 3D aperte. |
| 10 | Rilascio V1 bloccato sui gate geografico, provider, sicurezza OS, accessibilità multipiattaforma e scalabilità. |

Controlli locali con `python -m unittest discover -s tests -v`. Revisione indipendente
sul primo checkpoint con 56 esecuzioni, spike di persistenza SQLite concorrente e
replica CLI/API. Il confronto finale a regole isolate include ricombinazione per
entrambi i rami evolutivi ed è registrato in [BENCHMARKS.md](BENCHMARKS.md). La CI
è configurata per Linux, macOS e Windows. Il controllo di ogni sistema richiede
la ricevuta del relativo job. Metriche storiche di difetti e tempi di correzione
indisponibili al primo checkpoint.

Il primo job Windows ha rilevato un handle SQLite aperto nel test. La correzione
chiude esplicitamente la connessione dopo la lettura. La
[matrice delle 100 verifiche](REVIEW_MATRIX.md) registra i controlli previsti.
