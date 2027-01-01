"""Build the second corpus (100 job ads) for the graphrag-cost out-of-sample check.

Source: Hugging Face `scholarweave/Jobs-Dataset-v2` (OpenJobData), Apache-2.0,
config `minimal-active-current`, split `active`, datasets-server rows API. The first
372 ads (snapshot of 22/12/2026, offsets 0..900) are excluded by posting_id and by
normalised text; this snapshot starts at offset 900 and is frozen today.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIRST_SNAPSHOT = Path('/workspace/team/blog/drafts/prompt-injection-agenti-llm/annunci-filtro-snapshot.json')
API = 'https://datasets-server.huggingface.co/rows'
DATASET = 'scholarweave/Jobs-Dataset-v2'
CONFIG = 'minimal-active-current'
SPLIT = 'active'
START_OFFSET = 900
PAGE = 100
TARGET_DOCS = 100

EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')
OBF_EMAIL = re.compile(r'[\w.-]+\s?\[at\]\s?[\w.-]+', re.I)
PHONE = re.compile(r'(?<!\d)\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)')


def normalize_text(text: str) -> str:
    return ' '.join(text.split()).lower()


def placeholder(base: str, length: int) -> str:
    return (base * (length // len(base) + 2))[:length]


def mask_contacts(text: str) -> tuple[str, dict]:
    stats = {'emails': 0, 'obfuscated_emails': 0, 'phones': 0}

    def replace_email(match: re.Match, key: str) -> str:
        stats[key] += 1
        return placeholder('email rimossa ', len(match.group(0)))

    def replace_phone(match: re.Match) -> str:
        stats['phones'] += 1
        return placeholder('telefono rimosso ', len(match.group(0)))

    new = EMAIL.sub(lambda m: replace_email(m, 'emails'), text)
    new = OBF_EMAIL.sub(lambda m: replace_email(m, 'obfuscated_emails'), new)
    new = PHONE.sub(replace_phone, new)
    assert len(new) == len(text)
    return new, stats


def fetch_rows(offset: int, length: int) -> list[dict]:
    query = urllib.parse.urlencode({'dataset': DATASET, 'config': CONFIG, 'split': SPLIT,
                                    'offset': offset, 'length': length})
    url = f'{API}?{query}'
    with urllib.request.urlopen(url, timeout=120) as resp:
        data = json.loads(resp.read())
    return [r['row'] for r in data['rows']]


def main() -> None:
    first = json.loads(FIRST_SNAPSHOT.read_text())
    seen_ids = {r['posting_id'] for r in first['rows']}
    seen_texts = {normalize_text(r.get('description_plain') or '') for r in first['rows']}

    rows: list[dict] = []
    fetch_log = []
    offset = START_OFFSET
    while len(rows) < TARGET_DOCS and offset < START_OFFSET + 3000:
        batch = fetch_rows(offset, PAGE)
        fetch_log.append({'offset': offset, 'rows': len(batch)})
        for row in batch:
            desc = (row.get('description_plain') or '').strip()
            if not desc:
                continue
            key = normalize_text(desc)
            if key in seen_texts or row.get('posting_id') in seen_ids:
                continue
            if len(rows) >= TARGET_DOCS:
                break
            seen_texts.add(key)
            seen_ids.add(row['posting_id'])
            rows.append({
                'posting_id': row['posting_id'],
                'title': (row.get('title') or '').strip(),
                'employment_type': row.get('employment_type'),
                'country': row.get('country'),
                'description_plain': desc,
            })
        offset += PAGE
    print('fetched pages', len(fetch_log), 'kept', len(rows), 'last offset', offset)

    mask_stats = {'emails': 0, 'obfuscated_emails': 0, 'phones': 0, 'rows_touched': 0}
    for row in rows:
        masked, stats = mask_contacts(row['description_plain'])
        if masked != row['description_plain']:
            mask_stats['rows_touched'] += 1
        for k in ('emails', 'obfuscated_emails', 'phones'):
            mask_stats[k] += stats[k]
        row['description_plain'] = masked
    print('masking', mask_stats)

    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = {
        'dataset': DATASET,
        'source': f'https://huggingface.co/datasets/{DATASET} (OpenJobData)',
        'licence': 'Apache-2.0',
        'config': CONFIG,
        'split': SPLIT,
        'fetch': f'datasets-server rows API, offset {START_OFFSET}..{offset}, length {PAGE}, {len(fetch_log)} pages',
        'frozen_at': now,
        'n_rows': len(rows),
        'excluded_first_snapshot': str(FIRST_SNAPSHOT),
        'dedupe': 'excluded posting_id and normalised text present in the 372-ad first snapshot; duplicates within this fetch dropped',
        'masking': mask_stats,
        'note': 'Contacts masked: emails, [at] emails and phones replaced by same-length placeholders; public listing data, no CV or credentials',
        'fields': ['posting_id', 'title', 'employment_type', 'country', 'description_plain'],
        'rows': rows,
    }
    (ROOT / 'snapshot.json').write_text(json.dumps(snapshot, indent=1, ensure_ascii=False))
    (ROOT / 'fetch-log.json').write_text(json.dumps(fetch_log, indent=1))

    inp = ROOT / 'input'
    inp.mkdir(exist_ok=True)
    for old in inp.glob('*.txt'):
        old.unlink()
    manifest = []
    for n, row in enumerate(rows, start=1):
        text = row['title'] + '\n\n' + row['description_plain'] + '\n'
        name = f'ad{n:03d}.txt'
        (inp / name).write_text(text, encoding='utf-8')
        manifest.append({'file': name, 'posting_id': row['posting_id'], 'title': row['title'],
                         'country': row['country'], 'employment_type': row['employment_type'],
                         'chars': len(text)})
    (ROOT / 'manifest.json').write_text(json.dumps(
        {'n': len(manifest), 'total_chars': sum(m['chars'] for m in manifest), 'rows': manifest},
        indent=1, ensure_ascii=False))
    print('wrote', len(manifest), 'input files, chars', sum(m['chars'] for m in manifest))


if __name__ == '__main__':
    main()
