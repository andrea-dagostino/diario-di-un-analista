# Il calo di llama.cpp a concorrenza 8 — indagine sui dati v2

Dati: `results/llama-cpp-np32.csv/.json`, `results/ollama-np32.csv/.json`,
`results/llama-cpp-offload.txt` (tabelle per ripetizione e `samples` per richiesta).

## Cosa dicono i numeri

Aggregato (3 ripetizioni): llama.cpp **c4 78,21 (77,51–79,10) · c8 78,19
(76,88–78,62)**; Ollama np32 **c4 77,41 · c8 91,58**. Per richiesta (generazione,
`tokens / (elapsed_s − ttft_s)`):

| Braccio | c4 (12 richieste) | c8 (12 richieste) | c32 (32 richieste) |
|---|---|---|---|
| llama.cpp | 19,6–20,7 tok/s (elapsed 3,2–3,3 s) | **13,05–13,64 tok/s (elapsed 4,8–5,1 s)** | 15,3–16,0 tok/s |
| Ollama np32 | 19,7–20,0 (elapsed 3,3 s) | 8 richieste 13,0–13,1 (5,0 s) + **4 richieste 19,5–19,7 (3,3 s)** | 13,0–13,8 |

- llama.cpp a c8 è **sistematico**: tutte e 3 le ripetizioni (76,88 / 78,19 / 78,62),
  tutte e 12 le richieste hanno `elapsed_s` 4,77–5,12 s e 13,05–13,64 tok/s: nessun
  retry, nessun errore (`0` righe error/retry/fail nel log filtrato), 36/36 completate,
  nessuna richiesta anomala, nessuna ondata che parte male.
- Il **tratto finale a concorrenza ridotta** c'è per entrambi (finestra scorrevole, 12
  richieste con 8 posti), ma si comporta in modo diverso: in Ollama np32 le ultime 4
  richieste, partite quando i posti si liberano, girano a 19,5–19,7 tok/s (velocità di
  c4, 3,3 s) e portano l'aggregato a 91,58; in llama.cpp le ultime 4 girano a **13,1
  tok/s** come le prime 8 (5,0 s), quindi l'aggregato resta 78,2.
- Il log del server conferma il rallentamento di llama.cpp a 8 (le 3 righe `timings`
  rimaste a c8: `pred_ms` 4872/4872/4727 per 64 token = 12,93/12,93/13,33 tok/s contro
  `pred_ms` ~1800 a c1, ~4000 a c32 = 15,6–15,8 tok/s). Nessun errore/retry nel log.
- **Perché** llama.cpp a 8 completi resti a 13,1 tok/s anche nel tratto in cui restano
  4 richieste, mentre a c4 da solo fa 20,4, **non è nei dati conservati**: il log verbose
  completo non c'è più (solo 9 `timings`), non ci sono errori né preemption (llama.cpp
  non ne ha), e ipotesi di scheduling/batching interno a 8 slot non sono verificabili
  con quello che resta. **Calo non spiegato; a 8 non si conclude.**

## Quanto pesa il tratto a concorrenza ridotta nel salto 90 → 480

- Se il c8 di llama.cpp girasse tutto alla velocità del suo c8 (8 × 13,1 = **104,8
  tok/s**) sarebbe quasi 105 tok/s, non 78; il tratto finale «lento» costa ~26 tok/s.
- Se il tratto finale (4 richieste) girasse come a c4 (19,7 tok/s), come fa Ollama
  np32: 512/(8×13,06) + 256/(4×19,7) = 4,90 + 3,25 = 8,15 s → **94,2 tok/s** (Ollama
  np32 misurato 91,6). Il tratto ridotto spiega ~16 tok/s del divario di llama.cpp.
- Restano comunque **94–105 vs 482**: il salto 8 → 32 è quasi tutto concorrenza piena
  (una sola ondata di 32 contro 8 in volo), non un effetto del tratto finale. Le
  celle c4/c8 (12 richieste) e c32 (32 richieste) non sono a parità di schema: il
  livello 32 è l'unico con una partenza piena unica.

## Cosa servirebbe (per il prossimo articolo, non adesso)

- Una cella per livello con **una sola ondata** (tante richieste quante `C`, oppure
  multiplo esatto di `C`) per evitare il tratto ridotto.
- Log completo o estrazione di tutti i `timings` del server (oggi 9 su 199 righe).
- Ripetere llama.cpp a c8 da solo (senza c4 prima) per escludere un effetto di stato
  del server dopo 36 richieste.
