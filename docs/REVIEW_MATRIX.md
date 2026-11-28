# Matrice delle 100 verifiche incrociate

Le righe identificano le dieci responsabilità di sviluppo. Ogni colonna
identifica una funzione indipendente di revisione. Ogni cella è una verifica
distinta. Il suo identificatore unisce riga e colonna, per esempio Evoluzione/R4.

| Ruolo | R1 Algoritmo | R2 Scienza | R3 Dati | R4 Generalizzazione | R5 Sicurezza | R6 Risorse | R7 Regressioni | R8 Licenze e privacy | R9 Riproducibilità | R10 Integrazione |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Architettura | Contratti tipizzati | Valutatore separato | Provenienza lungo gli strati | Contratti indipendenti dal dominio | Superficie I/O chiusa | Picco RSS per strato | Versioni compatibili | Inventario dipendenze | Revisione sorgenti fissata | CLI e servizio equivalenti |
| Ricerca AI | Ipotesi falsificabili | Risultati attribuiti | Origine dataset pubblicati | Limiti di trasferibilità | Fonti dei modelli | Costo per prova | Risultati negativi registrati | Licenze paper e codice | Protocollo predefinito | Ipotesi eseguibili nel runner |
| Sintesi | Validazione operandi | Spazio delle ipotesi | Separazione input e label | Copertura di nuove forme | Programma privo di primitive I/O | Limiti operazioni per input | Rifiuto schema incompatibile | Provenienza delle proposte | SHA dei candidati | Serializzazione round trip |
| Evoluzione | Dominanza Pareto | Controlli a budget fisso | Holdout escluso dalla ricerca | Diversità e stagnazione | Deduplicazione delle offerte | Conteggio proposte ed esecuzioni | Replay a seed fisso | Riuso delle varianti autorizzato | Genitori registrati | Arresto al budget |
| Classificatori | Predizione e soglie | Ablazione a fattore singolo | Suite priva di contaminazioni | Valutazione su distribuzione spostata | Confidenza e input anomali | Dimensione e latenza | Compatibilità artefatti | Licenze modello e dati | Controllo versioni e metriche | Inferenza locale standalone |
| GIS | Coerenza CRS/datum | Ground truth indipendente | Metadati e attribuzioni | Separazione spaziale | Integrità snapshot | Costi acquisizione/cache | Giunti e duplicati | Condizioni di redistribuzione | Coordinate e checksum | Export GIS interoperabile |
| Geometria 3D | Anelli e facce validi | Misura errore altimetrico | Fonti per attributo | Tipologie edilizie diverse | Limiti geometria | Peso e LOD | Topologia e clipping | Licenze mesh e ortofoto | Golden tile | Import e resa Cesium |
| Sicurezza | Aritmetica a limiti chiusi | Modellazione minacce | Controllo accesso dataset | Configurazioni per OS | Isolamento OS verificato | Timeout e cleanup | Nessuna estensione dei permessi | Segreti e dati personali esclusi | Log leggibili senza segreti | Loopback e contratti di fiducia |
| Prestazioni | Coerenza output profilato | Confronti ripetuti | Cache fredda e calda | Carichi e morfologie | Stress sotto limiti | Tempo CPU e RSS | Soglie P95 | Dati sintetici condivisibili | Ambiente e versioni fissati | Quote per job |
| Integrazioni | Coerenza API e artefatto | Smoke riproducibile | Fixture documentate | Fallback disattivabile | Caller e server separati | Rate limit e code | Rollback senza sovrascrittura | Dati e segreti fuori dai log | SHA e prove del consumer | Test dei progetti consumatori |

Le verifiche ancora aperte si chiudono con ricevuta contenente identificatore,
SHA, revisore effettivo, ambiente, comando, esito ed evidenza. Le prove già
eseguite sono registrate in [PROGRESS.md](PROGRESS.md), [GEO.md](GEO.md) e
[BENCHMARKS.md](BENCHMARKS.md). Questa matrice definisce le verifiche da eseguire.

## Evidenza parziale: contorni naturali

Geometria 3D/R1 e Geometria 3D/R6: revisore effettivo
/root/review_topology, 28 novembre 2026. Il comando
`python -m benchmarks.topology_review` replica controlli su anelli, predicati
numerici e budget. Ricevute: benchmarks/results/topology-review-v1.json e
benchmarks/results/scaffaiolo-topology-v1.json, con hash del codice revisionato.
L'evidenza copre contorni esterni planari; non chiude le celle per mesh, fori,
relazioni o topologia fra oggetti. Le altre verifiche rimangono aperte.

## Evidenza parziale: multipoligoni e bosco

Geometria 3D/R1, GIS/R3 e Sicurezza/R6: /root/review_natural_relations,
28 novembre 2026. Il verificatore benchmarks/multipolygon_review.py controlla
geometria, membership, provenienza e budget; ricevute con hash dei sorgenti in
benchmarks/results/multipolygon-review-v1.json e natural-multipolygon-v1.json.
I riscontri browser comprendono coordinate/connettività, attribuzione e fori.
La verifica sui poligoni con fori è sintetica; il bosco ha sei ways reali.
Le celle complete rimangono aperte per accuratezza geografica, interazioni fra
feature, isolamento OS e risorse multipiattaforma non ancora verificati.
