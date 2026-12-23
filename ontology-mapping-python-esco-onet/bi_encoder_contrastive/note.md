# Bi-encoder con `OnlineContrastiveLoss` — LoRA su Qwen3-Embedding-4B

Kernel Kaggle T4 `tangelus/ontology-esco-onet-bi-encoder-contrastive` (v4, ~35 min): fine-tuning del bi-encoder del pezzo con la loss contrastiva letterale di sentence-transformers, `OnlineContrastiveLoss(model, distance_metric=SiameseDistanceMetric.COSINE_DISTANCE, margin=0.5)`, col suo hard mining online nel batch. Stesso split del pezzo (seed 42: 455/152/152 occupazioni; gold forte 1.890 coppie; embedding base in cache).

**Modello e LoRA**: `Qwen/Qwen3-Embedding-4B`, PEFT LoRA r=16, alpha=32, dropout 0.05 su `q_proj, k_proj, v_proj, o_proj` (task FEATURE_EXTRACTION), 11.796.480 parametri addestrabili (0,29% dei 4,02 Mld), gradient checkpointing, base in fp16; parametri LoRA tenuti in fp32 con forward in `autocast` fp16. Batch 32 = 16 positivi + 16 negativi per passo (richiesto dal hard mining della loss), 71 passi per epoca, AdamW lr 1e-5 o 2e-5, clip 1.0, 3 epoch con scelta dell'epoca su validation.

**Dati di training** (solo train): 1.134 coppie positive + negativi hard dai primi 20 candidati del Qwen3-4B base (k=4 → 1.820, k=8 → 3.640) + 1 casuale per occupazione (455). Coppie totali: 3.409 (k=4) e 5.229 (k=8).

| metodo | val top-1 | test top-1 | full 759 top-1 | full recall@10 |
|---|---:|---:|---:|---:|
| Qwen3-Embedding-4B base | 0,6513 (99/152) | 0,6184 (94/152) | 0,5995 (455) | 0,8946 (679) |
| LoRA OnlineContrastiveLoss (k4-lr2e-5, epoch 1) | **0,6842 (104/152)** | **0,6645 (101/152)** | **0,6390 (485)** | **0,9157 (695)** |

- Test: +4,6 punti (94 → 101; 12 recuperate, 5 perse), bootstrap 95% CI [−0,7, +9,9]; recall@10 sul test invariato a 0,9013 (137/152) — il tetto per un reranker non cambia. Val: +3,3 punti (99 → 104); recall@10 val 0,9474 (144/152). Full: +4,0 punti, recall@10 +2,1 (679 → 695).
- Sweep su validation (val top-1): k4-lr1e-5 0,6447 → 0,6711 (ep 2) → 0,6579; k8-lr1e-5 0,6447 → 0,6645 → 0,6645; k4-lr2e-5 0,6842 (ep 1) → 0,6711 → 0,6776; k8-lr2e-5 0,6776 → 0,6711 → 0,6842 (ep 3). Scelta: k4-lr2e-5, epoch 1 (a pari val top-1 con k8-lr2e-5 ep 3, vince l'epoca più bassa).
- Costo: ~126 s per epoca, ~380 s per configurazione (3 epoche + eval), sweep totale 1.672,4 s (~28 min), kernel ~35 min; VRAM di picco 8,66 GB; 11,8 M parametri addestrabili.
- **La prima esecuzione è collassata** (loss 1,87 al primo passo poi 0,0; embedding NaN; val top-1 0,0 in tutte le configurazioni): con i parametri LoRA e gli stati di Adam in fp16 i gradienti andavano in overflow. Non è la loss: tenendo i parametri LoRA in fp32 con autocast fp16 (stessi dati, stessa loss, stessi iperparametri) l'addestramento è regolare. Anche lr 1e-7 nella prova precedente collassava: era lo stesso overflow, non il learning rate.
- Lettura: il fine-tuning LoRA con la loss contrastiva letterale migliora il bi-encoder di ~4,6 punti sul test e ~4 sul set intero, con un intervallo di confidenza che tocca lo zero (una query vale 0,66 punti); migliora anche il recall@10 (tetto del reranker) sul set intero. Nessun collasso con la versione stabilizzata; da tenere presente che senza fp32 per l'adapter la loss di hard mining va in NaN al primo passo.

File: `notebook.ipynb` (8 celle) + `build_notebook.py`, `metrics.csv` (base e fine-tuned su val/test/full), `sweep_validation.csv` (12 righe: configurazione × epoca con loss di training e val), `predictions.csv` (152 righe di test: top-1 base e fine-tuned, score, in gold), `run_info.json` (LoRA, loss, parametri, sweep, tempi, VRAM), `run_stdout.txt`.
