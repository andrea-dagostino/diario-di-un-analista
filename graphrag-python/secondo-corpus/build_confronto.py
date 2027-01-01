"""Build confronto.json/md: pre-index estimate (graphrag-cost 0.2.0) vs measured index."""

import json
from pathlib import Path

SECOND = Path(__file__).resolve().parent
estimate = json.loads((SECOND / 'stima-pre-indice-v0.2.0.json').read_text())
actual = json.loads((SECOND / 'consuntivo-indice.json').read_text())
snapshot = json.loads((SECOND / 'snapshot.json').read_text())

P_DEFAULT = (0.02, 0.10, 0.01)
P_TODAY = (0.03, 0.12, 0.01)


def with_prices(block: dict, prices) -> dict:
    prompt, completion, embedding = prices
    cost = (block['prompt_tokens'] * prompt / 1e6 + block['completion_tokens'] * completion / 1e6
            + estimate['embedding_tokens'] * embedding / 1e6)
    return {**block, 'cost_usd': round(cost, 4)}


low_default = with_prices(estimate['low'], P_DEFAULT)
high_default = with_prices(estimate['high'], P_DEFAULT)
low_today = with_prices(estimate['low'], P_TODAY)
high_today = with_prices(estimate['high'], P_TODAY)
actual_default = actual['cost_default_prices_usd']
actual_today = actual['cost_today_list_prices_usd']

confronto = {
    'corpus': {
        'source': snapshot['source'], 'licence': snapshot['licence'],
        'config': snapshot['config'], 'split': snapshot['split'],
        'frozen_at': snapshot['frozen_at'], 'documents': snapshot['n_rows'],
        'chars': estimate['chars'], 'tokens_o200k': estimate['tokens'],
        'text_units': estimate['text_units'], 'excluded': 'posting_id e testo in comune con i 372 annunci del pezzo',
    },
    'estimate_before_index': {
        'tool': 'graphrag-cost 0.2.0 (commit 01b45a8)',
        'default_prices': {'low': low_default, 'high': high_default,
                           'prices': '0,02 / 0,10 / 0,01 USD per 1M'},
        'today_list_prices': {'low': low_today, 'high': high_today,
                              'prices': '0,03 / 0,12 / 0,01 USD per 1M'},
        'old_minutes_forecast_v0_1_0': {'low': 5.1, 'high': 7.9},
    },
    'actual_index': actual,
    'comparison': {
        'cost_default_in_interval': low_default['cost_usd'] <= actual_default <= high_default['cost_usd'],
        'cost_today_in_interval': low_today['cost_usd'] <= actual_today <= high_today['cost_usd'],
        'reports_in_interval': low_default['reports'] <= actual['reports'] <= high_default['reports'],
        'calls_in_interval': low_default['llm_calls'] <= actual['chat_calls'] <= high_default['llm_calls'],
        'prompt_tokens_in_interval': low_default['prompt_tokens'] <= actual['prompt_tokens'] <= high_default['prompt_tokens'],
        'completion_tokens_in_interval': low_default['completion_tokens'] <= actual['completion_tokens'] <= high_default['completion_tokens'],
        'minutes_forecast_v0_1_0_in_interval': False,
        'minutes_ratio_actual_to_forecast': [round(actual['wall_minutes'] / 7.9, 2),
                                             round(actual['wall_minutes'] / 5.1, 2)],
    },
}
(SECOND / 'confronto-secondo-corpus.json').write_text(json.dumps(confronto, indent=1, ensure_ascii=False))

rows = [
    ('Documenti', '—', str(actual['documents'])),
    ('Caratteri', '—', f"{estimate['chars']:,}".replace(',', '.')),
    ('Token o200k', f"{estimate['tokens']:,}".replace(',', '.'), '—'),
    ('TextUnit (1200/100)', str(estimate['text_units']), str(actual['text_units'])),
    ('Community / report', f"{low_default['reports']}–{high_default['reports']}", str(actual['reports'])),
    ('Chiamate', f"{low_default['llm_calls']}–{high_default['llm_calls']}", f"{actual['chat_calls']} (+{actual['embed_calls']} embedding)"),
    ('Token in', f"{low_default['prompt_tokens']:,}–{high_default['prompt_tokens']:,}".replace(',', '.'),
     f"{actual['prompt_tokens']:,}".replace(',', '.')),
    ('Token out', f"{low_default['completion_tokens']:,}–{high_default['completion_tokens']:,}".replace(',', '.'),
     f"{actual['completion_tokens']:,}".replace(',', '.')),
    ('Token embedding', f"{estimate['embedding_tokens']:,}".replace(',', '.'),
     f"{actual['embedding_tokens']:,}".replace(',', '.')),
    ('Costo USD (prezzi 0,02/0,10/0,01)', f"{low_default['cost_usd']:.4f}–{high_default['cost_usd']:.4f}",
     f"{actual_default:.4f}"),
    ('Costo USD (listino 1/1: 0,03/0,12/0,01)', f"{low_today['cost_usd']:.4f}–{high_today['cost_usd']:.4f}",
     f"{actual_today:.4f}"),
    ('Minuti', 'non più stimati in 0.2.0 (la v0.1.0 diceva 5,1–7,9)', f"{actual['wall_minutes']} (1060,5 s)"),
]
lines = ['| Voce | Stima pre-indice | Consuntivo indice |', '| --- | ---: | ---: |']
lines += [f'| {a} | {b} | {c} |' for a, b, c in rows]
(SECOND / 'confronto-secondo-corpus.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(lines))
print(json.dumps(confronto['comparison'], indent=1))
