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
| `notebook-pi-agent.ipynb` | prova end-to-end con Pi Coding Agent 1.10.0, server MCP via `uvx` pinnato, modello locale `qwen3.5:0.8b` |
| `results-revisione-1.json`, `results-revisione-2.json`, `results-revisione-3.json`, `results-e4.json`, `results-e5-e6.json`, `results-e7-e8.json`, `results-e9.json` | i numeri delle prove |
| `zero_shot_sample.csv`, `zero_shot_prompt.txt`, `seeds_canary.csv`, `seeds_canary2.csv`, `canaries2.csv` | esempi zero-shot, prompt esatto, seed con i canary (40 e 120) |
| `grafici/grafico-zero-shot.html`, `grafici/grafico-varianza-estrazioni.html`, `grafici/grafico-classificatori.html`, `grafici/grafico-regolarizzazione.html` | i grafici nuovi |

Il comando di installazione del server usato nelle prove fissa il commit:

```bash
uvx --from "git+https://github.com/andrea-dagostino/diario-di-un-analista-tools@ce528ed13f09abae3b07d7a4068f983a00491f8c#subdirectory=private-synthetic-data" private-synthetic-data
```
