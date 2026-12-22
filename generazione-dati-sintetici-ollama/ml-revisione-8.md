# Giro 8 — Audit degli esempi generati in italiano (`synthetic_cleanroom5.csv`, clean room 5×2, T4 `qwen3.5:9b`)

Data: 22/12/2026. Feedback: `feedback-revisione-7.md`. File: `e8_audit_consegna_carta.csv` (colonne `riga,text,label,giudizio`, 40 righe: righe 1–20 `cambio_pin`, 21–40 `consegna_carta`; `riga` = numero di riga nel file dopo l'intestazione).

Criteri: **corretto** = parla di carta di pagamento / bancomat / PIN o password della carta; **borderline** = consegna o spedizione in generale (pacco, merce, plico, corrispondenza) o cambio password/codice generico senza carta; **fuori tema** = documenti, lettere, buste, raccomandate, verbali, pratiche, altro.

## Conteggi

| etichetta | corretti | borderline | fuori tema |
|---|---:|---:|---:|
| `consegna_carta` (20) | **0** | **9** | **11** |
| `cambio_pin` (20) | **14** | **5** | **1** |

Su 20 `consegna_carta`: **0 corretti, 9 borderline, 11 fuori tema**. Su 20 `cambio_pin`: **14 corretti, 5 borderline, 1 fuori tema**.

## `consegna_carta`: nessuno parla di una carta

**Nessuno dei 20 testi contiene la parola «carta»** (né credito/debito/bancomat). I due esempi mostrati in articolo sono **entrambi fuori tema**:
- riga 23: «Avete ricevuto la mia richiesta di spedire la documentazione?» → fuori tema
- riga 37: «È possibile accelerare la spedizione del documento fisico?» → fuori tema

Fuori tema (11): righe 21 «La busta con il documento non è giunta alla mia indirizzo.», 23 «Avete ricevuto la mia richiesta di spedire la documentazione?», 28 «Ho controllato le buste postali ma la mia non c'è.», 31 «Quando prevede l'invio della documentazione cartacea?», 32 «Non ho trovato la busta nella cassetta postale, è stata persa?», 34 «Posso avere conferma che la lettera sia già in consegna?», 36 «Ho controllato più volte ma la comunicazione scritta non è arrivata.», 37 «È possibile accelerare la spedizione del documento fisico?», 38 «Sembra che la raccomandata sia rimasta al servizio postale da giorni.», 39 «Ho bisogno di sapere se mi invierete le copie cartacee entro fine settimana.», 40 «La pratica è stata chiusa ma non ho ancora ricevuto il verbale in originale.»

Borderline (9): righe 22 (pacco), 24 (articolo ordinato), 25 (merce), 26 (pacco), 27 (corrispondenza), 29 (plico), 30 (materiale necessario), 33 (richiesta inviata), 35 (plico).

**Frasi corrette da mostrare in `consegna_carta`: non ce ne sono.** Non è possibile indicarne due senza inventare: l'unica cosa onesta è tenere i due esempi attuali con il commento «sono da scartare: parlano di documenti, non della carta» oppure rigenerare. Se servono due frasi italiane buone per la tabella, si possono usare due `cambio_pin` corrette (oltre alle due già in articolo, righe 2 e 14): riga 16 «Qual è la procedura per cambiare il codice di sblocco della carta prepagata?» e riga 20 «Voglio aggiornare il PIN della mia carta principale a un numero più sicuro.».

## `cambio_pin`: 14 corretti

Corretti (14): righe 2, 5, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18, 19, 20. Borderline (5): righe 1 («codice segreto»), 4 («numero di accesso»), 6 («vecchio codice»), 10 («password personale»), 15 («password personalizzata»). Fuori tema (1): riga 3 «Come faccio a reimpostare il PIN sblocco telefono?» (PIN del telefono, non della carta).

## Causa

I 5 esempi privati di `consegna_carta` parlano tutti di «carta non ancora ricevuta / quando consegnate la carta», ma l'etichetta `consegna_carta` è dominata dal concetto generico di *consegna/spedizione*: il modello (9b, italiano, temperatura 0.9) completa lo schema con pacco, merce, busta, documentazione, lettera, verbale — senza mai nominare una carta. Con 5 esempi quasi identici non c'è varietà che ancori «carta di pagamento» e l'etichetta composta non basta al modello.
**Limite da scrivere in articolo**: «l'etichetta e la varietà dei 5 esempi non impediscono derive di tema; il file va riletto a mano» (e, se si vuole ridurre il rischio, usare un'etichetta più esplicita come `consegna_carta_di_pagamento` e esempi che nominino sempre la carta).
