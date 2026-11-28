# [Codex] Interfacce locali e integrazioni Builda — 2026-11-28

## Avvio autonomo

Dalla radice del repository, con Python 3.11 o successivo:

```sh
python -m builda run calibration --seed 42 --budget 64 --database calibration.sqlite3
python -m builda run terrain --seed 42 --budget 64 --database terrain.sqlite3 --export terrain-program.json
python -m builda predict terrain-program.json 1 2 -1
python -m builda serve --port 8766 --database builda.sqlite3
```

La CLI restituisce il risultato JSON su stdout. Il parametro `--export` richiede che il programma superi il criterio di accettazione. Scrive un nuovo file con lo schema `builda.program.v1` e la chiave `program`. Il file di destinazione deve essere nuovo e il suo filesystem deve supportare hard link. L'esportazione crea un artefatto da revisionare e versionare separatamente dall'archivio SQLite degli esperimenti.

## API di sviluppo v1

| Metodo e percorso | Richiesta | Risposta |
| --- | --- | --- |
| `GET /v1/health` | Nessun corpo | `schema_version`, `status`, `problems` |
| `POST /v1/experiments` | Oggetto JSON con `problem` e opzioni sperimentali | `schema_version`, `experiment` |

| Campo | Valore |
| --- | --- |
| `problem` | `calibration` oppure `terrain`, obbligatorio |
| `seed` | Intero da 0 a 4.294.967.295, predefinito 42 |
| `budget` | Intero da 1 a 512, predefinito 64 |
| `strategy` | `evolution`, `random`, `rules`, `classifier` o `baseline`, predefinito `evolution` |

```sh
curl --fail http://127.0.0.1:8766/v1/health
curl --fail http://127.0.0.1:8766/v1/experiments \
  -H 'Content-Type: application/json' \
  -d '{"problem":"calibration","seed":42,"budget":64,"strategy":"evolution"}'
```

Il server ascolta su IPv4 loopback, verifica l'header `Host` e accetta client locali senza `Origin`. Richiede una lunghezza del corpo dichiarata e un massimo di 4.096 byte. Ogni richiesta esegue un esperimento alla volta. HTTP 200 indica che l'esperimento ha restituito un risultato. La promozione a un passaggio di revisione si basa sul campo `experiment.accepted`. Un errore di elaborazione HTTP 500 usa un messaggio generico e registra i dettagli nella console del processo locale. Il server è destinato a un singolo host di sviluppo. L’accesso da dispositivi remoti richiede un gateway autenticato e una successiva verifica dei permessi, del trasporto e dei limiti per utente.

## Forgia

Il gateway Node di Forgia dispone di un proprio processo locale e mantiene separata la configurazione dei provider. Il worker Node della PR Forgia #62 usa Builda sullo stesso host. Forgia conserva il risultato del job, identifica le richieste duplicate e applica il timeout della chiamata. Il runtime di Builda mantiene dataset, criteri e memoria sperimentale. L'API iniziale accetta esclusivamente i parametri dell'esperimento elencati sopra.

```js
const response = await fetch("http://127.0.0.1:8766/v1/experiments", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ problem: "calibration", seed: 42, budget: 64 }),
  signal: AbortSignal.timeout(30_000),
});
if (!response.ok) throw new Error(`Builda HTTP ${response.status}`);
const { schema_version, experiment } = await response.json();
if (schema_version !== 1) throw new Error("Versione API Builda inattesa");
// Registra il risultato nel job e inoltra i programmi qualificati al revisore.
console.log(experiment);
```

| Funzione | Responsabilità e prova richiesta |
| --- | --- |
| Assegnazione | Forgia determina la capacità dei worker, assegna un identificativo stabile al job e vincola il costo massimo. |
| Deduplicazione | Il job Forgia incorpora versione Builda, versione del problema, seed, strategia e budget. Conserva l'esito prima di ritentare. L'API sincrona iniziale è priva di una chiave di idempotenza HTTP e una disconnessione del client non annulla il job. |
| Valutazione | Builda calcola le metriche con il valutatore di riferimento. Un revisore Forgia distinto dal generatore controlla i risultati e le regressioni. |
| Provider | L'eventuale agente configurato in Forgia restituisce proposte strutturate in un contratto successivo. Forgia risolve budget e disponibilità e conserva le credenziali nel proprio processo. La policy iniziale prevede costo incrementale zero. |
| Consegna verificabile | Un worker reale deve eseguire almeno un job ripetuto, registrare la ricevuta dell'esperimento e dimostrare che il retry conserva un unico risultato di job. |

Il gateway della [PR Forgia #62](https://github.com/gianpaolobol/Forgia/pull/62) espone in modalità opt-in `/builda/v1/experiments`. Una chiamata reale Forgia → Builda e il successivo retry dopo il riavvio hanno restituito lo stesso ID esperimento, con una sola riga nel registro Builda. Restano aperti il routing AI, il controllo TypeScript completo e la pubblicazione.

## Applicazioni successive

| Applicazione | Contratto da verificare | Test minimo |
| --- | --- | --- |
| World Explorer | Tile e geometrie con schema versionato, coordinate, datum e provenienza. | Confronto a parità di tile con il percorso corrente, avvio con Builda disabilitato e controllo dei bordi. |
| Pianta Libera | Grafo 2D quotato in ingresso e geometria BIM inferita in uscita, con unità esplicite. | Errori di chiusura, scala e topologia su planimetrie separate per edificio. |
| Catasto Italia AI | Poligoni e classi proposte con confidenza e intervento del tecnico per la validazione catastale. | Elaborati sintetici o autorizzati, controllo topologico e tracciabilità delle correzioni. |
| Stampa 3D Bologna | Mesh ottimizzata con unità, tolleranze e parametri di stampa. | Tenuta della mesh, volume, spessore minimo e prova di slicing. |
| MPE e APE Italia | Contratti da definire per controlli formali verificabili. | Validazione su casi fissati prima della sperimentazione. |
