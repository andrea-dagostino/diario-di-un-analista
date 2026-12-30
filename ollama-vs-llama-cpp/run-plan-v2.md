# Run plan v2 — `ollama-vs-llama-cpp` (congelato prima del lancio)

Data: 30/12/2026 UTC · Decisione di Andrea: **opzione C**, una sola sessione, serie unica;
la serie nuova **sostituisce** la vecchia (nessun confronto tra run, nessun numero misto).
Questo file è **congelato al lancio**: dopo il lancio non si tocca nulla. Se un braccio
fallisce o un numero è strano, si registra e si dichiara, non si cambia configurazione.

## Kernel
- Nuovo kernel Kaggle: **`tangelus/ollama-vs-llama-cpp-v2`** (T4, internet, GPU singola
  vincolata con `CUDA_VISIBLE_DEVICES=0` per tutti e 4 i bracci; il runner ne assegna due
  fisiche ma si usa solo CUDA0 — verificato nel log di ogni braccio).
- Tutto in una sessione, un braccio dopo l'altro (nessun server attivo mentre gira il
  successivo), pulizia finale di GGUF/binari così l'output scaricato è leggero.

## Versioni (pinnate)
| Runtime | Versione | Installazione |
|---|---|---|
| Ollama | **0.40.26** | `curl -fsSL https://ollama.com/install.sh \| OLLAMA_VERSION=0.40.26 sh`, assert su `ollama --version` |
| llama.cpp | **b13793** | prebuilt `llama-b13793-bin-ubuntu-cuda-12.8-x64.tar.gz` + `cudart-llama-b13793-bin-ubuntu-cuda-12.8-x64.tar.gz`, `LD_LIBRARY_PATH` con tutte le cartelle `.so*` |
| vLLM | **0.36.0** | `uv pip install --system vllm==0.36.0`, assert versione |
| Tool | `local-llm-bench` @ `8c497c9cc550347885a447f2fc6dfeab0e025885` | `uvx --from git+…@SHA#subdirectory=local-llm-bench` |

## Modelli
- Ollama e llama.cpp: `bartowski/Qwen2.5-7B-Instruct-GGUF`, file
  `Qwen2.5-7B-Instruct-Q4_K_M.gguf` (4,68 GB), nome Ollama `qwen25-7b-q4km`.
- vLLM: `Qwen/Qwen2.5-7B-Instruct-AWQ` (AWQ, `--served-model-name qwen25-7b`); vLLM 0.36.0
  rifiuta il GGUF in `ModelConfig` (differenza di quantizzazione dichiarata in tabella).

## I 4 bracci (flag esatti)
| Braccio | Etichetta CSV | Env/flag | Contesto per slot |
|---|---|---|---|
| Ollama default | `ollama-default-np` | `CUDA_VISIBLE_DEVICES=0 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_CONTEXT_LENGTH=2048`, `OLLAMA_NUM_PARALLEL` non impostato | 2.048 token (1 slot) |
| Ollama np32 | `ollama-np32` | come sopra + `OLLAMA_NUM_PARALLEL=32` | 2.048 token × 32 slot = 65.536 |
| llama.cpp | `llama-cpp-np32` | `CUDA_VISIBLE_DEVICES=0`, `-m GGUF --alias qwen25-7b-q4km --host 127.0.0.1 --port 8081 -ngl 99 -c 65536 -np 32 --no-warmup --verbose` | 2.048 token (`n_ctx_slot=2048`, da verificare nel log) |
| vLLM AWQ | `vllm-awq` | `CUDA_VISIBLE_DEVICES=0`, `vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --served-model-name qwen25-7b --host 127.0.0.1 --port 8000 --max-model-len 2048 --kv-cache-memory-bytes 4294967296 --enforce-eager` | 2.048 token per richiesta |

### Flag vLLM verificato sulla 0.36.0
`--kv-cache-memory-bytes` **esiste** in vLLM 0.36.0: `vllm/engine/arg_utils.py` riga 1442
(`cache_group.add_argument("--kv-cache-memory-bytes", …)`, campo `CacheConfig.kv_cache_memory_bytes:
int | None`; doc: «Size of KV Cache per GPU in bytes … when not-None ignores
gpu_memory_utilization»). Non si usa quindi `--gpu-memory-utilization 0.90` (che prenotava
6,21 GiB di KV usandone il 3,5%).

