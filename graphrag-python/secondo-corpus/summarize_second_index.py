"""Summarize the second-corpus GraphRAG index metrics and compare with the estimate."""

import json
from pathlib import Path

import pandas as pd

SECOND = Path(__file__).resolve().parent
PROJ = SECOND / 'proj'

MODEL = 'deepseek/deepseek-v4.1-flash-1214'
PRICES_DEFAULT = {'prompt': 0.02, 'completion': 0.10, 'embedding': 0.01}
PRICES_TODAY = {'prompt': 0.03, 'completion': 0.12, 'embedding': 0.01}

metrics = PROJ / 'metrics'
totals = {}
for mf in sorted(metrics.glob('*.jsonl')):
    for line in mf.read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        d = totals.setdefault(rec['id'], {'requests': 0, 'prompt_tokens': 0, 'completion_tokens': 0})
        m = rec['metrics']
        d['requests'] += m.get('attempted_request_count', 0)
        d['prompt_tokens'] += m.get('prompt_tokens', 0)
        d['completion_tokens'] += m.get('completion_tokens', 0)

chat_id = next(k for k in totals if MODEL in k)
embed_id = next(k for k in totals if MODEL not in k)
chat, embed = totals[chat_id], totals[embed_id]


def cost(tokens_in, tokens_out, tokens_emb, prices):
    return (tokens_in * prices['prompt'] / 1e6 + tokens_out * prices['completion'] / 1e6
            + tokens_emb * prices['embedding'] / 1e6)


wall = float((PROJ / 'output' / 'index-wall.txt').read_text().split()[0])
comms = pd.read_parquet(PROJ / 'output' / 'communities.parquet')
reports = pd.read_parquet(PROJ / 'output' / 'community_reports.parquet')
entities = pd.read_parquet(PROJ / 'output' / 'entities.parquet')
rels = pd.read_parquet(PROJ / 'output' / 'relationships.parquet')
units = pd.read_parquet(PROJ / 'output' / 'text_units.parquet')

actual = {
    'wall_seconds': wall,
    'wall_minutes': round(wall / 60, 1),
    'chat_calls': chat['requests'],
    'embed_calls': embed['requests'],
    'prompt_tokens': chat['prompt_tokens'],
    'completion_tokens': chat['completion_tokens'],
    'embedding_tokens': embed['prompt_tokens'],
    'cost_default_prices_usd': round(cost(chat['prompt_tokens'], chat['completion_tokens'],
                                          embed['prompt_tokens'], PRICES_DEFAULT), 4),
    'cost_today_list_prices_usd': round(cost(chat['prompt_tokens'], chat['completion_tokens'],
                                             embed['prompt_tokens'], PRICES_TODAY), 4),
    'documents': int(len(pd.read_parquet(PROJ / 'output' / 'documents.parquet'))),
    'text_units': int(len(units)),
    'entities': int(len(entities)),
    'relationships': int(len(rels)),
    'communities': int(len(comms)),
    'reports': int(len(reports)),
    'communities_per_level': {str(k): int(v) for k, v in comms['level'].value_counts().sort_index().items()},
    'reports_per_level': {str(k): int(v) for k, v in reports['level'].value_counts().sort_index().items()},
}

estimate = json.loads((SECOND / 'confronto-stime.json').read_text()) if (SECOND / 'confronto-stime.json').exists() else {}
print(json.dumps(actual, indent=1))
(SECOND / 'consuntivo-indice.json').write_text(json.dumps(actual, indent=1))
