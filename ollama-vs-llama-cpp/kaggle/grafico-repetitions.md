# Grafico quarto — `repetitions.html` (le tre ripetizioni)

- **File**: `results/repetitions.html` (19,2 KB) e `repetitions.html` in
  `repos/diario-di-un-analista/ollama-vs-llama-cpp/grafici/`; copia in `kaggle/`.
  **URL**: https://andrea-dagostino.github.io/diario-di-un-analista/ollama-vs-llama-cpp/grafici/repetitions.html
  **MD5**: `b7f5a427a4cfcda702245896e1b633cf` (uguale in `results/` e in repo).
  Sorgente: cella 14 di `notebook.ipynb` / `build_notebook.py` (nuovo blocco «Quarto
  grafico», dopo `ttft.html`), generato dai 4 CSV `results/*.csv` (48 righe `agg_tok_s`,
  mediana con `statistics.median`), non a mano. `notebook-eseguito.ipynb` aggiornato
  (cella 14 + riga `scritto repetitions.html` dall'esecuzione locale; il run Kaggle v2
  non aveva questo blocco). I due HTML precedenti non sono stati toccati nel repo
  (MD5 Pages invariati: `7740e7d6…` / `572f18e8…`).
- **Screenshot**: `results/screenshot-repetitions-740.png` e
  `results/screenshot-repetitions-360.png` (anche in `kaggle/`), presi dopo il layout
  finale: 740 px — gruppi affiancati, steli, punti, trattini, annotazione, legenda in
  basso su una riga, assi 0–550; 360 px — nessuna sovrapposizione né taglio, legenda
  leggibile (4 righe a destra del titolo x, dentro l'iframe 460).
- **Pubblicazione**: commit Cavalorn Bot `0252ef245d9a9c24a14bf9393dd0c18482c86850` su
  `main` locale; **push bloccato dal gate** (approvazione richiesta in modalità
  single-query) → da pushare dal coordinatore. Prima del push l'URL risponde **404**
  (verificato); dopo il push verificare 200 e MD5 `b7f5a427a4cfcda702245896e1b633cf`.
- **Conformità §11**: x numerica 0–3 con offset fissi -0,30/-0,10/+0,10/+0,30 e tick
  1/4/8/32; stelo min–max 1 px al 35%; punti cerchio 8 px al 62% con bordo bianco 1 px;
  mediana trattino 16×2,5 px al 100% (marker `line-ew`, misura in px anche a 360);
  y lineare 0–550 tick 0…500; colori/nomi di `throughput.html`; annotazione
  «Punti: le 3 ripetizioni · trattino: mediana» in alto a sinistra; legenda in basso
  (`y -0.22`, `b 104`, 12 px, niente bordo); hover `closest` con `customdata` italiano
  (`… · 32 richieste · mediana 409,94 tok/s (rep 306,58 / 409,94 / 417,72)`); altezza 460;
  `responsive`, `displayModeBar: false`; margini 360: `l 52, r 10, t 34, b 120`,
  legenda `y -0,30`, font 11.
- **Scostamenti dalla §11**: (a) icona di legenda «pallino + trattino» ottenuta con una
  traccia fantasma fuori area (punto a -0,49/-50, `hoverinfo: skip`, clippata: non si
  vede) perché Plotly una sola traccia non disegna linea+marker nella legenda; (b) a
  360 px la legenda va su 4 righe affiancate a destra del titolo x invece che orizzontale
  su una riga (nessuna sovrapposizione: opzione di ripiego ammessa dalla spec); (c) il
  `<title>` del file usa per intero il `title` iframe proposto in §11.
