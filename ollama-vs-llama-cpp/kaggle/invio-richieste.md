# Come `local-llm-bench` invia le richieste: finestra scorrevole, non ondate

Codice: `local-llm-bench` commit `8c497c9cc550347885a447f2fc6dfeab0e025885`
(`src/local_llm_bench/bench.py`, funzione `run_level`). Elenco dai dati: serie v2,
`results/*.json` (`samples` per richiesta) e `results/*.csv`.

## Meccanismo esatto nel codice

```python
with ThreadPoolExecutor(max_workers=concurrency) as pool:
    results = list(pool.map(one, range(requests_count)))
```

- `pool.map` **mette in coda tutte le `requests_count` attività subito**; i
  `concurrency` thread del pool prendono la successiva **appena una finisce**.
- Non c'è nessuna barriera né partenza a blocchi: è una **finestra scorrevole di
  `concurrency` richieste in volo**, che resta piena finché restano attività in coda e
  scende solo nel tratto finale, quando ne restano meno di `concurrency`.
- Le richieste partono **contemporaneamente al lancio del livello**? No: le prime
  `C` partono insieme, le altre partono quando un worker si libera. Le risposte sono
  lette in streaming SSE; il `ttft_s` di ogni richiesta è misurato dal proprio invio.
- Non c'è pacing né ritardo artificiale e nessun legame tra richieste: se il server le
  mette in coda (Ollama default), la finestra resta piena e il server serve da solo.

(Nel README del tool la descrizione «al massimo `C` richieste in volo» è già quella
giusta; l'unica precisazione utile sarebbe «finestra scorrevole» invece di «una
richiesta per slot». Nessuna modifica al codice, come da incarico.)

## I numeri che lo mostrano

Caso che discrimina: **Ollama default** (1 slot, serializza; servizio per richiesta
`64 token / ~33,4 tok/s ≈ 1,9 s`), 12 richieste a c4 e a c8.

- **c4** (`results/ollama-default-np.csv`, 3 ripetizioni): `elapsed_s` 22,6–23,4 s;
  **ttft mediana 5,63 s, max 5,83 s**. Con tre ondate separate di 4 (barriera a fine
  ondata) il servizio seriale darebbe TTFT per ondata 0 / 1,9 / 3,8 / 5,7 s, poi
  7,6…13,2 s e 15,0…20,7 s → **ttft max ≈ 20,7 s**. Con la finestra scorrevole la
  richiesta in fondo alla coda ha al massimo `C−1 = 3` richieste davanti →
  **ttft max ≈ 3 × 1,9 = 5,7 s**, che è il misurato (5,83 s).
- **c8**: `elapsed_s` 23,0–23,6 s; **ttft mediana 10,6 s, max 13,5 s**. Ondate 8+4:
  ttft max ≈ (8 + 3) × 1,9 = **20,9 s**. Finestra scorrevole: `(8−1) × 1,9 = 13,3 s`
  → misurato 13,47 s.
- **c32** (32 richieste, 32 worker): tutte le 32 partono insieme in entrambi i modelli;
  ttft max ≈ `31 × 1,9 = 58,9 s` → misurato 59,67 s.
- Distribuzione per richiesta a c4 (`samples`): `elapsed_s` min 1,98 s (la prima
  servita), mediana 7,44 s, max 7,65 s → la maggior parte delle richieste aspetta
  ~3 servizi e poi genera: nessuna con attesa di una seconda ondata (>7,5 s di TTFT).
- **Ollama np32 a c8** (`samples`): 8 richieste con `elapsed_s` ≈ 5,0 s (13,0 tok/s per
  richiesta, concorrenza 8) e 4 con `elapsed_s` ≈ 3,3 s (19,7 tok/s, concorrenza 4):
  sono le ultime 4, partite quando i worker si sono liberati; partenza sfalsata di
  ~0,3 s (4,8–5,1 s) e non un blocco sincrono a +5,0 s. A c4 le 12 richieste hanno tutte
  `elapsed_s` 3,2–3,3 s: con 12 = 3×4 la finestra resta piena e non c'è tratto ridotto.
- Negli altri bracci (llama.cpp, vLLM) le richieste di una cella finiscono quasi
  insieme, quindi `elapsed_s` non distingue i due schemi; a decidere è il codice.

## Come va riscritta la descrizione nel testo

Dove il draft parla di «ondate» (c4 3×4, c8 8+4) e di «coda da quattro», sostituire con:

> Lo strumento manda tutte le richieste del livello a una finestra di `C` posti:
> appena una richiesta finisce, il posto libero prende la successiva. A c4 e c8, con
> 12 richieste, la finestra resta piena e si svuota solo nelle ultime, a concorrenza
> ridotta (a c8: 8 in volo, poi le ultime 4 mentre i primi posti si liberano); a c32
> partono tutte e 32 insieme. Non sono ondate sincrone: con Ollama di default, a c4,
> l'attesa massima è quella di tre richieste in coda (5,8 s), non di due ondate
> (sarebbe ~21 s).

Il punto «a c8 il livello è 8+4» va riscritto come «finestra piena a 8 e poi tratto
finale a concorrenza ridotta», non «due ondate». La «coda da quattro» per llama.cpp
**non** spiega il calo a 8 (vedi `results/calo-llama-cpp-c8.md`).
