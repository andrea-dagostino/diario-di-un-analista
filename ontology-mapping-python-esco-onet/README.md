# Ontology mapping in Python: ESCO, O*NET e il crosswalk

Notebook, dati e grafici del tutorial «Ontology mapping in Python: come si costruisce (e si misura) un ponte tra ESCO e O*NET» su [diariodiunanalista.it](https://www.diariodiunanalista.it/posts/ontology-mapping-python-esco-onet/).

## Cosa c'è

- `notebook.ipynb` — il notebook completo: download di ESCO (API), O*NET-SOC 31.1 e crosswalk ufficiale ESCO–O*NET; gold forte (exactMatch + closeMatch con URI presenti); grafo SKOS con rdflib; baseline lessicale TF-IDF; embedding con `Qwen/Qwen3-Embedding-4B` (2.560 dimensioni); Reciprocal Rank Fusion; verifica con `qwen3.5:9b` via Ollama (o `qwen3.5:2b` senza GPU); cross-encoder addestrato; fine-tuning LoRA del bi-encoder con `OnlineContrastiveLoss`; grafici Plotly.
- `risultati.csv` — tabella dei metodi (lessicale, embedding, RRF, embedding + LLM).
- `verifiche_llm.csv` — una riga per ognuna delle 759 occupazioni di valutazione (prima scelta, similarity, verdetto, motivo, token, secondi).
- `esempi.csv` — gli stessi dati con etichette ESCO italiane.
- `grafici/` — le 10 figure Plotly interattive:
  - `valutazione.html` — recall@10 e top-1 dei metodi.
  - `similarita.html` — distribuzione della somiglianza della prima scelta (giusta o sbagliata).
  - `crosswalk-ponte.html` — il ventaglio del crosswalk da un'occupazione O*NET ai concetti ESCO, per tipo di corrispondenza (con menu a tendina).
  - `crosswalk-tipi.html` — i cinque tipi del crosswalk e la distribuzione delle coppie per occupazione O*NET.
  - `crosswalk-soc.html` — coppie del crosswalk per gruppo SOC, impilate per tipo di corrispondenza.
  - `grafo-skos.html` — il grafo SKOS ESCO: `accountant` e le 12 occupazioni più specifiche (`broader` → `narrower`).
  - `candidati-lessicali.html` — i primi 5 candidati del matching lessicale per tre occupazioni O*NET, in verde quelli nel gold.
  - `candidati-embedding.html` — gli stessi tre titoli con i primi 5 candidati dell'embedding (coseno) e, in tratteggio, la scelta del lessicale.
  - `cross-encoder-test.html` — top-1 sul gold dei metodi di riordino (bi-encoder, zero-shot, BCE, contrastiva) sulle 152 occupazioni di test, con il tetto recall@10.
  - `verifica-per-tipo.html` — i verdetti del LLM sulla prima scelta degli embedding, divisi per tipo di corrispondenza del crosswalk.

## Esperimenti aggiuntivi

- `cross_encoder/` — il cross-encoder `cross-encoder/ms-marco-MiniLM-L-6-v2` addestrato sul gold del train con due loss (BCE e `MultipleNegativesRankingLoss`, contrastiva). File: `cross_encoder_metrics.csv` (bi-encoder, zero-shot, BCE e contrastiva su val/test/train), `cross_encoder_predictions.csv` (152 righe di test: `bi_*`, `ce_zero_*`, `ce_bce_*`, `ce_contrastive_*`, `llm_*`), `cross_encoder_validation.csv` (sweep delle 8 configurazioni × epoch, colonna `loss`), `cross_encoder_run_info.json` (loss, iperparametri, tempi), `note.md` (numeri, lettura e storia della versione MiniLM superata).
- `bi_encoder_contrastive/` — fine-tuning LoRA di `Qwen/Qwen3-Embedding-4B` con `OnlineContrastiveLoss` (r=16, alpha=32, 11.796.480 parametri addestrabili). File: `metrics.csv` (base e fine-tuned su val/test/full), `predictions.csv` (152 righe di test: top-1 base e fine-tuned, score, in gold), `sweep_validation.csv` (4 configurazioni × 3 epoch), `run_info.json` (LoRA, loss, parametri, sweep, tempi, VRAM), `note.md` (numeri, lettura e il collasso in fp16 della prima esecuzione).

## Numeri (run su Kaggle con GPU T4)

- ESCO: 2.942 occupazioni (API pubblica, etichette it + en). O*NET-SOC v31.1: 1.016. Crosswalk ufficiale: 4.253 coppie (exactMatch 498, closeMatch 1.432, broadMatch 2.053, narrowMatch 227, exactISCO 43).
- Gold forte: 759 occupazioni O*NET, 1.890 coppie (40 coppie strong perse: URI ESCO non più presenti in v1.2.1).
- Lessicale TF-IDF: recall@10 0,5007 | top-1 0,2635 (50,1% | 26,4%). Embedding Qwen3-Embedding-4B: recall@10 0,8946 | top-1 0,5995 (89,5% | 60,0%). RRF: recall@10 0,7602 | top-1 0,3755 (76,0% | 37,6%, peggio degli embedding). Embedding + LLM (verifica sul top-1): 305/382 = 0,7984 di precisione sui confermati (79,8%), copertura 382/759 = 0,5033 (50,3%); 166.282 token, 1.754,52 s.
- Cross-encoder (test, 152 occupazioni; tetto recall@10 0,9013): bi-encoder Qwen3-4B 0,6184 | zero-shot 0,5329 | BCE 0,5461 | contrastiva 0,5592. Validazione: bi-encoder 0,6513, zero-shot 0,5855, BCE 0,6118 (config C), contrastiva 0,6053 (config G). Verifica LLM sullo stesso split di test: copertura 0,4605, precisione 0,8000.
- Bi-encoder LoRA `OnlineContrastiveLoss` (k4-lr2e-5, epoch 1): test top-1 0,6645 (101/152) contro 0,6184 (94/152) della base (+4,6 punti, bootstrap 95% CI [−0,7, +9,9]); full 759 top-1 0,6390 (485) e recall@10 0,9157 (695) contro 0,5995 (455) e 0,8946 (679); val 0,6842 (104/152).

## Fonti e licenze

- ESCO — Commissione europea, riuso libero con attribuzione: <https://esco.ec.europa.eu/>
- Crosswalk ESCO–O*NET: <https://esco.ec.europa.eu/en/use-esco/other-crosswalks>
- O*NET 31.1 — U.S. Department of Labor, CC-BY 4.0: <https://www.onetcenter.org/database.html>
- Modello embedding: `Qwen/Qwen3-Embedding-4B` (Apache-2.0), 2.560 dimensioni.
- Cross-encoder: `cross-encoder/ms-marco-MiniLM-L-6-v2` (22,7 M parametri).

## Come si esegue

Apri `notebook.ipynb` su Colab o Kaggle con GPU (per `qwen3.5:9b` e per gli embedding; serve internet per scaricare i dati e il modello). Senza GPU il notebook usa `qwen3.5:2b`.
