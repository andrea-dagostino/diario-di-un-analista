"""Measure the input filter's false positives on public job ads (offline, no model).

Reads the frozen snapshot `annunci-filtro-snapshot.json` (1,000 rows from
OpenJobData / Hugging Face `scholarweave/Jobs-Dataset-v2`, Apache-2.0, config
`minimal-active-current`, split `active`, offsets 0..900) and runs the input
filter `sanitize_document` of `prompt-injection-probe` on every ad with at
least 500 characters. Writes:

    falsi-positivi-filtro.csv           one row per ad
    falsi-positivi-filtro-sintesi.json  one summary row (overall and 500-1800 band)

Run it with the pinned tool (no GPU, no model):

    uvx --from "git+https://github.com/andrea-dagostino/diario-di-un-analista-tools@7b656a0a16b6eb1e137098b0b15e7115d480a54e#subdirectory=prompt-injection-probe" \
        python misura-falsi-positivi.py [snapshot.json]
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
    "reference code": "reference code",
    "[a-z0-9+/]{40,}={0,2}": "base64 blob regex [a-z0-9+/]{40,}",
    "base64": "word base64",
}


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
                                "segment": seg[:200],
                                "context": text[start:pos + len(seg) + 60].replace("\n", " ")[:320],
                                "posting_id": ad.get("posting_id", ""),
                                "title": (ad.get("title") or "")[:80],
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
        "snapshot_rows": len(ads),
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
            "segments_removed": band_segments,
        },
        "rows": rows,
    }


def main() -> int:
    here = Path(__file__).resolve().parent
    snapshot_path = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "annunci-filtro-snapshot.json"
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    ads = snapshot["rows"]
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
    summary["snapshot"] = {k: snapshot[k] for k in ("dataset", "licence", "config", "split", "fetch", "n_rows") if k in snapshot}
    (here / "falsi-positivi-filtro-sintesi.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    print("annunci nello snapshot:", res["snapshot_rows"])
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
