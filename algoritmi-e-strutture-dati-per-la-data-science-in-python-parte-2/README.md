# Algoritmi e strutture dati per la data science in Python - Parte 2

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andrea-dagostino/diario-di-un-analista/blob/main/algoritmi-e-strutture-dati-per-la-data-science-in-python-parte-2/notebook.ipynb)

Notebook dell'articolo [Algoritmi e strutture dati per la data science in Python - Parte 2](https://www.diariodiunanalista.it/posts/algoritmi-e-strutture-dati-per-la-data-science-in-python-parte-2/) su diariodiunanalista.it (in uscita il 9/2/2027).

Ricorsione, tabelle hash e grafi in Python, con codice eseguito e tempi misurati: `look_for_key` sulle scatole di *Grokking Algorithms*, limite di ricorsione del call stack, `flatten_record` su un JSON annidato, Fibonacci ingenua vs memoization vs `lru_cache`, una `HashTable` minima con chaining e resize (fattore di carico 0,75, aggiornamento di una chiave esistente che non fa crescere la tabella) e il caso di collisione che la fa degenerare (con il confronto sul numero di bucket occupati), conteggio di frequenze con `dict`/`Counter`/`defaultdict` (stopword escluse, sigle tenute), ricerca in lista vs `bisect` vs `dict` con memoria con `tracemalloc` e punto di pareggio (n = 10.000, k ricerche, mediana di 11 con min–max, anche con bersagli assenti), BFS e DFS sul grafo dei link interni del blog (test che l'ordine iterativo coincide con il ricorsivo, grafo orientato e componenti connesse) e costo O(V+E) su grafi sintetici deterministici, con esperimento a V fisso che varia il numero di archi, fit sui punti out-degree 2–16 con residui e misura di push e stack massimo della DFS iterativa.

## File

- `notebook.ipynb` — il notebook (43 celle, 26 di codice, più la cella finale di markdown con le soluzioni degli esercizi), solo libreria standard e Plotly.
- `link-graph.csv` — il grafo dei link interni congelato: 200 archi `source,target` tra i 108 post pubblicati del blog.
- `link-graph-meta.json` — data dell'export (2026-12-21), elenco dei 108 post con titolo e URL, nodi isolati e gradi.
- `export_link_graph.py` — lo script che rigenera i due file via Ghost Admin API (`limit=100`, paginazione, solo `status:published`).
- `ricerca.csv`, `ricerca-pareggio.csv`, `ricerca-assenti.csv`, `memoria.csv`, `fibonacci.csv`, `hashtable.csv`, `hashtable-crescita.csv`, `grafi.csv`, `grafi-e-fisso.csv` — i numeri prodotti dalla run.
- `grafici/ricerca-benchmark.html`, `grafici/ricerca-pareggio.html`, `grafici/fibonacci-benchmark.html`, `grafici/grafi-bfs-dfs.html`, `grafici/grafi-scalabilita.html`, `grafici/grafi-e-fisso.html` — le sei figure Plotly.

## Ambiente

CPU, nessuna GPU, nessun dataset esterno: Colab o Kaggle vanno bene così. La run dell'articolo è in locale su Linux x86_64, 2 CPU AMD EPYC (Python 3.14.9, Plotly 7.2.0, circa 160 secondi; la run precedente su Intel Xeon impiegava circa 90 secondi e i tempi assoluti sono cambiati di conseguenza). I tempi assoluti dipendono dalla macchina e non sono confrontabili con altre. Se `link-graph.csv` e `link-graph-meta.json` non sono nella cartella di lavoro, il notebook li scarica da questo repository.
