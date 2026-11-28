# Prime interrogazioni di boschi e acque

Il 28 novembre 2026 il WMS DBTR della Regione Emilia-Romagna ha restituito
attributi reali per due interrogazioni nell'area del Corno alle Scale e
Scaffaiolo. La [ricevuta](../benchmarks/data/natural/receipt.json) riporta query
complete, posizione interrogata, timestamp, metadati, attribuzione e checksum.
Le risposte sono conservate nella stessa cartella con spaziatura JSON normalizzata.
La ricevuta mantiene hash del payload originale e dello snapshot normalizzato.

| Layer e query | Attributi restituiti | Date della fonte |
| --- | --- | --- |
| Bosco, 10.83 E / 44.13 N | Oggetto 131298, latifoglie, faggio | Uso del Suolo 2003, aggiornamento geometria 28/11/2023 |
| Specchio d'acqua, 10.80775 E / 44.1185 N | Oggetto 157857, classificato stagno | CTR5 1977–1998, aggiornamento geometria 09/06/2023 |

La licenza CC BY 4.0 è dichiarata per i layer nelle schede ufficiali
[Bosco](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/database-topografico-regionale/vegetazione/aree-agro-forestali/layer-2)
e [Specchio d'acqua](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/database-topografico-regionale/idrografia/acque-interne-e-di-transizione/layer-4).
Attribuzione Regione Emilia-Romagna, Database Topografico Regionale.
I valori degli attributi sono riprodotti integralmente come evidenza della query.

Entrambe le risposte hanno geometry null. Il punto della richiesta identifica
la posizione interrogata e non definisce il contorno dell'oggetto. Nome acqua
codificato 97 e quota 0 restano valori grezzi con semantica da verificare.
L'acquisizione dei poligoni resta aperta. L'endpoint WFS tentato ha restituito
404 e gli inventari REST pubblici consultati mostrano servizi raster e immagini.
Il catalogo indica un'applicazione di prenotazione delle estrazioni DBTR.

Questi attributi cartografici documentano una fonte con propria genealogia.
Il collegamento alla mesh del terreno richiede geometrie, CRS e verifica delle
date. Le osservazioni biologiche puntuali e le stime di habitat hanno contratti
e criteri di valutazione distinti nel mandato territoriale.

## Primo contorno OpenStreetMap

L'[API ufficiale OpenStreetMap](https://api.openstreetmap.org/api/0.6/map?bbox=10.805,44.116,10.811,44.121)
ha fornito un estratto limitato nell'area Scaffaiolo. I riferimenti dei nodi
della way 39611430 sono stati risolti in 26 coordinate, con 25 vertici distinti.
La way ha versione 7 e modifica cartografica del 9 giugno 2020. Il tag name
riporta Lago Scaffaiolo. Il file di input conserva anche i tag originali,
mentre l'export include solo i campi semantici esplicitamente supportati.
Il tag ele non entra nell'export, perché la relativa quota richiede verifica.

```sh
python -m builda natural benchmarks/data/osm/scaffaiolo-source-v1.json scaffaiolo.geojson --tile-id scaffaiolo-natural
```

L'output GeoJSON usa schema builda.natural-tile.v1 e contiene fonte, versione,
tag, modifica dell'oggetto e attribuzione. La data di acquisizione è distinta
da quella del database quando la fonte espone entrambe. L'API map non espone
qui una data di snapshot del database e il relativo campo rimane null.

Lo snapshot e i database derivati sono [ODbL 1.0](../benchmarks/data/osm/LICENSE.md),
con attribuzione © OpenStreetMap contributors. La [ricevuta](../benchmarks/data/osm/receipt.json)
conserva URL e hash della risposta XML e dell'input normalizzato. Account e UID
dei contributori sono esclusi. Le condizioni sono indicate nella
[pagina ufficiale](https://www.openstreetmap.org/copyright).

Il convertitore accetta ways chiuse e relazioni multipolygon complete con
natural=water, natural=wood oppure landuse=forest. Le ways aperte autonome e
le relazioni estranee al contratto sono riportate negli scarti. Il primo
campione reale contiene un oggetto acqua; il successivo lotto boschivo è
descritto sotto. I campi coverage, validation e topology_scope delimitano la
verifica effettuata. La suddivisione all'antimeridiano resta aperta.

Questo livello fornisce un contorno cartografico. Data e geometria devono essere
confrontate con immagini o rilievi per valutare variazioni recenti. Il
collegamento al terreno richiede trasformazione del CRS e quote d'acqua
verificate, mantenendo separata la provenienza dei dati.

## Prova di importazione della geometria

Il campione è stato caricato in Chromium/Cesium con GeoJsonDataSource e
renderizzato come un'entità poligonale. Il test ripetibile usa dipendenze già
presenti, Cesium 1.127.0 e Playwright 1.55.0.

```sh
node tests/natural_browser_smoke.mjs /percorso/node_modules scaffaiolo.geojson
```

Il test visualizza esplicitamente l'attribuzione del file e la licenza.
GeoJsonDataSource non trasforma automaticamente i membri esterni del GeoJSON
in crediti della scena. I consumer devono quindi implementare la relativa
visualizzazione prima della pubblicazione. La prova attuale verifica import
e resa della geometria senza dati esterni di terreno. L'inserimento nella
scena World Explorer con quota d'acqua verificata rimane aperto.

## Validazione dei contorni esterni

Dal lotto topologico successivo al primo export, ogni contorno esterno
accettato viene verificato come anello semplice nel piano longitudine-latitudine.
Il validatore respinge vertici ripetuti, contatti fra segmenti non adiacenti,
autointersezioni e sovrapposizioni fra segmenti adiacenti. L'ordinamento lungo
l'asse x limita i confronti ai segmenti potenzialmente sovrapposti.
L'orientamento usa aritmetica razionale esatta quando il calcolo float risulta
vicino alla cancellazione. Lo stesso controllo governa il verso dell'anello,
anche per aree che farebbero underflow in float.

Il tile condivide un limite di 100.000 confronti. Se lo supera l'esportazione
termina con errore, senza produrre un layer dichiarato verificato. Il valore
topology_comparisons registra il lavoro effettivo. Il campo topology_verified
è true con topology_scope=each-exterior-ring e validation impostato a
simple-planar-exterior-rings per i tile con sole ways. I vecchi snapshot mantengono il proprio stato.

Il campione reale Scaffaiolo richiede 47 confronti e conserva lo stesso hash
delle feature e tutte le 26 coordinate. Questo lotto storico copre i contorni esterni. Il successivo estende il
controllo ai fori delle relazioni supportate. Sovrapposizioni fra feature e
connessioni idrografiche rimangono aperte.

Replica della revisione: `python -m benchmarks.topology_review`. Lo script
usa seed 28112026 e oracoli esaustivi con Fraction indipendenti dai predicati
del convertitore. Ricevuta: benchmarks/results/topology-review-v1.json.
I campioni sintetici controllano regressioni algoritmiche; non sono un nuovo
holdout geografico. La capacità osservata arriva a 40.000 vertici nel caso
registrato. Il caso da 65.000 vertici è valido ma viene respinto al budget,
quindi il limite di coordinate non garantisce l'accettazione topologica.

## Bosco reale e relazioni con fori

L'API map ufficiale ha fornito un secondo campione nell'area Corno alle Scale:
[richiesta](https://api.openstreetmap.org/api/0.6/map?bbox=10.811,44.130,10.825,44.142).
Sei ways classificate landuse=forest, 158 coordinate complessive. Lo snapshot
normalizzato e la ricevuta sono in benchmarks/data/osm/woodland-source-v1.json
e woodland-receipt-v1.json. Acquisizione 28 novembre 2026 alle 21:59:43 UTC;
modifiche cartografiche 2013 e 2017. Fonte OSM, ODbL 1.0, accuratezza spaziale
e copertura attuale non verificate. La selezione può includere contorni estesi
oltre la bbox e non è ritagliata. Le relazioni forestali del payload sono
escluse da questo campione: la loro completezza non è stata verificata.

```sh
python -m builda natural benchmarks/data/osm/woodland-source-v1.json bosco.geojson --tile-id corno-woodland-v1
python -m benchmarks.multipolygon_review
```

Il normalizzatore offline originale benchmarks/osm_snapshot.py conserva solo
nodi/way necessari e tag ammessi, con riferimenti, versioni e date; esclude
account e UID. Rifiuta dichiarazioni XML DTD/entity, codifiche con NUL e input
oltre 16 MiB. Lo snapshot normalizzato consente la replica downstream; la
risposta XML grezza non è archiviata nel repository. La ricevuta conserva il
suo hash e dichiara questa limitazione.

Il convertitore delle relazioni accetta soltanto membri way con ruoli espliciti
outer/inner e geometrie/versioni/date complete. Ricompone frammenti usando gli
ID dei nodi quando tutti i membri li espongono; in assenza di tali ID usa
coordinate esatte e lo dichiara come assembly_mode. Modalità miste, catene
incomplete o ambigue e fonti duplicate discordanti causano errore. Una way consumata è soppressa come superficie autonoma solo quando tutte
le relazioni che la usano hanno la sua stessa classe. Classi diverse e
consumatori misti conservano la way: per esempio un lago interno a un bosco
rimane una feature acqua, oltre al foro nella feature bosco.

Ogni foro deve essere strettamente contenuto in un solo contorno esterno;
contatti, incroci, fori annidati e outer annidati sono esclusi dal subset.
Intersezioni e point-in-ring condividono il budget di 100.000 confronti.
Il limite totale è 65.536 coordinate grezze, 2.048 elementi e 2.048 membership.
I tile con relazioni espongono topology_scope=each-feature-polygon e
validation=simple-planar-polygons-with-disjoint-holes. Non sono supportate
relazioni annidate, isole dentro fori o verifiche topologiche fra feature.

Il bosco reale è stato importato e disegnato in Cesium come sei poligoni, con
352 confronti. I test separati su fixture sintetiche coprono ricomposizione,
MultiPolygon e fori; non rappresentano relazioni OSM reali acquisite. Il browser
confronta connettività e coordinate dei segmenti a sette decimali in gradi.
La fixture di rendering verifica anche pixel vuoti nel foro, verdi nel bosco
e blu nell'acqua. Non misura accuratezza cartografica, altezza degli alberi o
presenza biologica. Collegamento al DEM, quote d'acqua e consumer World Explorer
restano aperti. Ricevuta del lotto in benchmarks/results/natural-multipolygon-v1.json.
