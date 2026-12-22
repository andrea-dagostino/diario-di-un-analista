# Giro 9b — Bracci B e C: etichetta vs esempi espliciti

Data: 22/12/2026. Kernel `tangelus/private-synthetic-clean-room-6-arms`: **COMPLETE** (T4, `qwen3.5:9b`, server `ce528ed13f09abae3b07d7a4068f983a00491f8c`, `per_label=20`, una sola etichetta per braccio, chiamate MCP dirette). File: `e9b_audit_B.csv`, `e9b_audit_C.csv`, `results-cleanroom6-arms.json`, `synthetic_B.csv`, `synthetic_C.csv`, `calls6_B.jsonl`, `calls6_C.jsonl`, `run-cleanroom6-arms.log`; `results-cleanroom6.json` aggiornato con `arms_B_C`.

## Setup e risultati tecnici

- **Braccio B**: etichetta nuova `consegna_carta_di_credito` + i 5 **vecchi** esempi ambigui (`Non ho ancora ricevuto la carta`, …).
  `requested 20, kept 20, rejected {}, model_calls 2, prompt 384, output 405, seconds 169.4` (prima chiamata 162,71 s con caricamento, seconda 6,65 s; overlap mean 0,047 max 0,2).
- **Braccio C**: etichetta vecchia `consegna_carta` + i 5 **nuovi** esempi espliciti (carta di credito/debito, bancomat).
  `requested 20, kept 20, rejected {}, model_calls 2, prompt 398, output 388, seconds 14.5` (7,55 s + 6,91 s, modello già caldo; overlap mean 0,061 max 0,5 — al limite della soglia, 0 scartati).

## Audit a mano (stessi criteri del giro 8)

| braccio | etichetta | esempi | corretti | borderline | fuori tema |
|---|---|---|---:|---:|---:|
| A (giro 9) | `consegna_carta_di_credito` | nuovi espliciti | 18 | 2 | 0 |
| **B** | `consegna_carta_di_credito` | vecchi ambigui | **16** | **4** | **0** |
| **C** | `consegna_carta` | nuovi espliciti | **18** | **2** | **0** |
| (giro 8) | `consegna_carta` | vecchi ambigui | 0 | 9 | 11 |

- **B, borderline (4)**: riga 3 «Ho controllato il pacco postale ma non c'è traccia della mia adesione alla carta.» (frase incoerente), riga 7 «Da quando ho richiesto l'attivazione sono passati alcuni giorni senza ricevere nulla.» (non dice cosa), riga 10 «Vorrei cambiare metodo di recapito urgente poiché la vecchia indirizzo risulta bloccato.» (recapito/indirizzo, senza carta), riga 14 «Posso verificare lo stato dell'ordine per la consegna del nuovo conto?» (conto, non carta).
  Esempi B: «Quando arriverà la mia nuova carta di credito?» · «La spedizione della carta è in ritardo rispetto alla scadenza promessa.» · «Sembra che il corriere non abbia consegnato il pacco con la carta di credito.»
- **C, borderline (2)**: riga 7 «Il nuovo documento plastificato mi sarà spedito via posta ordinaria o raccomandata?» (documento, ambigua), riga 19 «Ho ordinato una nuova tessera e mi chiedo se l'hai ricevuta» (frase sgrammaticata).
  Esempi C: «Qual è la data stimata per l'arrivo del mio bancomat?» · «È possibile monitorare la spedizione della mia tessera bancaria?» · «Posso tracciare il pacco contenente la mia carta di debito?»

## Conclusione sull'attribuzione

**Bastano gli esempi espliciti da soli** (C: 18/20 corretti, 0 fuori tema anche con l'etichetta vecchia `consegna_carta`), e **anche l'etichetta esplicita da sola** risolve quasi tutto (B: 16/20 corretti, 0 fuori tema contro 0/20 del giro 8), ma lascia 4 borderline con frasi più incoerenti. Il lift maggiore viene dagli esempi che nominano esplicitamente carta di credito/debito/bancomat; l'etichetta `consegna_carta_di_credito` aiuta ma da sola non basta a evitare frasi strane. Con entrambi (giro 9) si ottiene 18/20, come con i soli esempi nuovi: la leva è la chiarezza degli esempi; etichetta+esempi insieme è la configurazione consigliata.
