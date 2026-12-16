# Serie temporali con scikit-learn: previsioni senza leakage

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/andrea-dagostino/diario-di-un-analista/blob/main/serie-temporali-scikit-learn/notebook.ipynb)

Notebook dell'articolo [Serie temporali con scikit-learn: previsioni senza leakage](https://www.diariodiunanalista.it/posts/serie-temporali-scikit-learn/) su diariodiunanalista.it (in uscita il 22/12/2026).

Il notebook mostra come prevedere la temperatura minima giornaliera di Melbourne con un regressore di scikit-learn, costruendo lag e medie mobili che usano solo il passato, validando con `TimeSeriesSplit` e confrontando il risultato con le baseline naive e con ARIMA. L'ultima parte ripete il confronto tra split casuale e `TimeSeriesSplit` su tre serie. I grafici sono interattivi e fatti con Plotly.

Il codice usa pandas, scikit-learn, statsmodels, matplotlib e Plotly, e gira su CPU in pochi secondi su Colab o Kaggle. La prima cella installa le librerie con `uv`.
