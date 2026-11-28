# Benchmark del prototipo

```sh
python -m benchmarks.compare --database benchmark.sqlite > report.json
```

Python 3.12.14, Linux x86-64. Seed 11, 23, 37, 53 e 71, 256 proposte per
strategia di ricerca. La baseline deterministica fa una sola valutazione sul
set di sviluppo. I duplicati contano nel budget senza riesecuzione. Gli errori
riportati sono mediane sul test sintetico separato dei cinque seed.

| Metodo | Calibrazione MAE | Valutazioni distinte | Altezze MAE (m) | Valutazioni distinte |
| --- | ---: | ---: | ---: | ---: |
| Baseline deterministica | 2,12600 | 1 | 0,64444 | 1 |
| Solo classificatore con coefficienti fissi | 1,29395 | 112 | 0,45139 | 106 |
| Evoluzione solo regole | 0,35091 | 175 | 0,34722 | 156 |
| Ricerca casuale | 0,64268 | 238 | 0,32500 | 240 |
| Evoluzione con classificatore | 0,38907 | 215 | 0,17778 | 194 |
| Affine supervisionata | 0,35091 | 1 fit | 0,33611 | 1 fit |
| Affine più soglia supervisionata | 0,05731 | 27 tentativi di fit | 0,27917 | 40 tentativi di fit |

Il motore completo ha superato la soglia relativa del 20% in 5/5 esecuzioni
per ciascun problema. Il tempo mediano di ricerca e metrica è stato 0,113 s per
calibrazione e 0,099 s per altezze, esclusa la scrittura SQLite. L'esecuzione è
offline. I fit supervisionati usano QR e una griglia di soglie intere, con
validazione e valutazione finale separate. I loro tentativi hanno un costo
computazionale diverso dalle valutazioni evolutive.

Sulla calibrazione sintetica, la griglia supervisionata supera nettamente il
motore evolutivo. Sulle altezze sintetiche il motore migliora il risultato
del riferimento supervisionato in questa coorte, con più valutazioni distinte.
Sono due generatori con struttura affine e discontinuità locale. I test
mostrano recupero di comportamenti su campioni separati e riproducibilità,
senza stabilire generalizzazione a famiglie diverse o vantaggio di costo reale.
Il test sintetico pubblico è riutilizzabile per regressione. Per il rilascio
usare una coorte esterna tenuta riservata al valutatore fino al confronto finale.
