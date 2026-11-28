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

## Esportazione glTF binaria

```sh
python -m builda terrain benchmarks/data/corno-grid-v1.json corno.glb --glb
```

L'export produce un GLB glTF 2.0 con posizioni float32, normali, indici uint32 e
materiale uniforme. Gli indici a 32 bit supportano anche la griglia massima di
66.049 vertici. Il file include un unico buffer binario e tutte le risorse
geometriche richieste alla scena. Le celle senza quattro quote valide restano
vuote. Il comando richiede un output nuovo e protegge quello già esistente.

Il frame locale è metrico con assi est, alto e sud. L'origine, il CRS
orizzontale, il datum verticale, la provenienza e l'hash della griglia sono
salvati in asset.extras con schema builda.local-terrain.v1. La ricostruzione
nel frame sorgente usa x=origin[0]+local[0], y=origin[1]-local[2],
z=origin[2]+local[1]. Questa traslazione riduce gli errori dovuti alle grandi
coordinate proiettate nella rappresentazione float32.

La [specifica Khronos glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)
definisce coordinate, chunk e accessori usati nell'export originale Builda.
La verifica del campione reale ha ricostruito tutte le coordinate esattamente.
Per altri dati la conversione float32 introduce una quantizzazione da misurare.
Il materiale uniforme serve alla visualizzazione della geometria e non
rappresenta una classificazione della vegetazione.

Il caricamento nel mondo richiede un posizionamento verificato e una
trasformazione tra il sistema proiettato e quello del consumer. Il datum del
campione regionale rimane da verificare. I metadati del GLB conservano questo
limite insieme alla geometria locale.

## Prova locale del caricamento

La decodifica indipendente ha verificato header, chunk, accessor, indici,
winding e normali. Sul campione Corno il GLB occupa 49.252 byte. Il caricamento
reale in Chromium e Cesium ha prodotto un modello pronto e pixel di terreno
nel framebuffer, con pagina priva di errori JavaScript. Il test usa un frame
locale e una camera predisposta per il campione del Corno alle Scale.

```sh
node tests/terrain_glb_browser_smoke.mjs /percorso/node_modules corno.glb
```

Il percorso delle dipendenze deve contenere Cesium 1.127.0 e Playwright 1.55.0,
con Chromium già disponibile. Lo script avvia solo un server locale e blocca
richieste esterne. Il comando è manuale e distinto dalla CI sul candidato finale.
La verifica col validatore ufficiale Khronos resta aperta. Questa prova
riguarda l'importazione e la resa locale, mentre l'inserimento georeferenziato
nell'app World Explorer richiede il relativo adattatore e la validazione del
posizionamento.
