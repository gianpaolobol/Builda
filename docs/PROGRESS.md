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

## Lotto territoriale e regressione robusta

Checkpoint precedente verificato in GitHub a 177ebb7, PR #2. Esteso il mandato
con docs/TERRITORY_SCOPE.md per orografia, boschi, acque, habitat, micologia,
flora, fauna, insetti, avifauna e contenuti storici/culturali. Aggiornate le
istruzioni dell'automazione dedicata conservando il piano completo.

Implementate proposte LAD locali opzionali e confronto sugli stessi sei blocchi
di sviluppo, con tempo di fitting separato dalla ricerca. MAE 6,380 m contro
6,292 m precedente. Esito negativo documentato, variante sperimentale. Il test
finale storico resta escluso da questi comandi. Suite locale 18 test superati.
Revisione separata della separazione dei dati, del budget e dei limiti numerici.

Recepita la regola del titolare sulle build finali. Workflow Builda ad avvio
manuale. Questo lotto usa esclusivamente verifiche locali e conserva la
mancanza di una nuova prova sui tre sistemi. Restano aperti dati indipendenti
per nuove prove GIS e implementazioni dei livelli naturali e culturali.

## Lotto terreno appenninico

Parent pubblicato 105107f, PR #3. Aggiunti lettore di griglie metriche,
mesh triangolare con provenienza e comando terrain della CLI. Primo campione
reale presso Corno alle Scale, DTM regionale 5 m, 1024 quote e 1922 triangoli.
Snapshot derivato CC BY 4.0 incluso con attribuzione e ricevuta. Conservazione
delle quote esatta. Datum verticale e rilievo di origine locale da verificare.
La prova dimostra il trasferimento raster-mesh e richiede ulteriori misure
per valutare qualità territoriale e resa nel consumer.

23 test locali superati. Revisione indipendente su geometrie, nodata, giunti,
limiti e corrispondenza col GeoTIFF. I rami Forgia #62 e World Explorer #54
sono invariati rispetto ai riferimenti 8781ae0 e f6eb03d verificati dal vivo.
Nessuna nuova build. Nuove prove Windows/macOS e renderer globale aperte.
Istruzioni e ricevuta in docs/TERRAIN.md.

## Lotto memoria incrementale e fonti naturali

Parent 43793b5, PR #4. Aggiunto journal SQLite con tentativi persistiti prima
della valutazione, stato conclusivo atomico e comandi CLI history/inspect.
Gli esperimenti precedenti rimangono leggibili. Le ricevute includono
l'hash dei sorgenti Python installati. Esperimenti interrotti ispezionabili,
ripresa automatica di popolazione e RNG ancora aperta.

27 test locali superati. Revisione indipendente con sei esecuzioni concorrenti,
384 tentativi, controllo FK, migrazione reale dello schema e rollback di un
errore forzato nella transazione finale. Sei confronti sul motore precedente
concordano su programmi, metriche e accettazione. Il journal aggiunge I/O
misurato dal revisore, circa 15% sul piccolo campione locale. Corretta la
coerenza delle query di lettura tramite transazione esplicita.

Conservate due interrogazioni reali CC BY 4.0 del DBTR regionale per bosco e
acqua nell'area appenninica. Attributi, date e hash in docs/NATURAL_LAYERS.md.
Le risposte WMS hanno geometria null. Poligoni, collegamento alla mesh e
verifica dell'attualità territoriale restano aperti. Le fonti naturali non
contengono osservazioni puntuali di fauna o funghi.

Rami di integrazione Forgia #62 e World Explorer #54 verificati invariati ai
riferimenti 8781ae0 e f6eb03d. Verifiche solo locali, build finali ancora nel
gate previsto dal titolare.

## Lotto GLB del terreno

Parent pubblicato e52a345, PR #5. Aggiunto export glTF 2.0 binario da griglia
validata con coordinate metriche locali, normali, provenienza, CRS, datum,
origine e hash. L'output binario usa indici uint32 anche oltre 65.535 vertici.
Comando CLI terrain --glb con protezione dell'output esistente.

31 test Python locali superati. Revisione indipendente della decodifica,
30 campioni casuali con vuoti e caso massimo, 100% delle 1024 coordinate del
campione Corno conservate nell'export GLB. File di 49.252 byte riproducibile.
Prova reale Chromium/Cesium riuscita nel frame locale con lettura framebuffer.
Verifica Khronos ufficiale, posizionamento globale e adattatore dell'app
World Explorer rimangono aperti. Il datum del campione resta non verificato.

Il caso massimo locale produce circa 3,16 MB, tempo 0,457 s e picco RSS del
processo 89.740 KiB nella misura del revisore. Sono evidenze di funzionamento
locale. La CI e le build restano riservate al candidato consolidato.

## Lotto contorni naturali

