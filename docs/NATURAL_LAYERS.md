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
