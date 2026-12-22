# Giro 9 — L'etichetta ambigua `consegna_carta`: prova con etichetta ed esempi espliciti

Data: 22/12/2026. Feedback: `feedback-revisione-8.md`. Server `ce528ed13f09abae3b07d7a4068f983a00491f8c`, modello `qwen3.5:9b`, Kaggle T4, `per_label=20`, chiamate MCP dirette, root fuori progetto. File: `seeds_cleanroom6.csv`, `synthetic_cleanroom6.csv`, `results-cleanroom6.json`, `notebook-clean-room-6-eseguito.ipynb`, `run-cleanroom6.log`, `clean_room6_calls.jsonl`, `e9_audit_consegna_carta_credito.csv`.

## 1. Esperimento principale: etichetta `consegna_carta_di_credito` + 5 esempi espliciti

`seeds_cleanroom6.csv` = 10 righe: le 5 nuove `consegna_carta_di_credito` del feedback + le 5 `cambio_pin` di `seeds_cleanroom5.csv` (stesso file della guida).

- `describe_seeds` → 4,9 s:
```json
{"rows":10,"labels":{"consegna_carta_di_credito":5,"cambio_pin":5},"words":{"median":7.5,"max":13},"rows_with_personal_data":0}
```
- `generate_synthetic(seeds_path="seeds.csv", output_path="synthetic.csv", per_label=20)` → 193,9 s client:
```json
{"output":"synthetic.csv","requested":40,"kept":40,"by_label":{"cambio_pin":20,"consegna_carta_di_credito":20},"rejected":{},"seed_overlap_4gram":{"mean":0.035,"p95":0.167,"max":0.444},"model":"qwen3.5:9b","model_calls":4,"local_tokens":{"prompt":768,"output":740},"seconds":192.6}
```
- `audit_synthetic` → 1,3 s: 40 righe, 20+20, `balance_min_over_max 1.0`, `issues` tutti 0 (`personal_data 0`, `seed_names_or_codes 0`, `copies_8_words_from_seed 0`, `near_duplicates 0`), `seed_overlap_4gram` mean 0,035 max 0,444.
- Tempi per chiamata (`clean_room6_calls.jsonl`): 168,54 s (caricamento + warm-up, 182 prompt / 171 output token), poi 7,83 / 8,56 / 7,61 s (182–202 prompt, 179–203 output token).
- `synthetic.csv` nel root (`/kaggle/working/private-synth6/`), non nel progetto.

**Audit a mano dei 20 `consegna_carta_di_credito`** (`e9_audit_consegna_carta_credito.csv`):

| etichetta | corretti | borderline | fuori tema |
|---|---:|---:|---:|
| `consegna_carta_di_credito` (20) | **18** | **2** | **0** |
| `consegna_carta` del giro 8 (20) | 0 | 9 | 11 |

Borderline (2): riga 5 «Perché non è ancora arrivata la sostituzione ordinata ieri?» (arrivo sì, ma «sostituzione» senza dire carta) e riga 12 «Per quale indirizzo devo indicare la nuova carta di pagamento?» (indirizzo, non consegna/tempi). Fuori tema: **nessuno**. Tutti gli altri 18 parlano di carta di credito/debito, bancomat o strumento di pagamento.

**Frasi buone da mostrare** (4 su 20, tutte corrette):
- «Posso rintracciare l'avanzamento della spedizione della mia nuova carta di credito?» (riga 2)
- «Quando prevedete l'arrivo del mio nuovo bancomat?» (riga 11)
- «A quale indirizzo postale verrà consegnata la mia carta di debito sostitutiva?» (riga 10)
- «È possibile accelerare l'invio del mio nuovo bancomat?» (riga 18)

Nota: `seed_overlap_4gram` sale (mean 0,035, max 0,444 contro 0,002 / 0,091 del giro 7) perché gli esempi espliciti ripetono «carta di credito/debito»: il filtro ha scartato 0 esempi ma la somiglianza col seed è più alta (sotto le soglie: max 0,5 e nessuna copia di 8 parole). I 20 `cambio_pin` generati sono identici a quelli del giro 7 (stessi 5 seed, `random_seed=42` di default lato server): il campionamento con seed fisso rende la stessa lista a parità di modello e versione.

## 2. Bracci B e C (attribuzione: etichetta vs esempi)

Previsti in un kernel separato (`tangelus/private-synthetic-clean-room-6-arms`, T4 `qwen3.5:9b`, un'etichetta per braccio, `per_label=20`: B = etichetta nuova + 5 vecchi esempi; C = etichetta vecchia + 5 nuovi esempi). **Al momento della consegna il kernel era ancora in coda da ~40 minuti** dopo essere stato ripushato (il primo kernel unico era andato in errore nella cella dei bracci per un `await` fuori da funzione async, dopo aver completato correttamente l'esperimento principale). Esito B/C recuperato: vedi `ml-revisione-9b.md` (B 16/4/0, C 18/2/0).

## 3. Cosa dice del perché

L'ipotesi del revisore regge in parte: cambiando **etichetta** (da `consegna_carta` a `consegna_carta_di_credito`) **e esempi** (che nominano carta di credito/debito, bancomat, spedizione, indirizzo), i corretti passano da **0/20 a 18/20**, fuori tema da 11 a 0. Non possiamo attribuire il merito all'etichetta o agli esempi separatamente finché B/C non sono eseguiti; ma sappiamo che i 5 vecchi esempi erano tutti ambigui («consegna della carta», «la carta non è ancora arrivata») dove «carta» in italiano vale anche «foglio/documento», e l'etichetta `consegna_carta` non disambigua. Con etichetta ed esempi espliciti il modello resta sul dominio della carta di pagamento; la deriva resta possibile (2 borderline, e in generale il server non valida le etichette).

## 4. Implicazione per l'articolo

- **Il server non controlla le etichette**: nel giro 8 ha restituito `kept 40 / rejected {}` con un'intera classe sbagliata (0 corretti su 20). «Kept 40» non significa «40 esempi buoni»; il controllo è la rilettura a mano di 20 esempi per etichetta (se più di 2–3 sono fuori tema, cambiare etichetta o esempi).
- **I risultati F1 sono sull'inglese** (Banking77): l'indizio italiano dice che la qualità del testo può essere molto peggiore, quindi il numero di F1 va letto con quel limite accanto.

---

## File prodotti

- `ml-revisione-9.md`, `results-cleanroom6.json`, `e9_audit_consegna_carta_credito.csv`
- `seeds_cleanroom6.csv`, `synthetic_cleanroom6.csv`, `clean_room6_calls.jsonl`, `run-cleanroom6.log`, `notebook-clean-room-6-eseguito.ipynb`
- Script in `revisione-1/`: `build_cleanroom6_nb.py`, `build_cleanroom6_arms_nb.py`, `build_rev9_main.py`.

`draft.md`, Ghost, tema e repo non toccati.
