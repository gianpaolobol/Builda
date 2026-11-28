# Terreno da griglia altimetrica

Il comando conserva quote documentate in una mesh triangolare con schema
versionato. Il sistema orizzontale rimane quello della griglia e il datum
verticale è conservato nella risposta. Il lettore supporta per questo MVP
EPSG:7791, EPSG:25832, EPSG:25833, EPSG:32632 e EPSG:32633, tutti metrici.

```sh
python -m builda terrain benchmarks/data/corno-grid-v1.json corno-mesh.json
```

L'output deve essere un nuovo file. Il limite di input è 8 MiB e quello della
griglia è 257 per 257 campioni. Origine e passo sono in metri. L'origine
rappresenta il centro del campione a nord-ovest, la colonna cresce verso est e
la riga verso sud. Le quote assenti sono null. La mesh emette due triangoli con
normale verso l'alto soltanto per celle con quattro vertici validi.

Le pendenze usano differenze centrate all'interno e monolaterali ai margini.
Con un vicino assente si usa l'altro, se presente. La pendenza rimane null dove
il gradiente non è determinabile. Il vettore slope_degrees ha indicizzazione
riga per riga della griglia originale, inclusi i vuoti, specificata dal campo
slope_indexing. I vertici della mesh comprendono i soli campioni validi.
Per il confronto tra tessere, il chiamante fornisce centri e campioni di bordo
coincidenti. Una fascia di campioni condivisi aggiuntiva serve a rendere
confrontabili anche i gradienti ai margini.

## Campione appenninico del 28 novembre 2026

Il [DTM regionale a 5 m](https://geoportale.regione.emilia-romagna.it/servizi/servizi-ogc/wcs/service-2)
fornisce una griglia reale presso il Corno alle Scale. Il campione comprende
32 per 32 celle, footprint di 160 per 160 m, quota minima 1595,716 m e massima
1695,243 m. I centri estremi distano 155 m. La mesh conserva tutti i 1024 campioni
ed emette 1922 triangoli. Il test di conservazione confronta le quote con il
raster sorgente e ha errore assoluto nullo.

I [valori del campione](../benchmarks/data/corno-grid-v1.json) sono derivati
tramite GDAL dal GeoTIFF pubblico. Attribuzione a Regione Emilia-Romagna,
DTM 5x5 ultima edizione, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
La [ricevuta](../benchmarks/results/corno-terrain-v1.json) riporta URL completo,
timestamp, parametri, hash e limiti della fonte. Per ripetere la conversione
dal raster, leggere con GDAL i valori XYZ nell'ordine delle righe e verificare
CRS, pixel size e origine. Conservare il centro del pixel e convertire NoData
in null. La libreria Builda usa soltanto la libreria standard Python.

Il catalogo della fonte descrive una genealogia mista tra LiDAR e cartografia.
L'anno del rilievo locale e il datum verticale di questo campione rimangono
da verificare. Il campo vertical_datum esplicita questo stato. L'errore nullo
misura la conservazione del dato nell'export. L'accuratezza del rilievo e il
posizionamento in un renderer globale richiedono controlli esterni.

I 23 test locali comprendono piano analitico, orientamento delle facce, giunti,
gestione dei vuoti, metadati e CLI con tutela dell'output esistente. La revisione
indipendente ha anche misurato il caso massimo su Linux. Renderer World Explorer,
trasformazioni altimetriche, DTM alpino, acque, boschi, habitat e biodiversità
rimangono i prossimi lotti del piano territoriale.
