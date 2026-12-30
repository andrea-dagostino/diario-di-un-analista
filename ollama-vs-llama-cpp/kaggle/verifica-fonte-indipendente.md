# Verifica dello strumento contro una fonte indipendente — llama.cpp, serie v2

Voce 16 (variante di Andrea): i tempi dichiarati dal server contro quelli misurati dal
tool `local-llm-bench`. Fonte: `results/llama-cpp-offload.txt` (estratto del log verbose di
`llama-server` b13793, `--verbose`), CSV/JSON del braccio llama.cpp
(`results/llama-cpp-np32.csv`, `results/llama-cpp-np32.json`), finestre di chiamata dal
kernel log (`results/kernel-v2.log`).

## Metodo

Nel log verbose, ogni risposta HTTP in streaming termina con un chunk che contiene il blocco
`__verbose.timings` prodotto da llama.cpp:

```
"timings": {"cache_n": 24, "prompt_n": 24, "prompt_ms": 55.16, ...,
            "predicted_n": 64, "predicted_ms": 1893.143,
            "predicted_per_second": 33.278}
```

- **Server**: tok/s per richiesta = `timings.predicted_per_second` (velocità di generazione
  dichiarata dal server: differenza tra i millisecondi di generazione e i token predetti).
- **Strumento**: tok/s per richiesta = `tokens / (elapsed_s − ttft_s)` dai `samples` di
  `llama-cpp-np32.json` (generazione dopo il primo token, stesso perimetro del valore del
  server).
- Accoppiamento: ogni chunk del log ha il timestamp del server (es. `2.26.911.276` =
  2 min 26,911 s); sottraendo l'istante di avvio di `llama-server` (dal log del kernel) si
  trova la finestra di chiamata del livello (1 / 4 / 8 / 32) e, per posizione dentro la
  finestra, la ripetizione (1 / 2 / 3). Il confronto è **per richiesta** contro la mediana
  per-richiesta della cella (-livello, ripetizione) dello strumento: i campioni dello
  strumento non hanno un timestamp del server, quindi non c'è accoppiamento 1:1 della stessa
  richiesta, ma confronto con la distribuzione della stessa cella.

## Risultato: 9 richieste con timings nel log filtrato

| Livello | rip. | slot | token | pred_ms | server tok/s | tool gen. mediana tok/s | rapporto server/tool |
|---|---|---|---|---|---|---|---|
| 1 | 2 | 0 | 64 | 1893 | 33,28 | 33,04 | 1,007 |
| 1 | 3 | 0 | 64 | 1797 | 35,05 | 35,53 | 0,987 |
| 1 | 3 | 0 | 64 | 1794 | 35,12 | 35,53 | 0,989 |
| 8 | 1 | 5 | 64 | 4872 | 12,93 | 13,14 | 0,984 |
| 8 | 1 | 7 | 64 | 4872 | 12,93 | 13,14 | 0,984 |
| 8 | 3 | 4 | 64 | 4727 | 13,33 | 13,14 | 1,015 |
| 32 | 2 | 23 | 64 | 4005 | 15,73 | 15,87 | 0,991 |
| 32 | 3 | 28 | 64 | 4032 | 15,63 | 16,03 | 0,975 |
| 32 | 3 | 2 | 64 | 3989 | 15,79 | 16,03 | 0,985 |

- **Rapporto server / strumento: mediana 0,987 · range 0,975–1,015 · scarto massimo 2,5%**
  → i tok/s dello strumento coincidono con quelli dichiarati dal server **entro il 2,5%**
  (mediana −1,3%).
- Il confronto è **per richiesta** (generazione), non per cella: con 9 richieste i campioni
  per cella sono 1–2, non abbastanza per un aggregato di cella.
- I `timings` riportano anche `prompt_n` / `cache_n` (es. riga c8: `prompt_n=1, cache_n=42`),
  coerenti con il riuso del prefisso da parte di Ollama/llama.cpp già dichiarato nei limiti
  (`run-report-v2.md` punto 7).

## Limiti di questa verifica (da dichiarare)

1. **Solo 9 richieste su 199** (198 misurate + 1 warmup): nel notebook v2 il file
   `llama-cpp-offload.txt` è un **estratto filtrato** del log verbose (teneva le righe di
   configurazione/offload), e il log completo `llama-server.log` (~19 MB) viene cancellato
   nel salvataggio finale; solo 9 righe di completamento hanno i `timings`.
   Copertura: c1 (3), c8 (3), c32 (3); **c4: 0 richieste**. Non è un campione casuale: sono
   le righe rimaste nel filtro.
2. **Ripetizione stimata** dalla posizione temporale dentro la finestra del livello (terzi
   della durata); la cella usata per la mediana dello strumento può essere sbagliata di una
   ripetizione (i valori per-richiesta tra ripetizioni sono comunque vicini: p.es. c8 12,5–12,9
   tok/s totali).
3. **Definizione del valore**: il server usa `predicted_per_second`
   (`predicted_n / predicted_ms`; il rapporto dei due campi dà 33,81 vs 33,28 dichiarato per
   la prima riga, ~1,6%: il campo dichiarato è quello di riferimento); lo strumento usa
   `tokens / (elapsed_s − ttft_s)`. Con `tokens / elapsed_s` (che include il prompt) lo
   strumento sta ~2–4% sotto (ultima colonna di dettaglio nel JSON di verifica: p.es. 32,29 vs
   33,28 a c1).
4. Per la prossima serie conviene salvare il log completo o estrarre in un file tutti i
   blocchi `timings` (una riga JSON per richiesta): la verifica coprirebbe tutte le 198
   richieste e si potrebbe fare anche a livello di cella (somma `predicted_n` / somma
   `predicted_ms` contro `agg_tok_s`).

## Frase pronta per l'articolo

> Per controllare lo strumento contro una fonte indipendente abbiamo usato i tempi che
> `llama.cpp` scrive nel proprio log per ogni richiesta (`timings.predicted_per_second`):
> nelle 9 richieste rimaste nell'estratto del log (livelli 1, 8 e 32; il livello 4 non è
> coperto, il log completo non è stato conservato) il tok/s dichiarato dal server e quello
> misurato dallo strumento coincidono entro il **2,5%** (mediana 0,987, range 0,975–1,015):
> lo strumento non stima i tok/s, li legge dal flusso SSE.
