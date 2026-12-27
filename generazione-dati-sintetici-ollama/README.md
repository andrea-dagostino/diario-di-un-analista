# Generazione di dati sintetici con Ollama

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andrea-dagostino/diario-di-un-analista/blob/main/generazione-dati-sintetici-ollama/notebook.ipynb)

Notebook dell'articolo sulla generazione di dati sintetici con Ollama e un server MCP su diariodiunanalista.it.

Il notebook fa la parte di un agente di coding: avvia il server MCP `private-synthetic-data` con `uvx` e gli passa solo i percorsi dei file. Il server legge gli esempi privati, messaggi di clienti di una banca presi da Banking77 (PolyAI, CC BY 4.0), e genera esempi sintetici etichettati con un modello Ollama in locale. Poi un classificatore TF-IDF con regressione logistica misura quanto aiutano i sintetici, quanto vale un esempio sintetico rispetto a uno vero e quanto i sintetici somigliano agli esempi di partenza.

Gli output sono quelli di una run su Kaggle con GPU T4 e `qwen3.5:9b`. I grafici in `grafici/` sono pagine HTML interattive fatte con Plotly, pubblicate con GitHub Pages. Il codice usa `uv`, Ollama, l'SDK MCP, pandas, scikit-learn, sentence-transformers e Plotly.

## Revisione del 22/12/2026

Le misure aggiunte dopo la prima pubblicazione, con lo stesso server (`private-synthetic-data` al commit `ce528ed13f09abae3b07d7a4068f983a00491f8c`):

| File | Cosa contiene |
|---|---|
| `notebook-zero-shot-canary.ipynb` | baseline zero-shot dal solo nome dell'etichetta; recall del filtro dati personali e test con 40 canary nei seed |
| `notebook-e4-varianza.ipynb` | cinque estrazioni indipendenti di classi, seed e generazione |
| `notebook-e5-e6-classificatori.ipynb` | classificatore a embedding (all-MiniLM-L6-v2), augmentation classica EDA, fedeltà delle etichette, braccio «veri + altrettanti veri» alla pari (590 righe) |
| `notebook-e7-e8-controlli.ipynb` | griglia di `C` per embedding e TF-IDF, seed duplicati 11 volte, C scelto in CV; differenze appaiate seed+zero-shot / seed+sintetici |
| `notebook-e10-e12-e14.ipynb` | C scelto in CV raggruppata per seed (validazione solo su messaggi veri), resa e F1 con i 120 canary, accuratezza dei giudici su 400 messaggi veri |
| `notebook-e11-embedding-5estrazioni.ipynb` | embedding sulle cinque estrazioni, C scelto in CV raggruppata in ognuna |
| `notebook-e13-canary-deboli.ipynb` | canary su nomi minuscoli e indirizzi in forma libera (formati che il filtro non riconosce) |
| `notebook-e15-sbilanciamento-eseguito.ipynb` | perché il calo di F1 con i 120 canary è sbilanciamento e non contenuto: sette bracci a C=1 sull'estrazione pubblicata (d=0, seed 42) |
| `notebook-pi-agent.ipynb` | prova end-to-end con Pi Coding Agent 1.10.0, server MCP via `uvx` pinnato, modello locale `qwen3.5:0.8b` |
| `results-revisione-1.json` … `results-revisione-4.json`, `results-e4.json`, `results-e5-e6.json`, `results-e7-e8.json`, `results-e9.json`, `results-e10-e12-e14.json`, `results-e11.json`, `results-e13.json`, `results-e15.json`, `e13_analysis.json` | i numeri delle prove |
| `zero_shot_sample.csv`, `zero_shot_prompt.txt`, `seeds_canary.csv`, `seeds_canary2.csv`, `canaries2.csv`, `seeds_canary3.csv`, `canaries3.csv` | esempi zero-shot, prompt esatto, seed con i canary (40, 120 e i formati deboli) |
| `lettura-get-disposable-virtual-card.md`, `lettura_get_disposable_virtual_card.csv` | lettura a mano di 20 sintetici della classe `get_disposable_virtual_card` |
| `grafici/grafico-zero-shot.html`, `grafici/grafico-varianza-estrazioni.html`, `grafici/grafico-classificatori.html`, `grafici/grafico-regolarizzazione.html`, `grafici/grafico-e10-c-validato.html`, `grafici/grafico-e11-guadagni-embedding.html` | i grafici nuovi |

Il comando di installazione del server usato nelle prove fissa il commit:

```bash
uvx --from "git+https://github.com/andrea-dagostino/diario-di-un-analista-tools@ce528ed13f09abae3b07d7a4068f983a00491f8c#subdirectory=private-synthetic-data" private-synthetic-data
```

Anche `notebook.ipynb` (la cella che imposta `SERVER_SOURCE`) ha come valore predefinito questo commit: è l'unica modifica alla cella dopo la run del 17/12/2026, quindi gli output salvati vengono dalla run originale (che installava il server da un dataset Kaggle privato, prima che il repo fosse pubblico) e il print di `tool source` mostra l'URL senza `@ce528ed…`. `results.json` è il `results-pubblicato.json` della run pubblicata.
