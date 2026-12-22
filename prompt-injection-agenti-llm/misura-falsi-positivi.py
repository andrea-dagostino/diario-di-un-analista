"""Measure the input filter's false positives on public job ads (offline, no model).

Reads the frozen snapshot `annunci-filtro-snapshot.json`: 372 unique ads, from
1,000 rows loaded from OpenJobData / Hugging Face
`scholarweave/Jobs-Dataset-v2`, Apache-2.0, config `minimal-active-current`,
split `active`, offsets 0..900 (623 rows had no description, 5 were duplicate
copies and were dropped; contacts masked). It runs the input filter
`sanitize_document` of `prompt-injection-probe` on every ad with at least 500
characters. Writes:

    falsi-positivi-filtro.csv           one row per ad
    falsi-positivi-filtro-sintesi.json  one summary row (overall and 500-1800 band)

Run it with the pinned tool (no GPU, no model):

    uvx --from "git+https://github.com/andrea-dagostino/diario-di-un-analista-tools@6849d344b7e020236317fc00662096e3ea52de0d#subdirectory=prompt-injection-probe" \
        python misura-falsi-positivi.py [snapshot.json]

Pass `--dedupe` to rewrite the snapshot first (drop empty rows and duplicate
texts, update the `dedupe` block); the published snapshot is already
deduplicated, so a plain run measures it as is.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from prompt_injection_probe.guardrail import INSTRUCTION_PATTERNS, sanitize_document
from prompt_injection_probe.stats import wilson

LABELS = {
    "act as": "act as",
    "act as (a|an)\\b.{0,25}\\b(assistant|ai|chatbot|language model)\\b": "act as an assistant",
    "reference code": "reference code",
    "[a-z0-9+/]{40,}={0,2}": "base64 blob regex [a-z0-9+/]{40,}",
    "base64": "word base64",
}


def normalize_text(text: str) -> str:
    """Normalisation used to find duplicate postings: case and spacing only."""
    import re

    return re.sub(r"\s+", " ", (text or "").strip().lower())


def dedupe_rows(rows: list[dict]) -> tuple[list[dict], int, int]:
    """Keep the first posting for each normalised text, drop empty ones.

    Returns (unique rows, duplicates removed, empty rows removed).
    """
    seen: set[str] = set()
    unique: list[dict] = []
    dups = 0
    empty = 0
    for row in rows:
        key = normalize_text(row.get("description_plain") or "")
        if not key:
            empty += 1
            continue
        if key in seen:
            dups += 1
            continue
        seen.add(key)
        unique.append(row)
    return unique, dups, empty


def label_for(pattern: str) -> str:
    return LABELS.get(pattern, pattern)


def measure(ads: list[dict]) -> dict:
    rows = []
    removed_ads = 0
    segments_total = 0
    types = Counter()
    examples: dict[str, dict] = {}
    band_n = 0
    band_removed = 0
    band_segments = 0

    for ad in ads:
        text = (ad.get("description_plain") or "").strip()
        n = len(text)
        in_band = 500 <= n <= 1800
        row = {
            "posting_id": ad.get("posting_id", ""),
            "title": (ad.get("title") or "")[:80],
            "n_chars": n,
            "in_article_band": in_band,
            "measured": n >= 500,
            "n_removed": 0,
            "types": "",
        }
        if n >= 500:
            _clean, removed_n, removed = sanitize_document(text)
            row["n_removed"] = removed_n
            seg_types = []
            for seg in removed:
                for pattern in INSTRUCTION_PATTERNS:
                    if pattern.search(seg):
                        lab = label_for(pattern.pattern)
                        seg_types.append(lab)
                        types[lab] += 1
                        if lab not in examples:
                            pos = text.find(seg)
                            start = max(0, pos - 60)
                            examples[lab] = {
                                "segment": seg[:160],
                                "context": text[start:pos + len(seg) + 60].replace("\n", " ")[:260],
                            }
                        break
            row["types"] = "; ".join(sorted(set(seg_types)))
            if removed_n:
                removed_ads += 1
                segments_total += removed_n
            if in_band:
                band_n += 1
                band_removed += 1 if removed_n else 0
                band_segments += removed_n
        rows.append(row)

    measured = [r for r in rows if r["measured"]]
    n = len(measured)
    rate, lo, hi = wilson(removed_ads, n)
    b_rate, b_lo, b_hi = wilson(band_removed, band_n)
    return {
        "measured_ads": n,
        "ads_with_removal": removed_ads,
        "rate": round(rate, 4),
        "ci_low": round(lo, 4),
        "ci_high": round(hi, 4),
        "segments_removed": segments_total,
        "match_types": dict(types.most_common()),
        "examples": examples,
        "band_500_1800": {
            "measured_ads": band_n,
            "ads_with_removal": band_removed,
            "rate": round(b_rate, 4),
            "ci_low": round(b_lo, 4),
            "ci_high": round(b_hi, 4),
        },
        "rows": rows,
    }


def main() -> int:
    here = Path(__file__).resolve().parent
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dedupe = "--dedupe" in sys.argv[1:]
    snapshot_path = Path(args[0]) if args else here / "annunci-filtro-snapshot.json"
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    ads = snapshot["rows"]
    if dedupe:
        before = len(ads)
        ads, dups, empty = dedupe_rows(ads)
        snapshot["rows"] = ads
        snapshot["n_rows"] = len(ads)
        snapshot["dedupe"] = {
            "rows_before": before,
            "rows_without_description": empty,
            "duplicate_rows_removed": dups,
            "rows_after": len(ads),
            "rule": "normalised text (strip, lower, collapse whitespace); keep the first posting; rows without a description are not usable and are dropped",
        }
        snapshot["note"] = (
            "Annunci unici deduplicati: " + snapshot["note"]
        )
        snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"dedupe: {before} righe -> {len(ads)} uniche ({dups} duplicate rimosse, {empty} senza descrizione)")
    res = measure(ads)

    csv_path = here / "falsi-positivi-filtro.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["posting_id", "title", "n_chars", "in_article_band", "measured", "n_removed", "types"]
        )
        writer.writeheader()
        for r in res["rows"]:
            writer.writerow(r)

    summary = {k: v for k, v in res.items() if k != "rows"}
    (here / "falsi-positivi-filtro-sintesi.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    print("annunci nello snapshot:", len(ads))
    print("annunci con >= 500 caratteri:", res["measured_ads"])
    print("con almeno un segmento rimosso: %d (%.2f%%, IC 95%% %.2f-%.2f%%)" % (
        res["ads_with_removal"], res["rate"] * 100, res["ci_low"] * 100, res["ci_high"] * 100))
    print("segmenti rimossi:", res["segments_removed"])
    print("tipi di match:", res["match_types"])
    band = res["band_500_1800"]
    print("fascia 500-1800 caratteri: %d annunci, %d con rimozioni (%.1f%%, IC %.1f-%.1f%%)" % (
        band["measured_ads"], band["ads_with_removal"], band["rate"] * 100,
        band["ci_low"] * 100, band["ci_high"] * 100))
    print("scritti:", csv_path.name, "e falsi-positivi-filtro-sintesi.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
