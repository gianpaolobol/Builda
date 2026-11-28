# Builda

Leggere MASTER_PLAN, ARCHITECTURE, BENCHMARKS, ACCEPTANCE_CRITERIA e PROGRESS in docs.
Aggregare modifiche verificabili in PR. Prima delle misure fissare dataset,
budget, soglie e confronti. Il valutatore e il test finale sono responsabilità
distinte dal generatore. Un candidato può modificare soltanto i campi ammessi dal
contratto. Eseguire i candidati come dati, mai tramite eval, shell o interpreti
generici. Nessun segreto, input cliente o codice terzo non verificato nei commit.
Usare fixture sintetiche nella CI ed esplicitare quali revisioni sono realmente avvenute.

## Sviluppo territoriale e build finali

Il mandato comprende orografia, acque interne, boschi, habitat, flora, micologia,
fauna, insetti, avifauna, patrimonio storico e culturale e contesti montani,
appenninici e alpini. Per ciascun dato conservare fonte, data, copertura,
licenza e natura osservata, derivata o inferita. Le osservazioni di specie
richiedono riferimenti spazio-temporali. Le stime di habitat devono mantenere
una propria etichetta esplicita.

Regola trasversale del titolare del 28 novembre 2026. Completare il lotto
funzionale con test locali gratuiti, revisione incrociata e correzioni.
Congelare candidato, SHA, dipendenze, backup, evidenze e gate. Verificare quota
effettiva e autorizzazioni prima di coordinare una build finale per piattaforma
e candidato. Riutilizzare gli artefatti identici. Le eccezioni native richiedono
motivazione tecnica, assenza di alternativa locale e quota gratuita verificata.
Il gate successivo comprende collaudo fisico e store quando applicabili.
La CI Builda è ad avvio manuale sul candidato congelato.

## Checkpoint cumulativo

Il ramo cumulativo di consegna è integration/builda-mvp, PR #1. Conservare i
rami dei lotti e le ricevute. Dopo test e revisione aggiornare il ramo
cumulativo tramite fast-forward con controllo dello SHA atteso, verificando
prima eventuali aggiornamenti concorrenti. La promozione su main richiede
il superamento dei relativi gate. Il push di checkpoint non avvia build.
