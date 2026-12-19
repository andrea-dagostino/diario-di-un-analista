# Knowledge graph in Python: estrarre entità e relazioni da testi con un LLM locale

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andrea-dagostino/diario-di-un-analista/blob/main/knowledge-graph-python-llm-locale/notebook.ipynb)

Notebook dell'articolo [Knowledge graph in Python: estrarre entità e relazioni da testi con un LLM locale](https://www.diariodiunanalista.it/posts/knowledge-graph-python-llm-locale/) su diariodiunanalista.it (in uscita il 12/1/2027).

Il notebook prende un testo italiano di prova di 159 parole, fa estrarre le triple (soggetto, predicato, oggetto) a un LLM locale via Ollama — `qwen3.5:9b` con una GPU NVIDIA, `qwen3.5:2b` senza — le valida con uno schema Pydantic, normalizza le entità e costruisce un grafo NetworkX colorato per tipo di entità (persona, organizzazione, luogo, prodotto, altro) con due grafici Plotly interattivi. In fondo si interroga il grafo (fatti su un'entità e percorso più corto) e si confrontano le triple con i fatti attesi.

## File

- `notebook.ipynb` — il notebook (34 celle): installa Ollama se manca, avvia il server, estrae, normalizza, costruisce e interroga il grafo.
- `fatti_attesi.csv` — i 22 fatti attesi scritti a mano sul corpus di prova, con il confronto uno per uno con le triple estratte (run `qwen3.5:9b` e prova di controllo `qwen3.5:0.8b`).
- `triple_grezze.csv` — le triple estratte nella run dell'articolo (23, dalla run su Kaggle con GPU T4 e `qwen3.5:9b`).
- `grafici/knowledge_graph.html`, `grafici/gradi.html` — i due grafici Plotly interattivi prodotti dal notebook.

## Ambiente

Colab o Kaggle con GPU da 16 GB (la run dell'articolo è su Kaggle, due GPU T4: 23 triple in 187,0 s). Senza GPU il notebook ripiega su `qwen3.5:2b`; la variabile d'ambiente `KG_MODEL` permette di forzare un altro modello. La prima cella installa Ollama e le librerie con `uv`.
