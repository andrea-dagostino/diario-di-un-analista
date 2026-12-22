# Revisione post pubblicazione — giro 7: quanti esempi privati servono, clean room 5×2, tempi, frasi in italiano

Data: 22/12/2026. Feedback: `feedback-revisione-6.md`. Server pinnato `ce528ed13f09abae3b07d7a4068f983a00491f8c`; modello `qwen3.5:9b` su Kaggle T4 (kernel `tangelus/private-synthetic-clean-room-5`); seed 42. Dati in `results-revisione-7.json`, `results-cleanroom5.json`, `synthetic_cleanroom5.csv`, `seeds_cleanroom5.csv`, `clean_room_calls.jsonl`, `notebook-clean-room-5-eseguito.ipynb`, `run-cleanroom5.log`.

---

## 1. Quanti esempi privati per etichetta usa il server

**Codice** (`private-synthetic-data/src/private_synthetic_data/server.py`):
- riga 171: `references = rng.sample(pool, min(examples_per_prompt, len(pool)))`;
- riga 117: `examples_per_prompt: int = 5,` (default);
- `pool` è la lista di tutti gli esempi di quell'etichetta (righe 135–137 e 167), e a ogni chiamata il server ne campiona al più 5 a caso.

Quindi: **il server mette nel prompt al massimo 5 esempi per etichetta**. Con 8 esempi privati non ne usa 8: ne prende 5 a caso per chiamata (gli 8 restano nel pool e cambiano da chiamata a chiamata). Con **1 solo esempio** non c'è errore né etichetta saltata: `min(5, 1) = 1`, il prompt ha 1 riferimento. L'unico caso rifiutato è un'etichetta senza alcun esempio (`These labels have no seeds: ...`).

**Prova** (run T4, `qwen3.5:9b`, 2 etichette, `per_label=2`):
- **1 esempio per etichetta** (2 righe in `seeds.csv`): `requested 4, kept 4` (2+2), `rejected {}`, `model_calls 3`, `seconds 4.2`, overlap 0,0. Funziona; `prompt_tokens` per chiamata **141–142**.
- **5 esempi per etichetta**: `prompt_tokens` per chiamata **182–189**.
- **8 esempi per etichetta** (stesso file più 3 per classe): `prompt_tokens` per chiamata **180–189**, uguale al caso 5. Conferma che con 8 il server ne usa 5, non 8.
- Il consiglio va quindi tarato: **5 esempi per etichetta bastano al prompt**; averne 8 serve solo a variare il campione di 5 tra una chiamata e l'altra (utile, ma non perché il prompt sia più lungo).

---

## 2. Clean room con 5 esempi per classe (2 etichette × 5 = 10 righe, italiano)

`seeds_cleanroom5.csv` (10 righe: `consegna_carta` ×5, `cambio_pin` ×5), root `/kaggle/working/private-synth` fuori dal progetto, `per_label=20`.

- `describe_seeds` → 4,9 s:
```json
{"rows":10,"labels":{"consegna_carta":5,"cambio_pin":5},"words":{"median":6.5,"max":10},"rows_with_personal_data":0}
```
- `generate_synthetic(seeds_path="seeds.csv", output_path="synthetic.csv", per_label=20)` → 185,6 s (185,6 è il tempo del client MCP; il server dichiara `seconds: 184.2`):
```json
{"output":"synthetic.csv","requested":40,"kept":40,"by_label":{"cambio_pin":20,"consegna_carta":20},"rejected":{},"seed_overlap_4gram":{"mean":0.002,"p95":0.0,"max":0.091},"model":"qwen3.5:9b","model_calls":4,"local_tokens":{"prompt":742,"output":727},"seconds":184.2}
```
- `audit_synthetic` → 1,3 s: 40 righe, 20+20, `balance_min_over_max 1.0`, tutti gli `issues` a 0.
- `synthetic.csv` scritto in root (`/kaggle/working/private-synth/synthetic.csv`), non nel progetto (`written_in_root: true`, `written_in_project: false`).

**Frasi generate in italiano** (`synthetic_cleanroom5.csv`; estratti):
- `cambio_pin`: «Qual è la procedura per aggiornare il codice segreto?»
- `cambio_pin`: «Devo andare in filiale per sostituire il PIN?»
- `consegna_carta`: «La busta con il documento non è giunta alla mia indirizzo.»
- `consegna_carta`: «Avete ricevuto la mia richiesta di spedire la documentazione?»

Sono in italiano e della classe giusta, ma si vede il limite del modello: «codice segreto» al posto di PIN, «alla mia indirizzo» (errore di accordo), «Quando mi aspettavo di ricevere il pacco, ma finora nulla.» (frase zoppa). Con 10 seed e 9b la resa testuale è decente ma non da pubblicazione.

---

## 3. Tempi: perché 188,6 s per 40 esempi e 0,93 s/esempio sugli 800

**Chiamate della clean room 5×2** (4 chiamate da 10 esempi, da `clean_room_calls.jsonl`):

| chiamata | prompt token | output token | secondi (client) |
|---:|---:|---:|---:|
| 1 | 182 | 171 | **166,37** |
| 2 | 182 | 187 | 5,92 |
| 3 | 189 | 182 | 5,80 |
| 4 | 189 | 187 | 6,07 |

**Ripartizione dai log Ollama** (`ollama.log`, stessi task):
- chiamata 1 (task 0): `prompt eval time = 71,89 s / 182 token` (2,53 tok/s: è il primo prompt con grafo/warm-up), `eval time = 5,20 s / 171 token` (**32,7 tok/s**), `total time = 77,09 s`; i restanti ~89 s del client (166,4 − 77,1) sono il caricamento del modello sulla GPU.
- chiamate 2–4: `prompt eval time ≈ 0,25 s / 182–189 token` (712–751 tok/s), `eval time = 5,5–5,8 s` (32,2–32,9 tok/s), `total time = 5,8–6,0 s`.
- **Quindi**: il primo lotto paga ~89 s di caricamento + ~72 s di warm-up + 5 s di generazione = 166 s; dal secondo lotto in poi si va a **~6 s per 10 esempi = ~0,6 s per esempio a modello caldo**. La media di 40 esempi (184,2 s) è 4,6 s/esempio perché l'avvio pesa su 40 righe; su 800 esempi lo stesso avvio si spalma: 744,1 s / 800 = **0,93 s/esempio** (run pubblicata, T4).
- Verifica incrociata: nella clean room precedente (2×2, `run-cleanroom.log`) la prima chiamata era 164,1 s e le successive 7,69 / 8,11 / 8,66 s; stessa forma.

**Frase suggerita per la nota**: «La prima chiamata paga il caricamento del modello: sulla T4 sono ~166 s (circa 90 s di load, 72 s di warm-up del primo prompt, 5 s di generazione). Dal secondo lotto in poi servono ~6 s per 10 esempi (~0,6 s per esempio); su 800 esempi il costo di avvio si spalma e la media è 0,93 s per esempio.»

---

## File prodotti

- `ml-revisione-7.md`, `results-revisione-7.json`, `results-cleanroom5.json`
- `notebook-clean-room-5-eseguito.ipynb`, `run-cleanroom5.log`, `clean_room_calls.jsonl`, `seeds_cleanroom5.csv`, `synthetic_cleanroom5.csv`
- Script in `revisione-1/`: `build_cleanroom5_nb.py`, `build_rev7_deliverables.py`.

`draft.md`, Ghost, tema e repo non toccati.
