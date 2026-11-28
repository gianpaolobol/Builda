# Materiali di terzi

Nessun sorgente di terzi incorporato. L'engine non richiede pacchetti Python a
runtime oltre alla libreria standard. La compilazione del pacchetto usa setuptools.
Le azioni GitHub dichiarate nel workflow sono dipendenze CI. Dataset esterni,
strumenti e paper citati sono soggetti ai rispettivi termini nel registro di ricerca.

## Campione altimetrico appenninico

benchmarks/data/corno-grid-v1.json contiene valori estratti con GDAL dal
DTM 5x5 ultima edizione della Regione Emilia-Romagna, acquisito il 28 novembre
2026. Attribuzione Regione Emilia-Romagna. Licenza CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/ . Dati riorganizzati dal GeoTIFF
come griglia JSON. URL, hash e limiti in docs/TERRAIN.md e nella ricevuta
benchmarks/results/corno-terrain-v1.json. Il codice di conversione è originale.

## Interrogazioni cartografiche di bosco e acqua

Le risposte in benchmarks/data/natural sono riprodotte dal WMS DBTR della
Regione Emilia-Romagna, attribuzione Regione Emilia-Romagna, Database
Topografico Regionale, licenza CC BY 4.0. Le query originali, le fonti e gli hash
sono in receipt.json. Le geometrie sono assenti nelle risposte conservate.

## OpenStreetMap

benchmarks/data/osm contiene estratti filtrati e normalizzati dell'API
OpenStreetMap per acqua e bosco, con ricevute di fonte, date e trasformazioni. © OpenStreetMap
contributors. Dati e database derivati sotto ODbL 1.0,
https://opendatacommons.org/licenses/odbl/1-0/ . Le condizioni specifiche sono
riportate in benchmarks/data/osm/LICENSE.md. Il codice originale Builda
mantiene la licenza del repository.
