# Run v2 `ollama-vs-llama-cpp` — report numerico (serie unica)

Kernel: **`tangelus/ollama-vs-llama-cpp-v2`**, COMPLETE 30/12/2026 15:48:36 UTC, una sola
sessione Kaggle. Configurazione congelata prima del lancio in `run-plan-v2.md` (non
modificata dopo). **Serie unica**: i numeri di questo report sostituiscono la serie v1
(archiviata in `results-v1-archivio/`, non usata qui e senza confronti).

Ambiente: Tesla T4 (il runner ne assegna due fisiche, 15.360 MiB nominali; **tutti i bracci
girano su una GPU sola** con `CUDA_VISIBLE_DEVICES=0`, verificato nei log). Prompt: **12
domande italiane distinte** (`results/questions_it.txt`) ciclate via `--prompt-file`;
`max_tokens=64`, `temperature=0` (nessun seed esplicito), streaming SSE; warmup non
misurato (uno per braccio, al primo livello). Griglia 1/4/8/32 × **3 ripetizioni**;
richieste per livello/ripetizione: **c1 = 10, c4 = 12, c8 = 12, c32 = 32** (30 + 36 + 36
+ 96 = 198 richieste per braccio; **792 totali, 0 fallite**, 0 OOM). 16 righe di
`summary.csv` (4 bracci × 4 livelli).

Versioni: Ollama **0.40.26**, llama.cpp **b13793**, vLLM **0.36.0** (`Qwen/Qwen2.5-7B-Instruct-AWQ`),
tool `local-llm-bench` @ `8c497c9cc550347885a447f2fc6dfeab0e025885`.
Modello: GGUF `Qwen2.5-7B-Instruct-Q4_K_M.gguf` (4,68 GB) per Ollama e llama.cpp; AWQ per
vLLM (stesso base, quantizzazione diversa: dichiarata).

## Configurazione verificata nei log (contesti pari per slot)
| Braccio | Flag / env | Contesto per slot | Verifica log |
|---|---|---|---|
| Ollama default | `CUDA_VISIBLE_DEVICES=0 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_CONTEXT_LENGTH=2048`, `OLLAMA_NUM_PARALLEL` non impostato | 2.048 (1 slot) | log: `OLLAMA_NUM_PARALLEL:0`, `OLLAMA_CONTEXT_LENGTH:2048`, `n_ctx_slot = 2048` |
| Ollama np32 | come sopra + `OLLAMA_NUM_PARALLEL=32` | 2.048 × 32 = 65.536 | log: `OLLAMA_NUM_PARALLEL:32`, `n_ctx_slot = 2048` |
| llama.cpp | `-ngl 99 -c 65536 -np 32 --no-warmup --verbose` | 2.048 (`n_ctx_slot`) | `n_slots = 32, n_ctx_slot = 2048`; `offloaded 29/29 layers to GPU`; 0 CPU; `CUDA0` only (0 `CUDA1`); `CUDA0 model buffer 4168.09 MiB`; GPU1 0 MiB |
| vLLM AWQ | `--max-model-len 2048 --kv-cache-memory-bytes 4294967296 --enforce-eager` | 2.048 | `reserved 4.0 GiB … for KV Cache as specified by kv_cache_memory_bytes`; `GPU KV cache size: 74,880 tokens, Maximum concurrency for 2,048 tokens per request: 36.56x`; **0 righe preemption** |

KV vLLM: 4 GiB (4.294.967.296 byte) → 74.880 token (≥ 65.536 = 32 × 2.048, 36,56×);
nessuna preemption nei log della griglia. Flag verificato sul sorgente 0.36.0
(`--kv-cache-memory-bytes`, `CacheConfig.kv_cache_memory_bytes`) e confermato nel log
(`non-default args: … 'kv_cache_memory_bytes': 4294967296`). Non si usa
`--gpu-memory-utilization 0.90`.

---

## Tabella 1 — Throughput: tok/s aggregati (mediana, min–max su 3 ripetizioni)

