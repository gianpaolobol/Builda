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

Il convertitore accetta ways chiuse con natural=water, natural=wood oppure
landuse=forest. Relazioni e ways aperte sono riportate negli scarti. Il
campione reale contiene un oggetto acqua. Gli elementi del bosco nelle prove
del convertitore sono sintetici. La copertura dichiarata è closed-way-subset,
con controllo strutturale e dell'area orientata. La verifica topologica completa,
i buchi delle relazioni e la suddivisione all'antimeridiano richiedono
elaborazioni ulteriori. Il limite è esplicito nel campo topology_verified.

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
