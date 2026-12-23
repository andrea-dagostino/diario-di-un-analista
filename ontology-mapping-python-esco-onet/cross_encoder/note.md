# Cross-encoder addestrato — numeri aggiornati (bi-encoder Qwen3-4B)

Run su Kaggle T4 (kernel `tangelus/ontology-esco-onet-qwen4b-ce-ct`, 11 min): celle §8 del notebook rieseguite con embedding Qwen3-4B ricodificati; bi-encoder, zero-shot e BCE danno gli stessi numeri del run completo del notebook. Stesso split per occupazione O*NET (seed 42, 455/152/152; 1.134/373/383 coppie gold).

**Loss contrastiva**: `sentence_transformers.cross_encoder.losses.MultipleNegativesRankingLoss` (InfoNCE: dato un gruppo query + 1 positivo + k negativi, il positivo deve avere il logit più alto), `num_negatives=4` negativi in-batch, `scale=10`, sigmoide in ingresso. `OnlineContrastiveLoss` è una loss da bi-encoder e non si usa sul cross-encoder. Gruppi: 1.134 (uno per coppia gold del train), k = 4 o 8 negativi hard dai primi 20 candidati di Qwen3-4B; AdamW, batch 32, max_length 64, lr 2e-5 / 5e-5, 4 epoch, scelta dell'epoch su validation.

| metodo | val top-1 | test top-1 | test condizionale (137) | note |
|---|---:|---:|---:|---|
| bi-encoder Qwen3-4B | 0,6513 | **0,6184 (94/152)** | 0,6861 | tetto recall@10 0,9013 (137/152) |
| cross-encoder zero-shot | 0,5855 | 0,5329 (81/152) | 0,5912 | ms-marco-MiniLM-L-6-v2, 22,7 M |
| cross-encoder BCE | 0,6118 | 0,5461 (83/152) | 0,6058 | config C (hard4-rand1-lr5e-5), val 0,6118 |
| cross-encoder contrastiva | 0,6053 | 0,5592 (85/152) | 0,6204 | config G (hard4-lr5e-5, in-batch 4), epoch 2, val 0,6053 |

- Sweep contrastivo (val top-1): E hard4-lr2e-5 0,6053 (epoch 4); F hard8-lr2e-5 0,5921 (3); G hard4-lr5e-5 0,6053 (2); H hard8-lr5e-5 0,5987 (2). Tempi: sweep BCE 120,0 s, sweep contrastivo 167,3 s (E 33,4 / F 47,1 / G 33,2 / H 47,3). Train top-1 della contrastiva: 0,6396 (455).
- Test: contrastiva − bi-encoder **−5,9 punti** (12 recuperate, 21 perse), bootstrap 95% CI [−13,2, +1,3]; contrastiva − BCE **+1,3 punti** (7 recuperate, 5 perse), CI [−3,3, +5,9]; BCE − bi-encoder −7,3 punti [−15,1, +0,7].
- Loss di training (contrastiva, config G): epoch 1 1,8334 → 2 1,4009 → 3 1,1015 → 4 0,8778 (BCE config C: 0,6182 → 0,3314).
- Lettura: la loss contrastiva batte la BCE di 2 occupazioni su 152 (dentro il rumore) ma resta sotto il bi-encoder. Nessuno dei due addestramenti del cross-encoder paga con Qwen3-4B.

File: `cross_encoder_metrics.csv` (righe bi-encoder, zero-shot, BCE e contrastiva su val/test/train), `cross_encoder_predictions.csv` (152 righe: `bi_*`, `ce_zero_*`, `ce_bce_*`, `ce_contrastive_*`, `llm_*`), `cross_encoder_validation.csv` (sweep BCE + contrastiva, colonna `loss`), `cross_encoder_run_info.json` (loss, iperparametri, tempi), `cross-encoder-test.html` (4 barre + tetto).

---

## Storia: versione con bi-encoder MiniLM (superata)

- **Dati e split**: 2.942 etichette ESCO, 759 titoli O*NET, 1.890 coppie gold forte (492 `exactMatch`, 1.398 `closeMatch`). Split per occupazione O*NET (seed 42, 60/20/20): train 455 occupazioni / 1.134 coppie gold, val 152 / 373, test 152 / 383.
- **Modello**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (22,7 M parametri), `num_labels=1`, BCE sui logit, batch 32, max_length 64, AdamW lr 2e-5, 4 epoch con scelta dell'epoch su validation. Sweep di 4 configurazioni scelto solo su validation (105,9 s di addestramento in tutto; valutazione zero-shot 2,5 s; kernel Kaggle T4 3,5 min).
- **Configurazione scelta (B)**: 8 negativi «hard» dai primi 20 del bi-encoder + 1 casuale per occupazione → 5.229 coppie di training (1.134 positivi, 3.640 hard, 455 casuali; 21,7% di positivi), epoch 1. In tutte le configurazioni l'epoch 1 è la migliore: più epoch peggiorano la validation.
- **Test (152 occupazioni, 10 candidati del bi-encoder)**: tetto recall@10 = 0,7434 (113/152). Top-1: bi-encoder MiniLM 0,4868 (74/152), cross-encoder zero-shot 0,4934 (75/152), cross-encoder addestrato 0,5132 (78/152). Tra le 113 occupazioni con almeno un gold nei top-10: 0,6549 / 0,6637 / 0,6903.
- **Differenza piccola e incerta**: addestrato − bi-encoder = +2,6 punti (+4 query; 7 recuperate, 3 perse), bootstrap 95% CI [−1,3, +6,6]; addestrato − zero-shot = +2,0 punti, CI [−2,0, +5,9]. Con 152 occupazioni una query vale 0,66 punti.
- **Validation (per confronto)**: bi-encoder 0,5329, zero-shot 0,5724, addestrato A (4 hard) 0,5789 su 3.409 coppie, B (8 hard) 0,5855 su 5.229, C (lr 5e-5) 0,5724, D (19 hard) 0,5789 su 10.332. Top-1 sul train dopo l'addestramento: 0,5802 su 455.
- **LLM sullo stesso split di test** (verifica del top-1 del bi-encoder, da `verifiche_llm.csv`): copertura 0,4211 (64/152), precisione tra i confermati 0,7969 (51/64).
