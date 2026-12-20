# Ontology mapping ESCO–O*NET con un LLM locale

Notebook, dati e grafici del tutorial «Ontology mapping in Python: allineare le professioni di ESCO e O*NET» su [diariodiunanalista.it](https://www.diariodiunanalista.it/).

## Cosa c'è

- `notebook.ipynb` — il notebook completo: download di ESCO (API), O*NET-SOC 31.1 e crosswalk ufficiale ESCO–O*NET; gold forte (exactMatch + closeMatch con URI presenti); grafo SKOS con rdflib; baseline lessicale TF-IDF; embedding multilingue (`paraphrase-multilingual-MiniLM-L12-v2`); Reciprocal Rank Fusion; verifica con `qwen3.5:9b` via Ollama (o `qwen3.5:2b` senza GPU); grafici Plotly.
- `risultati.csv` — tabella dei metodi (lessicale, embedding, RRF, embedding + LLM).
- `verifiche_llm.csv` — una riga per ognuna delle 759 occupazioni di valutazione (prima scelta, similarity, verdetto, motivo, token, secondi).
- `esempi.csv` — gli stessi dati con etichette ESCO italiane.
- `grafici/valutazione.html`, `grafici/similarita.html` — i grafici Plotly interattivi dei metodi e della somiglianza del top-1.
- `grafici/grafo-skos.html` — il grafo SKOS ESCO disegnato: `accountant` e le 12 occupazioni più specifiche (`broader` → `narrower`).
- `grafici/candidati-lessicali.html` — i primi 5 candidati del matching lessicale per tre occupazioni O*NET, in verde quelli nel gold.
- `grafici/candidati-embedding.html` — gli stessi tre titoli con i primi 5 candidati dell'embedding (coseno) e, in tratteggio, la scelta del lessicale.
- `grafici/verifica-per-tipo.html` — i verdetti del LLM sulla prima scelta degli embedding, divisi per tipo di corrispondenza del crosswalk.

## Numeri (run su Kaggle con GPU T4)

- ESCO: 2.942 occupazioni (API pubblica, etichette it + en). O*NET-SOC v31.1: 1.016. Crosswalk ufficiale: 4.253 coppie (exactMatch 498, closeMatch 1.432, broadMatch 2.053, narrowMatch 227, exactISCO 43).
- Gold forte: 759 occupazioni O*NET, 1.890 coppie (40 coppie strong perse: URI ESCO non più presenti in v1.2.1).
- Lessicale TF-IDF: recall@10 50,1% | top-1 26,4%. Embedding: 80,1% | 51,1%. RRF: 71,3% | 36,4% (peggio degli embedding). Embedding + LLM (verifica sul top-1): precisione 81,1% sui confermati, copertura 43,2%; 166.355 token, 1.894 s.

## Fonti e licenze

- ESCO — Commissione europea, riuso libero con attribuzione: <https://esco.ec.europa.eu/>
- Crosswalk ESCO–O*NET: <https://esco.ec.europa.eu/en/use-esco/other-crosswalks>
- O*NET 31.1 — U.S. Department of Labor, CC-BY 4.0: <https://www.onetcenter.org/database.html>
- Modello embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

## Come si esegue

Apri `notebook.ipynb` su Colab o Kaggle con GPU (per `qwen3.5:9b`; serve internet per scaricare i dati e il modello). Senza GPU il notebook usa `qwen3.5:2b`.
