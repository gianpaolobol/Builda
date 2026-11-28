# Laboratorio territoriale Bologna

Ricognizione e accesso di prova al 28 novembre 2026. Il benchmark implementato in `builda/geography.py` usa altezze sintetiche. Il pilota reale richiede snapshot immutabili e la validazione sul territorio delle geometrie e delle quote.

| Fonte e versione | Uso previsto | Accesso e condizioni |
| --- | --- | --- |
| [OpenStreetMap / OSMF](https://www.openstreetmap.org/copyright), snapshot da fissare | Edifici, strade, ferrovie, canali, vegetazione documentata e tag per baseline | Estratto vettoriale regionale da fissare e hashare. ODbL, attribuzione dei contributor e verifica delle condizioni per banche dati adattate o prodotti derivati. Il [servizio tile pubblico](https://operations.osmfoundation.org/policies/tiles/) ha regole proprie e vieta download in massa. |
| [Overture Maps Foundation](https://docs.overturemaps.org/attribution/), release da fissare | Alternativa per impronte, altezze disponibili e rete di trasporto | GeoParquet per release. Buildings, Transportation e Base dichiarati ODbL. Verificare attribuzioni per tema. Buildings e Transportation includono OSM, quindi OSM e Overture possono essere confrontati come input ma non usati come riferimenti indipendenti l'uno dell'altro. |
| [Copernicus DEM GLO-30 e GLO-90 / ESA, DLR e Airbus](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM), rilascio da fissare | Riferimento di copertura globale e baseline del rilievo | Licenza specifica della variante e attribuzione distinta per adattamenti. [GLO-30 Public su AWS](https://registry.opendata.aws/copernicus-dem/) indica accesso S3 senza account. Altri endpoint o istanze possono richiedere autorizzazione. È un DSM. Evitare di trattarlo come quota di nuda terra in area urbana e verificare il datum verticale prima del confronto. |
| [GEBCO Compilation Group, GEBCO 2026 Grid](https://www.gebco.net/data-products-gridded-bathymetry-data/gebco2026-grid) | Estensione costiera e batimetrica dopo il pilota | [Termini GEBCO](https://www.gebco.net/data-products/gridded-bathymetry/terms-of-use), griglia dichiarata di pubblico dominio con attribuzione obbligatoria, risoluzione 15 arcosecondi. Esclusa dal benchmark altimetrico urbano di Bologna. |
| [Comune di Bologna SIT, CTC Edifici volumetrici](https://opendata.comune.bologna.it/explore/dataset/c_a944ctc_edifici_pl/), dataset `c_a944ctc_edifici_pl` aggiornato in continuo | Riferimento per impronte ed eave-to-foot height. Annotare data, origine prevalente, copertura e qualità per blocco | Catalogo CC BY 4.0. L'API REST di una riga ha risposto 200, con geometria GeoJSON. La CTC unisce fotogrammetria, progetti edilizi, ortofoto e aggiornamenti LiDAR. Correggere disallineamenti temporali e distinguere impronte complete da unità volumetriche multiple per lo stesso fabbricato. |
| [Regione Emilia-Romagna / Comune di Bologna, DTM 0,5 m 2023](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/altimetria/layer-1740409827.23), `r_emiro:2025-02-13T154634` | Nuda terra di riferimento per baseline DEM pubblici e produzione della mesh | CC BY 4.0. Rilievo LiDAR del 19–26 giugno 2023, tessere di 500 m, quote al geoide ITALGEO2005. [WCS DTM](https://servizigis.regione.emilia-romagna.it/wcs/dtm_comune_bo_2023) `GetCapabilities` 1.0.0 ha risposto 200 con XML WCS. |
| [Regione Emilia-Romagna / Comune di Bologna, quadro LiDAR 2023](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/quadri-di-unione/layer-1740409868.07), `r_emiro:2025-02-14T100521` | Copertura e date per DTM, DSM di primo impulso e LAS classificati | CC BY 4.0 dichiarata per l'indice dei prodotti. Verificare la licenza e l'accesso effettivo di ciascuna consegna LAS/DSM prima di acquisirla, così come la possibilità di usarla per un test indipendente. |
| [Regione Emilia-Romagna / Comune di Bologna, ortofoto 2023 RGB](https://geoportale.regione.emilia-romagna.it/servizi/servizi-ogc/elenco-capabilities-dei-servizi-wms/cartografia-di-base/copy_of_service-24), `r_emiro:2025-02-14T102121` | Coperture, superfici e vegetazione, con provenienza inferita per materiali e classi | RGB WMS a 20 cm/px, licenza CC BY 4.0 a catalogo. [WMS RGB](https://servizigis.regione.emilia-romagna.it/wms/comune_bo_2023_rgb) `GetCapabilities` 1.3.0 ha risposto 200 con XML WMS. Condizioni di accesso e attribuzione da verificare per NIR e immagini originali. |
| [Regione Emilia-Romagna, DBTR](https://geoportale.regione.emilia-romagna.it/servizi/servizi-ogc/elenco-capabilities-dei-servizi-wms/cartografia-di-base/service), estratto vettoriale da fissare | Strade, infrastrutture, ferrovie e vegetazione di controllo. Idrografia da classi [FIU_GLI](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/database-topografico-regionale/idrografia/acque-interne-e-di-transizione/layer-2), [CAN_GLI](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/database-topografico-regionale/idrografia/acque-interne-e-di-transizione/layer-1) e [SDA_GPG](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/database-topografico-regionale/idrografia/acque-interne-e-di-transizione/layer-4) | CC BY 4.0 per il servizio e le schede delle classi idriche. WMS per ispezione e [download DB topografico](https://geoportale.regione.emilia-romagna.it/download-data/download-dbtopografico) per geometrie di analisi. Verificare le origini comunali condivise con CTC prima di chiamarlo riferimento indipendente. |
| [Copernicus Land Monitoring Service, Tree Cover Density 10 m](https://land.copernicus.eu/en/products/high-resolution-layer-forests-and-tree-cover?tab=tree_cover_density) e [Urban Atlas 2021](https://library.land.copernicus.eu/products/Urban_Atlas_CLMS_UA2021_LULC_PUM_v1.html) | Densità di chiome e classi urbane per contesto. I pixel di copertura non sono identificazioni di singoli alberi | [Uso e redistribuzione con attribuzione](https://land.copernicus.eu/en/faq/data-use-terms-and-conditions). Pin dell'anno e identificativo prodotto. Il download diretto dal servizio può richiedere EU Login. |

## Prima acquisizione e confronto esplorativo

Il 28 novembre 2026 sono stati acquisiti quattro campioni limitati, senza credenziali. Nessun file sorgente è incluso in questo repository.

| Blocco e bbox WGS84 (ovest, sud, est, nord) | Impronte CTC con altezza positiva, campione/totale | MAE costante 12 m | MAE regola da area |
| --- | ---: | ---: | ---: |
| Ovest `11.280,44.495,11.286,44.500` | 96 / 96 | 4,134 m | 3,715 m |
| Centro `11.335,44.492,11.343,44.498` | 100 / 1.511 | 5,128 m | 7,323 m |
| Nord-est `11.382,44.523,11.388,44.528` | 17 / 17 | 6,735 m | 2,710 m |

La regola usa soltanto `area_ogg` in m², con stima `max(5, min(25, 8 + 3 * ln(area_ogg / 100)))`. Per ogni riga il target `altezza_gr` equivaleva a `quota_gron - quota_pied` con scarto numerico inferiore a 0,000001 m. Tutte le 213 righe avevano area positiva e geometria dichiarata Polygon e gli ID non erano duplicati all'interno dei blocchi. Sono riscontri di accessibilità e sensibilità al dominio. Il limite a 100 e l'ordinamento per codice non producono un campione casuale. Le unità CTC possono rappresentare porzioni volumetriche e non interi edifici. I risultati non confermano le prestazioni di Builda su Bologna.

Per ripetere l'acquisizione CTC, interrogare l'[endpoint records](https://opendata.comune.bologna.it/api/explore/v2.1/catalog/datasets/c_a944ctc_edifici_pl/records) con `limit=100`, `order_by=codice_ogg` e `where=intersects(geo_shape, geom'POLYGON((w s,e s,e n,w n,w s))') AND altezza_gr > 0`, usando i valori della tabella. La fonte è in aggiornamento continuo. Gli hash sotto identificano i payload originali di questa esecuzione.

| Payload | SHA-256 |
| --- | --- |
| CTC Ovest | `3b200a2c65ac06d545379b341f42526abe5ea226c913b67aefb91e7a95759f34` |
| CTC Centro | `46e7269588de8265d48216f419e0cf9fe851f10ef11e6f0a96b8ba1804c657ee` |
| CTC Nord-est | `423f012d4f3b0c6f0cf32d21eacc18186dbf83020058cbe0add3094a14e4d022` |
| DTM GeoTIFF | `2cb06ac33c3a178eec61734fa3d33044e5a88130c806f570fa0059111ab118ab` |

Il DTM è stato letto con GDAL 3.10.3. La copertura effettiva è in EPSG:7791, con quote ITALGEO2005 da metadati. La finestra è di 64 × 64 celle da 0,5 m e ha quote da 66,821 a 68,106 m. Comando di recupero e lettura:

```bash
curl --fail --max-time 15 --get \
  'https://servizigis.regione.emilia-romagna.it/wcs/dtm_comune_bo_2023' \
  --data-urlencode 'service=WCS' --data-urlencode 'version=1.0.0' \
  --data-urlencode 'request=GetCoverage' --data-urlencode 'coverage=1' \
  --data-urlencode 'CRS=EPSG:7791' --data-urlencode 'BBOX=686000,4929000,686032,4929032' \
  --data-urlencode 'width=64' --data-urlencode 'height=64' \
  --data-urlencode 'format=GeoTIFF' -o centre-dtm.tif
gdalinfo -mm centre-dtm.tif
```

## Protocollo territoriale

1. Fissare poligoni separati per sviluppo, validazione e test prima dell'acquisizione. Campionare ogni gruppo in centro storico, periferia, pianura e collina. Rimuovere tutti gli edifici e i segmenti che attraversano split o buffer. Riservare almeno una seconda città a valutazione esterna. Versionare coordinate, versioni di CRS, soglie, fonti, istanti di download e checksum SHA-256.
2. Nella prima corsa assegnare CTC a valutazione e OSM/Overture a input. Confrontare quote eave-to-foot, associazioni edificio a edificio e geometrie. Mascherare i tag di altezza per valutare inferenza di valori mancanti. Se si allena con CTC, segregare prima le partizioni e verificare successivamente su un rilievo separato. Una quota derivata da LiDAR 2023 e un aggiornamento CTC dallo stesso volo non sono fonti indipendenti.
3. Usare un CRS proiettato metrico fissato per ogni regione, una griglia ancorata a un'origine stabile e un CRS verticale esplicito con relative griglie di trasformazione. Creare un buffer tecnico di elaborazione attorno a ogni tile e ritagliare dopo topologia e triangolazione. Eseguire test ai bordi su continuità altimetrica, connettività stradale, clip di poligoni e assenza di doppioni. Conservare la quantità globale e per fascia morfologica di riferimenti senza match.
4. Misurare IoU delle coppie di impronte con matching senza duplicati, richiamo e precisione delle impronte, MAE e P90 dell'errore di quota e altezza, F1 macro semantica, componenti disconnesse, poligoni invalidi, tempo mediano e P95 a cache fredda/calda, picco RSS, output e costo unitario. Congelare soglie per split finale prima del benchmark reale. Confrontare estrusione costante, regola da piani documentati, classificatore e varianti Builda ad uguale budget di valutazioni.
5. Conservare attributi di provenienza per campo, con `observed` per misure o geometrie documentate nella fonte, `derived` per trasformazioni riproducibili dei dati e `inferred` per stime del motore, confidence calibrata e versione del programma. Conservare anche i valori assenti. Etichettare come inferiti tetti, materiali e vegetazione ricostruiti da proxy. Registrare geometria di riferimento e stima con semantiche d'altezza separate, per esempio gronda, colmo e altezza da nuda terra.

## Contratto Builda → World Explorer

Ramo `research/builda` verificato a `1c5027e0e64697d4cc5d2c9b5b8eca37b2ea9b38`. Il server Node espone già `/api/relief/prepared` e l'app Cesium carica rilievo, confini e batimetria con controlli separati. La proposta aggiunge un livello di edifici e infrastrutture separato dal provider di terreno.

- Un manifesto `builda.scene/0.1` contiene `tileSetId`, `algorithmVersion`, `datasetManifestSha256`, `bboxWgs84` (ovest, sud, est, nord in gradi), `tilesetPath` relativo alla stessa origine, `outputSha256` e `sources` con URL, identificatore, versione, licenza e testo di attribuzione. Il proxy World Explorer carica artefatti da un catalogo esplicito e consente URL relativi con schema di percorso convalidato.
- Il contenuto è un tileset [OGC 3D Tiles 1.1](https://www.ogc.org/standards/3dtiles/) con glTF 2.0 e metadati per feature. Fissare frame locale metrico e transform in ECEF. Le regioni 3D Tiles sono in radianti e le altezze sono ellissoidiche. Convertire esplicitamente le misure ortometriche dal datum della fonte con una griglia documentata; interrompere l'export se manca la trasformazione richiesta. Un eventuale provider terreno Cesium ha un contratto distinto.
- Attivazione esplicita e disattivata di default. In caso di versione incompatibile, timeout o dati mancanti, la visualizzazione esistente prosegue. Rimuovere il layer alla disattivazione e impedire che una richiesta lenta lo riattivi. Mostrare copertura e attribuzioni insieme al layer. Niente conflitti con primitive di rilievo o controlli cinematici.
- Prove richieste: fixture glTF e coordinate di controllo, due tile con giunto, CSP e same-origin, cache invalidata per release, test di modalità disabilitata e fallback, caricamento in Cesium della stessa release con smoke test browser.

Il contratto è una proposta derivata dalla revisione del ramo. Questa ricognizione non pubblica dati, non aggiorna World Explorer e non assegna una qualità reale al benchmark sintetico.

## Diagnostica Builda su CTC reale

`benchmarks.bologna` legge l'API pubblica del Comune di Bologna senza dipendenze esterne o credenziali. Il protocollo `bologna-ctc-height-diagnostic-v1` predefinisce nove rettangoli WGS84. Sviluppo (Borgo Panigale, Barca, Santa Viola), validazione (Porto, Centro, Colli) e holdout (Savena, San Donato, Pilastro) hanno una separazione orizzontale minima di circa 1,18 km tra partizioni. Per ciascun blocco si interrogano al massimo 100 record con altezza positiva ordinati per codice. Si conservano solo geometrie interamente interne alla bbox e con area, perimetro e altezza finiti e positivi. L'evaluatore controlla che gli identificativi siano disgiunti.

Le feature sono due, il logaritmo dell'area in pianta e il logaritmo del perimetro. Il target è la quota di gronda meno quella al piede. Builda parte dalla costante di 12 m e usa 256 proposte con seed 42. La selezione usa sviluppo e validazione e salva un programma immutabile prima di caricare l'holdout. La misura finale confronta MAE della costante di 12 m, della regola da area descritta sopra e di Builda. Il protocollo fissa una riduzione minima di MAE del 20% rispetto al migliore dei due riferimenti ponderati per record, con indicatori distinti per blocco. La ricevuta di addestramento rimane in attesa del test finale. Il punteggio di holdout è calcolato solo dal comando `evaluate`.

Dalla radice di Builda, con Python 3.11 o superiore:

```bash
mkdir ../bologna-diagnostic
python -m benchmarks.bologna acquire development ../bologna-diagnostic/development
python -m benchmarks.bologna train ../bologna-diagnostic/development ../bologna-diagnostic/frozen.json --database ../bologna-diagnostic/train.sqlite
python -m benchmarks.bologna acquire holdout ../bologna-diagnostic/holdout
python -m benchmarks.bologna evaluate ../bologna-diagnostic/development ../bologna-diagnostic/holdout ../bologna-diagnostic/frozen.json
```

Per ripetere una misura esatta servono gli stessi snapshot. Ogni partizione salva URL, data di acquisizione, licenza, attribuzione e hash dei payload. La valutazione controlla hash, schema, bbox, conteggi, identità del modello e corrispondenza del manifesto di sviluppo. I risultati restano diagnostici perché provengono da un unico catalogo, usano un campionamento non casuale, possono includere porzioni dello stesso tipo edilizio e non coprono l'intera città. Servono rilievi con provenienza indipendente, più classi morfologiche e altre città per trarre conclusioni di generalizzazione.

### Esito del 28 novembre 2026

280 unità nello sviluppo, 279 in validazione e 285 nel test. Il modello congelato ha ottenuto 5,048 m di MAE in validazione. La misura su holdout è la seguente.

| Blocco holdout | Unità | MAE costante | MAE regola da area | MAE Builda |
| --- | ---: | ---: | ---: | ---: |
| Savena | 96 | 8,252 m | 8,687 m | 9,121 m |
| San Donato | 93 | 8,737 m | 9,281 m | 8,423 m |
| Pilastro | 96 | 6,802 m | 6,050 m | 4,802 m |
| Totale | 285 | 7,922 m | 7,993 m | 7,438 m |

Il guadagno aggregato rispetto al riferimento migliore è del 6,10%. La soglia del 20% non è stata raggiunta e a Savena l'errore è aumentato di 0,869 m rispetto alla costante. La prossima prova deve usare feature misurate aggiuntive e nuovi blocchi finali, preservando la valutazione già eseguita.

| Evidenza | Identificativo |
| --- | --- |
| Manifesto sviluppo/validazione | `777f2a3bf0ba11b115b3cd89ccad66e53c04fcef9b4d6b260340cf731c628a8b` |
| Manifesto holdout | `5fce428ecef2f66bb9c90b3cd8261d5b5d990ac72e04d12290f59bac1635c7d0` |
| Artefatto congelato | `9748f5560095cee1b5a53322fe715ee816982268a36eb075a78e13c1a4ac203b` |
| Programma Builda | `03a5f44243d60ca7f6cc570de0ef5f9379056d007b732d40586d22de4ebc0811` |
| Esperimento Builda di sviluppo | `35729e5a-dc88-4202-9cad-29eb521e4083` |

### Trasferimento fra blocchi di sviluppo

Il comando seguente confronta sette metodi sui 559 volumi edilizi dei sei blocchi
già disponibili per sviluppo e validazione. In ciascuna iterazione, un blocco è
destinato alla misura, il successivo nell'ordine del manifesto alla selezione
e gli altri quattro all'addestramento. La corsa usa seed 42 e 256 proposte per
blocco. Il runner legge solo il manifesto di sviluppo e le relative schede CTC.

```sh
python -m benchmarks.bologna_spatial /percorso/development --database spatial.sqlite
```

| Metodo | MAE ponderato per volume (m) |
| --- | ---: |
| Costante 12 m | 6,246 |
| Regola fissa da area | 5,622 |
| Mediana delle altezze di addestramento | 5,651 |
| Mediana dei 15 vicini per area e compattezza | 6,163 |
| Riferimento affine supervisionato | 6,500 |
| Riferimento affine supervisionato con soglia | 6,476 |
| Builda | 6,292 |

Il [report per blocco](../benchmarks/results/bologna-development-spatial-v1.json)
è identico in due esecuzioni sugli stessi snapshot. La regola da area ha il
miglior errore aggregato, ma a Barca la costante ottiene 8,664 m contro 9,962 m
della regola. La struttura a fold serve alla diagnosi su dati comuni di
sviluppo. Il risultato storico sui 285 volumi e la soglia del 20% restano
registrati separatamente.

Per una nuova misura definitiva servono blocchi riservati, un buffer fissato
prima dell'apertura e una fonte altimetrica con filiera verificabile. La
[scheda CTC](https://opendata.comune.bologna.it/explore/dataset/c_a944ctc_edifici_pl/)
descrive aggiornamenti anche da LiDAR. Il [quadro di unione LiDAR 2023](https://geoportale.regione.emilia-romagna.it/catalogo/dati-cartografici/cartografia-di-base/quadri-di-unione/layer-1740409868.07)
documenta tasselli con DTM, DSM e LAS. L'indice da solo lascia da verificare
accesso, licenza dei file e indipendenza rispetto all'aggiornamento delle
singole quote CTC.

### Cartografia comunale come riferimento 3D

Il [visualizzatore Bologna3D](https://sitmappe.comune.bologna.it/Bologna3D/)
espone i volumi della CTC. Il [SIT della Città metropolitana](https://www.cittametropolitana.bo.it/pianificazione/SIT_e_cartografia_interattiva)
offre cartografia per pianificazione territoriale. I [punti quotati CTC](https://opendata.comune.bologna.it/explore/dataset/carta-tecnica-comunale-punti-quotati/)
e il DTM sono fonti da confrontare per controllare il terreno. I volumi CTC
forniscono impronte e quote al piede e in gronda. La scheda del Comune indica
che gli elaborati delle pratiche edilizie alimentano gli aggiornamenti CTC.

```sh
python -m benchmarks.bologna_tile snapshot-ctc.json bologna-centro.geojson --tile-id bologna-centro
```

L'export verifica la coerenza delle tre misure CTC con una tolleranza aritmetica
di 2 cm e registra l'hash della risposta sorgente. La prova sul campione
Centro generato nella prima acquisizione ha conservato 100 unità volumetriche
e il parser World Explorer della PR #54 le ha accettate tutte. Il risultato
fornisce impronte estrudibili fino alla gronda e altezze relative al terreno.
La geometria dei tetti, le facciate e il posizionamento altimetrico assoluto
richiedono fonti e controlli aggiuntivi. L'aritmetica delle quote controlla la
coerenza interna, mentre il confronto indipendente richiede una filiera di
misura separata.

Per un secondo comune, [ARPA Piemonte Edifici 3D](https://webgis.arpa.piemonte.it/ags/rest/services/topografia_dati_di_base/Edifici_3D_2017/FeatureServer)
documenta quote di gronda da DBT comunale per Torino e metodi diversi nel resto
del territorio regionale. Prima dell'acquisizione verificare licenza,
anno e semantica dei layer disponibili.

### Proposte con regressione robusta

La variante opzionale usa la mediana e la regressione sui minimi scarti assoluti
(LAD). Genera candidati con coefficienti interi e regole a soglia dai soli
esempi di addestramento. Il motore li valida con il contratto dei programmi e
li include nel budget di 256 proposte. La costruzione dei candidati richiede
calcoli aggiuntivi misurati nel report, distinti dal tempo della ricerca.

```sh
python -m benchmarks.bologna_spatial /percorso/development --database lad.sqlite --lad-proposals
```

Sui sei blocchi già aperti il MAE ponderato è 6,380 m, contro 6,292 m della
ricerca precedente. L'opzione resta sperimentale. La regola da area conserva
un MAE di 5,622 m. Il [report](../benchmarks/results/bologna-development-lad-v1.json)
contiene i conteggi di proposte e i tempi per blocco. Sono prove diagnostiche
sui dati di sviluppo esistenti. La pipeline preserva il test finale storico.

Il ledger dell'engine etichetta il canale delle proposte come misto e lascia
il costo del provider sconosciuto. In questa prova il proponente è
deterministico locale e il costo incrementale delle chiamate API è zero.
Nessun provider è stato chiamato. Per confronti economici generali occorre
registrare consumo del calcolo e costo totale della costruzione dei candidati.
