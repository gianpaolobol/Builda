# Criteri di accettazione

| Controllo | Soglia e prova |
| --- | --- |
| MVP sintetico | Almeno 20% di riduzione MAE rispetto alla baseline in ciascun problema; cinque seed dichiarati e almeno quattro successi per ciascun problema. Smoke con distribuzione nota. |
| Riproducibilità locale | Stesso SHA dati, candidato e MAE per stesso seed/sorgente, esclusi ID esecuzione e tempi. Richiedere regressione CI per i tre sistemi. |
| Bologna e benchmark definitivo | Prima di aprire il test fisso definire soglie approvate per IoU, MAE altezze e quote, semantica, topologia, runtime, RAM e output. Stabilire campioni/potenza statistica sulla sola validazione. |
| Sicurezza | Schema chiuso e senza I/O per DSL, accesso locale. L'eventuale esecuzione di codice richiede prova di isolamento OS, audit e terminazione sotto limiti. |
| Integrazioni | Forgia con esecuzioni reali e budget verificati; World Explorer facoltativo con CI e feature flag; una prova end-to-end non geografica e rollback per versione immutabile. |
| V1 | Licenze e provenienza, benchmark sigillato, risorse misurate, QA multipiattaforma, installazione ripetibile, audit indipendente, regressione completa e validazione su morfologie diverse. |

Le 100 verifiche previste derivano dall'incrocio delle dieci responsabilità di
sviluppo con le dieci di revisione del mandato. Ogni futura ricevuta richiede
revisore, SHA, riproduzione, evidenza, esito e data. Una voce vuota rimane aperta.