| Braccio | conc. 1 | conc. 4 | conc. 8 | conc. 32 |
|---|---|---|---|---|
| Ollama default | 32,58 (31,47–35,28) | 33,97 (32,88–34,31) | 33,41 (32,55–33,43) | 33,22 (32,89–33,37) |
| Ollama `NUM_PARALLEL=32` | 32,88 (32,33–33,27) | 77,41 (75,99–77,54) | 91,58 (89,49–92,30) | **409,94** (306,58–417,72) |
| llama.cpp `-np 32` | 32,05 (31,14–34,63) | 78,21 (77,51–79,10) | 78,19 (76,88–78,62) | **481,92** (332,52–491,66) |
| vLLM AWQ | 16,24 (16,22–16,32) | 61,67 (53,11–63,69) | 91,76 (88,53–94,04) | **384,64** (304,31–392,07) |

tok/s mediani per richiesta: c1 → default 32,76 · np32 32,97 · llama.cpp 32,29 · vLLM
16,28; c32 → default 2,02 · np32 12,99 · llama.cpp 15,26 · vLLM 12,15.

## Tabella 2 — TTFT: tempo alla prima risposta (mediana, min–max su 3 ripetizioni, secondi)

| Braccio | conc. 1 | conc. 4 | conc. 8 | conc. 32 |
|---|---|---|---|---|
| Ollama default | 0,042 (0,038–0,056) | 5,634 (5,602–5,852) | 10,604 (10,494–10,928) | **29,823** (29,670–30,516) |
| Ollama `NUM_PARALLEL=32` | 0,042 (0,039–0,058) | 0,062 (0,060–0,157) | 0,094 (0,087–0,228) | **0,272** (0,174–1,882) |
| llama.cpp `-np 32` | 0,040 (0,034–0,058) | 0,056 (0,056–0,145) | 0,084 (0,079–0,237) | **0,162** (0,116–2,068) |
| vLLM AWQ | 0,129 (0,128–0,131) | 0,199 (0,198–0,200) | 0,325 (0,323–0,500) | **1,090** (1,077–1,452) |

TTFT max per richiesta a conc. 32 (mediana delle 3 ripetizioni): Ollama default **59,669 s**;
Ollama np32 0,292 s; llama.cpp 0,174 s; vLLM 1,100 s. (A c8: default 13,467 s, np32
0,101 s, llama.cpp 0,088 s, vLLM 0,330 s; a c4: default 5,825 s.)

## Tabella 3 — VRAM di picco (GB = GiB, picco per GPU) e richieste completate/fallite

| Braccio | VRAM picco mediana (max) | Completate/fallite c1 · c4 · c8 · c32 (somma 3 rip.) |
|---|---|---|
| Ollama default | 4,435 (4,435) | 30/0 · 36/0 · 36/0 · 96/0 |
| Ollama `NUM_PARALLEL=32` | 8,222 (8,228) | 30/0 · 36/0 · 36/0 · 96/0 |
| llama.cpp `-np 32` | 7,786 (7,800) | 30/0 · 36/0 · 36/0 · 96/0 |
| vLLM AWQ | 11,290 (11,292) | 30/0 · 36/0 · 36/0 · 96/0 |

Totale 792 richieste, 0 fallite, nessun OOM. VRAM picco = massimo per GPU via `nvidia-smi`
(MiB/1024); una GPU sola per tutti i bracci (GPU1 a 0 MiB verificata su llama.cpp).

---

## Tempi (da `run-meta.json` e dai CSV)
Download GGUF 44,0 s · install Ollama 25,3 s · `ollama create` 33,7 s · Ollama default
ready 16,1 s · Ollama np32 ready 4,3 s · llama.cpp download+estrazione 15,1 s · llama ready
68,0 s · install vLLM 54,2 s · vLLM ready 140,0 s.
**Wall del braccio (comprende warmup e avvii del tool)**, cioè `grid_<braccio>_s` =
somma delle 4 invocazioni `uvx`: Ollama default 544,2 s · Ollama np32 137,5 s · llama.cpp
208,9 s · vLLM 208,1 s.
**Griglia misurata** (somma dei 12 `elapsed_s` dei CSV, warmup escluso): Ollama default
**381,3 s** · Ollama np32 **130,3 s** · llama.cpp **132,6 s** · vLLM **199,5 s**.
(La differenza tra i due valori è il warmup non misurato + gli avvii delle 4 invocazioni
del tool per livello.)

