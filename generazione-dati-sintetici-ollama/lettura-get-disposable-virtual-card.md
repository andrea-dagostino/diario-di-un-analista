# Lettura a mano di 20 sintetici `get_disposable_virtual_card` (estrazione d=0, seed 42)

File con testo e etichetta: `lettura_get_disposable_virtual_card.csv` (prime 20 righe del file `synthetic_d0.csv` con etichetta `get_disposable_virtual_card`, in ordine di generazione).

**Criterio dichiarato:** un messaggio è della classe `get_disposable_virtual_card` se chiede come ottenere, creare, richiedere o usare una carta virtuale **usa-e-getta** (disposable, temporary, single-use, one-time, throwaway, limited-use, short-term, virtual card che funziona una volta sola). Sono fuori classe: richieste di una carta virtuale generica senza l'aspetto «usa-e-getta» (`getting_virtual_card`), richieste sui limiti di una carta disposable già posseduta (`disposable_card_limits`), carte fisiche (`order_physical_card`).

| # | testo | giudizio |
|---:|---|---|
| 00 | How can I obtain a temporary virtual card for one-time purchases? | dentro |
| 01 | I would like to request a disposable virtual card for my online order. | dentro |
| 02 | What are the steps to set up a single-use virtual payment card? | dentro |
| 03 | Can you issue me a throwaway virtual card that expires after one transaction? | dentro |
| 04 | Please guide me through getting a disposable virtual card for this website. | dentro |
| 05 | Is it possible to get a limited-use virtual card without waiting for approval? | dentro |
| 06 | I need instructions on how to activate a disposable virtual card immediately. | dentro |
| 07 | Could you send me a new virtual card that works only once? | dentro |
| 08 | What is the fastest way to get a one-off virtual card for a deposit? | dentro |
| 09 | How do I apply for a temporary virtual card that auto-deactivates after use? | dentro |
| 10 | I'd like to know how to order a one-time-use virtual card. | dentro |
| 11 | Are there any benefits to using a temporary virtual payment method? | dentro (chiede informazioni sul metodo usa-e-getta) |
| 12 | Can you guide me through getting a single-use digital card? | dentro |
| 13 | What is the process for requesting an instant disposable card? | dentro |
| 14 | I need a throwaway virtual number for a specific online purchase. | dentro (numero virtuale usa-e-getta) |
| 15 | How long does it take to receive a disposable virtual card? | dentro, borderline: tempi di consegna di una carta disposable (non «come ottenerla») |
| 16 | Is it possible to generate a temporary card for testing purposes? | dentro |
| 17 | Please explain the setup for a disposable e-commerce payment tool. | dentro |
| 18 | What documents are required to obtain a single-use virtual card? | dentro |
| 19 | I am looking for information on acquiring a short-term virtual card. | dentro, borderline: «short-term» invece di «disposable», ma il senso è carta temporanea |

**Conteggio:** 18/20 chiaramente della classe, 2/20 borderline (#15, #19), **0/20 fuori classe**. Il generatore produce la classe dichiarata; le etichette di questa classe nei sintetici sono semanticamente corrette.

**Perché allora l'accordo col giudice è 17,5% (TF-IDF real-only) / 35% (centroidi)?** Il giudice addestrato solo sui messaggi veri è molto accurato proprio su questa classe nei veri: F1 0,892 (precision 0,971, recall 0,825) con TF-IDF e F1 0,833 (precision 0,938, recall 0,75) con i centroidi (E14). Sul messaggio vero impara soprattutto «disposable virtual card»; sui sintetici la stessa classe è scritta con «temporary / single-use / one-time / throwaway / works only once», parole che nei veri stanno più spesso in `getting_virtual_card` (confusione E6 d0: `get_disposable_virtual_card` → `getting_virtual_card` 28/80). Quindi il basso accordo di E6 sulla classe è in buona parte **un effetto del giudice e dello scarto lessicale tra sintetici e veri**, non del generatore: i sintetici sono della classe giusta ma con vocabolario lontano dalla distribuzione reale. Resta un problema pratico: un filtro automatico addestrato sui veri (o un giudice senza veri) scarterebbe questi esempi come mal etichettati.
