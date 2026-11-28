# Builda

Motore sperimentale di evoluzione di programmi per problemi numerici.
Builda cerca varianti di un programma tipizzato e misura il risultato su dati
separati. L'esecuzione del prototipo è locale e non richiede provider AI.

```sh
python -m unittest discover -s tests -v
python -m builda run calibration --seed 11 --budget 256 --database experiments.sqlite --export champion.json
python -m builda predict champion.json 2.5 1.0
python -m builda run terrain --seed 11 --budget 256 --database experiments.sqlite
python -m benchmarks.compare --database benchmark.sqlite
python -m builda terrain benchmarks/data/corno-grid-v1.json corno-mesh.json
python -m builda terrain benchmarks/data/corno-grid-v1.json corno.glb --glb
python -m builda natural benchmarks/data/osm/scaffaiolo-source-v1.json scaffaiolo.geojson --tile-id scaffaiolo-natural
python -m builda natural benchmarks/data/osm/woodland-source-v1.json bosco.geojson --tile-id corno-woodland-v1
python -m benchmarks.multipolygon_review
python -m builda history --database experiments.sqlite
python -m builda serve
```

Richiede Python 3.11+. Gli esempi partono dalla radice della checkout. La
calibrazione strumentale e le altezze edilizie usano fixture sintetiche. Il
confronto include baseline, classificatore, regole, ricerca casuale ed evoluzione.

- [Piano](docs/MASTER_PLAN.md), [architettura](docs/ARCHITECTURE.md) e [stato](docs/PROGRESS.md)
- [Ricerca](docs/RESEARCH_REGISTER.md), [benchmark](docs/BENCHMARKS.md) e [criteri](docs/ACCEPTANCE_CRITERIA.md)
- [Pilot Bologna](docs/GEO.md) e [integrazioni](docs/INTEGRATIONS.md)
- [Licenza proprietaria](LICENSE) e [sicurezza](SECURITY.md)

[Terreno appenninico e griglie altimetriche](docs/TERRAIN.md) con primo campione reale e provenienza.

[Memoria incrementale](docs/EXPERIMENT_MEMORY.md) e [fonti per boschi e acque](docs/NATURAL_LAYERS.md).
