# Generazione di dati sintetici con Ollama

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andrea-dagostino/diario-di-un-analista/blob/main/generazione-dati-sintetici-ollama/notebook.ipynb)

Notebook dell'articolo sulla generazione di dati sintetici con Ollama e un server MCP su diariodiunanalista.it.

Il notebook fa la parte di un agente di coding: avvia il server MCP `private-synthetic-data` con `uvx` e gli passa solo i percorsi dei file. Il server legge gli esempi privati, messaggi di clienti di una banca presi da Banking77 (PolyAI, CC BY 4.0), e genera esempi sintetici etichettati con un modello Ollama in locale. Poi un classificatore TF-IDF con regressione logistica misura quanto aiutano i sintetici, quanto vale un esempio sintetico rispetto a uno vero e quanto i sintetici somigliano agli esempi di partenza.

Gli output sono quelli di una run su Kaggle con GPU T4 e `qwen3.5:9b`. I grafici in `grafici/` sono pagine HTML interattive fatte con Plotly, pubblicate con GitHub Pages. Il codice usa `uv`, Ollama, l'SDK MCP, pandas, scikit-learn e Plotly.
