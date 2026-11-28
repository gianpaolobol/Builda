# Ambito territoriale del mandato

Direttiva del titolare del 28 novembre 2026. Builda deve evolvere algoritmi per
ricostruzione e conoscenza del territorio in tutte le componenti elencate sotto.
World Explorer consuma geometrie e contenuti versionati. Il motore mantiene
l'interoperabilità con gli altri progetti.

| Componente | Dati richiesti | Valutazione |
| --- | --- | --- |
| Terreno e montagne | DEM/DTM, CRS verticale, pendenze, versanti, cime e vallate | Errori altimetrici, giunti dei tile, pendenza, copertura e risoluzione |
| Fiumi, laghi e acque | Rete idrografica, sponde, superfici, bacini e stagionalità | Continuità, connessioni, corrispondenza delle superfici e date |
| Boschi e vegetazione | Copertura, tipo forestale, chiome e altezze disponibili | Accuratezza semantica, distribuzione, coerenza con quote e stagioni |
| Habitat e flora | Habitat documentati, nomenclatura, osservazioni e distribuzioni | Copertura, risoluzione, validità temporale, calibrazione delle stime |
| Micologia | Taxon, osservazioni, substrato, habitat, stagione e quota | Provenienza dell'osservazione, errore spaziale e distinzione da idoneità potenziale |
| Fauna, entomologia e ornitologia | Taxon, data, protocollo, sforzo di campionamento e posizione | Evidenza di presenza, falsi negativi da mancato campionamento, stagionalità |
| Storia e cultura | Luoghi, cronologie, testimonianze, patrimonio e fonti | Citazioni per affermazione, accuratezza delle coordinate e versioni |
| Paesaggio urbano e rurale | Edifici, colture, infrastrutture e connessioni | Geometrie, altezze, topologia, copertura e provenienza |
| Frequentazione montana | Sentieri e accessi documentati, quote e caratteristiche tecniche | Date e fonti, continuità, precisione e controlli separati prima di uso operativo |

Ogni livello deve poter esprimere assenza di dati e risoluzioni diverse. Per la
biodiversità l'idoneità potenziale di un habitat resta una stima distinta da una
osservazione. Conservare l'accuratezza spaziale della fonte e le eventuali
limitazioni sulla divulgazione delle localizzazioni. Geometria, quota e attributi
ecologici hanno provenienza separata.

Il programma immediato comprende un caso urbano, uno appenninico con bosco,
versante e reticolo idrografico, e uno alpino con rilievo, lago e habitat.
Le aree e le soglie quantitative saranno fissate prima dei rispettivi test
finali. L'acquisizione delle fonti ecologiche e culturali e i relativi adattatori
sono ancora aperti. Le prove urbane esistenti restano nel registro storico.