**Dimensionamento KV (vLLM)**: per Qwen2.5-7B AWQ in fp16 la KV misurata nei log della
serie v1 è 56,3 KiB/token (6,21 GiB / 115.712 token; Ollama: 3.584 MiB / 65.536 = 56,0
KiB/token). Caso peggiore richiesto: 32 richieste × 2.048 token = 65.536 token →
65.536 × 56,3 KiB ≈ **3,52 GiB**. Scelta: **4 GiB = 4.294.967.296 byte** (~74.500 token di
capacità, ≥ 32 richieste a 2.048 token). Atteso nei log: `Maximum concurrency for 2,048
tokens per request: ~36x`, 0 preemption a 32 richieste; VRAM attesa ≈ pesi 5,5 GiB +
attivazione 1,4 GiB + KV 4 GiB ≈ 10,9 GiB (≈11,7 GB), contro i 12,09 GB di prima.

**Verifica nel log**: per vLLM si salva il log completo e si estrae
`Maximum concurrency`, `num_gpu_blocks`, eventuali righe `preempt`/`Preemption` e la KV
allocata; per ollama si estraggono `n_ctx`, `num_parallel`, KV size; per llama.cpp
`n_ctx_slot`, `n_slots`, KV size, offload. Gli estratti vanno in `results/`.

## Griglia, domande, seed
- Concorrenza: **1, 4, 8, 32** richieste concorrenti; **3 ripetizioni** per cella.
- Richieste per livello-ripetizione: **c1 = 10** (3 × 10 = 30 richieste a c1),
  **c4 = 12**, **c8 = 12**, **c32 = 32** (una wave piena a 32). Totale per braccio e
  ripetizione: 10 + 12 + 12 + 32 = 66 richieste; 198 per braccio su 3 ripetizioni;
  792 sui 4 bracci.
- Domande: **12 domande distinte in italiano** (`results/questions_it.txt`, le stesse 12
  dello smoke/confronto), `--prompt-file` di `local-llm-bench`, ciclate in ordine per
  richiesta (i 32 di c32 ripetono il ciclo: 12+12+8). Niente prompt identico → si toglie il
  limite della cache del prefisso.
- `max_tokens=64`, `temperature=0`, streaming SSE; warmup = 1 richiesta non misurata per
  braccio (`--warmup`), esclusa dalle misure.
- Seed: non passato dal tool (nessun seed esplicito); `temperature=0`. Limite dichiarato.
- Niente `--requests` diverso da quanto sopra; comando tool per ogni braccio:
  `local-llm-bench --base-url … --model … --label <braccio> --concurrency 1,4,8,32 --requests <per livello?>`
  → il tool ha un solo `--requests` per tutti i livelli: si invoca **una volta per livello**
  con `--concurrency L --requests R --repeats 3` (i CSV vengono concatenati in
  `results/<braccio>.csv` con lo stesso schema), così c1 ha 10 richieste e c32 ne ha 32.
  Se la concatenazione non è praticabile si usa `--requests 12` per c4/c8 e `--requests 32`
  per c32 lo stesso per livello.

## Stime (dai tempi reali della serie v1)
- Setup: GGUF 45–50 s; Ollama install+create ~100 s; llama download+ready ~90 s; vLLM
  install+ready ~270 s.
- Griglia per braccio (3 ripetizioni × 66 richieste, 64 token): Ollama default ~4 min
  (plus warmup ~150 s), Ollama np32 ~3 min, llama.cpp ~1,5 min, vLLM ~4 min.
- Totale atteso: **~15–20 min di GPU** in una sessione, più coda Kaggle.

## Output e sostituzione della serie
- `results/` → nuovo (CSV per braccio, `summary.csv`, `run-meta.json`, log e estratti,
  `notebook-eseguito.ipynb`, grafici HTML rifatti con la stessa `grafici-spec.md`).
- Vecchia serie → `results-v1-archivio/` (storico, non numeri del pezzo).
- Grafici: stessi 4 colori/legenda/ordine/altezza 460/nota della spec approvata; cambiano
  solo i numeri. Iframe del draft non si toccano (già height 460).
- Confronto con/senza: **fuori** dalla nuova serie (non serve più; resta solo l'archivio).