## Anomalie e limiti da dichiarare

1. **llama.cpp a conc. 8 fermo a 78,19 tok/s** (c4 78,21): il livello 8 non aggiunge
   throughput a llama.cpp in questa griglia; a 8 richieste Ollama np32 (91,58) e vLLM
   (91,76) lo superano. A 32 resta il più veloce (481,92).
2. **Variabilità a conc. 32**: in una delle 3 ripetizioni i tre bracci paralleli scendono
   (llama.cpp 332,52 vs 481,92/491,66; Ollama np32 306,58 vs 409,94/417,72; vLLM 304,31 vs
   384,64/392,07) e i TTFT massimi salgono (llama.cpp 2,068 s, np32 1,882 s). Le mediane
   restano i valori in tabella, con il range dichiarato.
3. **Ollama default serializza**: tok/s piatti ~33 da c4 in su, TTFT mediana che cresce
   5,6 → 10,6 → 29,8 s (coda).
4. **Quantizzazione diversa per vLLM**: AWQ contro GGUF Q4_K_M (pesi non identici).
5. **vLLM**: `--enforce-eager`, FlashAttention 2 non supportata su T4; KV fissata a 4 GiB
   (non a 0,90 di util): VRAM 11,29 GB vs 12,09 della configurazione precedente.
6. **Risposte corte**: `max_tokens=64` per richiesta (limite dichiarato, non allungato in
   questo giro).
7. **12 domande distinte, ciclate (cache del prefisso non esclusa)**: le 12 domande si
   ripetono tra i livelli e, a c32, nelle due passate (q1–12, q1–12, q1–8): niente più 32
   prompt identici contemporanei, ma Ollama **riusa il prefisso** (log `cached n_tokens`
   24–47 token, decine di volte in `ollama-default.log` e `ollama-np32.log`) mentre vLLM
   no (`Prefix cache hit rate: 0.0%` in tutti i 20 campioni del log). I TTFT non sono di
   richieste indipendenti.
8. **Seed**: nessun seed esplicito, `temperature=0`.
9. **Contesti pari per slot** (2.048) su Ollama e llama.cpp; per Ollama default 1 slot;
   llama.cpp `n_slots = 32`; `n_ctx_slot = 2048` verificato.
10. **Bracci in sequenza, server fermi tra un braccio e l'altro** (`stop_server` + attesa
    GPU libera): un solo modello in GPU alla volta.

## File
- `results/summary.csv` — 16 righe (4 bracci × 4 livelli): mediane/min/max tok/s, per-req,
  TTFT, TTFT max, VRAM, completate.
- `results/ollama-default-np.csv/.json`, `ollama-np32.csv/.json`, `llama-cpp-np32.csv/.json`,
  `vllm-awq.csv/.json` — 12 righe di griglia per braccio (48 righe totali).
- `results/vllm-config.txt`, `results/ollama-default-config.txt`,
  `results/ollama-np32-config.txt`, `results/llama-cpp-offload.txt` — estratti log di
  configurazione (KV, contesto, device).
- `results/ollama-default.log`, `ollama-np32.log`, `vllm-awq.log`, `kernel-v2.log`,
  `run-meta.json`, `questions_it.txt`.
- `results/throughput.html`, `results/ttft.html` (stessa spec di design; PNG 740/360 in
  `results/screenshot-*.png`), `results/notebook-eseguito.ipynb` (output dal log del kernel
  v2: l'API Kaggle non espone `__notebook__.ipynb`), `results/notebook-eseguito.ipynb`.
- Serie v1: `results-v1-archivio/` (storico, non usata).