Parent bf9d868, PR #6. Implementato adattatore e CLI natural per ways OSM
chiuse di acqua e bosco, con provenienza, versione, date distinte, attribuzione,
rifiuto di risposte incomplete, limiti di dimensione e report degli scarti.
Conservato un estratto normalizzato ODbL 1.0 dall'API ufficiale nell'area
Scaffaiolo dopo due errori transitori Overpass. Un poligono acqua reale, 26
coordinate, versione 7, modifica cartografica 2020. Date di campo, quota
d'acqua, topologia completa e collegamento alla mesh restano da verificare.

Il convertitore del bosco è provato su fixture sintetiche. L'acquisizione
del contorno di bosco reale rimane aperta. Le relazioni multipoligono sono
scartate esplicitamente. La geometria è validata strutturalmente e per area
orientata, con topology_verified=false.

Suite locale e revisione indipendente registrate nella ricevuta
benchmarks/results/scaffaiolo-natural-v1.json. Nessuna modifica ai consumer
Forgia #62/World Explorer #54, verificati ai rispettivi SHA noti. Build
riservate al candidato consolidato.

## Lotto validazione topologica

Parent 65bbddb, PR #7. Aggiunto controllo degli anelli esterni semplici con
segmenti ordinati per x, gestione di contatti, incroci e sovrapposizioni e
predicati razionali esatti vicino a cancellazione numerica. Budget condiviso
di 100.000 confronti per tile, con fallimento esplicito al superamento.
Corretto l'ordine di validazione numerica prima dei calcoli di antimeridiano.

44 test locali superati. Replica indipendente con oracolo esaustivo su 3.000
anelli, 5.000 orientamenti e 7.000 aree, più controlli sui budget.
Campione Scaffaiolo invariato nelle feature, 26 coordinate e 47 confronti.
Gli output specificano topology_scope=each-exterior-ring. Relazioni OSM,
buchi, topologia fra feature e coerenza idrografica rimangono aperti. Ricevuta
in benchmarks/results/scaffaiolo-topology-v1.json. Nessuna nuova build.

Prossime priorità: acquisire un campione boschivo reale con provenienza e
completare relazioni/fori, poi verificare l'inserimento di acqua e terreno.
Il benchmark storico Bologna resta diagnostico: guadagno 6,10%, gate 20%
fallito. Occorrono feature indipendenti e un nuovo protocollo spaziale
predefinito prima di qualsiasi nuova misura definitiva. V1 ancora aperta.

## Lotto boschi reali e multipoligoni con fori

Parent 39dd45e, ramo integration/natural-multipolygons. Tre agenti effettivi:
/root/natural_relations per implementazione, /root/woodland_source per fonte,
/root/review_natural_relations per revisione indipendente. Aggiunti assemblaggio
versionato di membri way completi, fori e outer disgiunti, vincoli di identità,
limiti globali e controllo della provenienza duplicata. Una way acqua interna
a un bosco conserva la propria feature. Le relazioni di classi miste possono
lasciare sovrapposizioni fra feature, fuori dalla verifica corrente.

Acquisiti sei contorni boschivi reali nell'Appennino: 158 coordinate, 352
confronti. Fonte OSM ODbL 1.0, acquisizione 28 novembre 2026, modifiche della
mappa 2013/2017. Nessuna misura indipendente di accuratezza, attualità, altezze
o presenza di specie. Normalizzatore XML originale con redazione account e
limiti; aggiunti test per rifiutare DTD anche in UTF-16/32.

59 test locali superati. Revisione replicabile con 1.500 casi geometrici,
15 verifiche di assemblaggio e 8 dell'importatore, tutti superati. Replay dei
precedenti 15.000 casi topologici riuscito. Tre prove Chromium/Cesium reali:
bosco con sei entità; fixture relation con quattro entità e un foro; fixture
pixel con foro nero, bosco verde e acqua blu. Coordinate e connettività
confrontate a sette decimali in gradi. Le relazioni testate sono sintetiche.

Ricevute e log in benchmarks/results/natural-multipolygon-v1.json,
multipolygon-review-v1.json e natural-multipolygon-tests.txt. Stato live dei
consumer invariato: Forgia #62 8781ae0, World Explorer #54 f6eb03d. Nessun
intervento nei loro rami, nessuna CI/build/deploy o chiamata provider a pagamento.
I costi monetari degli agenti Work non sono misurati. Il ramo cumulativo di
consegna rimane integration/builda-mvp, PR #1, aggiornabile con fast-forward
e lease dopo il gate del lotto; main mantiene il proprio percorso di rilascio.

Prossimo obiettivo: collegare superfici acqua/bosco al terreno con CRS/datum e
copertura verificati, acquisire relazioni reali complete e proseguire il nuovo
protocollo Bologna con feature indipendenti. Il risultato storico Bologna
6,10% resta inferiore al gate 20%; nessun nuovo holdout aperto, V1 ancora aperta.
