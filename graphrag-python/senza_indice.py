"""Esperimento «senza indice» per il pezzo graphrag-python.

Due varianti sulle stesse 7 domande e 44 fatti attesi delle query ufficiali:

- V1 «tutto in una volta»: una chiamata per domanda con l'intero corpus (372 annunci).
- V2 «a gruppi, senza indice»: i 417 TextUnit grezzi raggruppati in gruppi di contesto
  da al massimo 8.000 token (`max_data_tokens` di global); una chiamata di mappa per
  gruppo con il prompt di mappa di global, poi la riduzione con il prompt di riduzione.

Modello, reasoning spento, response_type e verifica dei fatti sono quelli della run
ufficiale. 3 ripetizioni per variante. I token fatturati vengono dalla risposta
OpenRouter (`usage`), il costo sia a prezzi di listino del giorno sia fatturato.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
import tiktoken

HERE = Path(__file__).resolve().parent
PROJ = HERE / "proj"
LOGS = HERE / "logs"

MODEL = "deepseek/deepseek-v4.1-flash-1214"
RESPONSE_TYPE = "Multiple Paragraphs"
MAP_MAX_LENGTH = 1000          # map_max_length di GlobalSearch in graphrag 3.3.0
REDUCE_MAX_LENGTH = 2000       # reduce_max_length di GlobalSearch
MAX_DATA_TOKENS = 8000         # max_data_tokens di GlobalSearch
MAP_MAX_TOKENS = 2500
ANSWER_MAX_TOKENS = 4096
PROVIDER = {"only": ["ModelRun"]}   # stesso modello; provider pinnato (più economico stabile)
MAX_PROMPT_RATE = 0.08 / 1e6   # USD per token in ingresso: sopra, la run si ferma
PREVIOUS_PRICES = {"prompt": 0.02 / 1e6, "completion": 0.10 / 1e6}  # listino 26/12/2026


def read_api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key
    for line in open("/workspace/hermes/.env"):
        if line.startswith("OPENROUTER_API_KEY="):
            return line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENROUTER_API_KEY non trovata")


def fetch_today_prices(key: str) -> dict:
    resp = requests.get("https://openrouter.ai/api/v1/models",
                        headers={"Authorization": f"Bearer {key}"}, timeout=60)
    resp.raise_for_status()
    for model in resp.json()["data"]:
        if model["id"] == MODEL:
            pricing = model["pricing"]
            return {"prompt": float(pricing["prompt"]), "completion": float(pricing["completion"]),
                    "raw": pricing, "context_length": model.get("context_length")}
    raise SystemExit(f"modello {MODEL} non trovato in /api/v1/models")


def cost(tokens_in: int, tokens_out: int, prices: dict) -> float:
    return tokens_in * prices["prompt"] + tokens_out * prices["completion"]


def load_questions() -> list[dict]:
    with open(HERE / "domande-valutazione.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_facts() -> list[dict]:
    with open(HERE / "fatti-attesi.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def score_answer(answer: str, facts: list[dict]) -> tuple[int, str]:
    text = answer.lower()
    covered = [bool(re.search(row["match_regex"], text)) for row in facts]
    missing = "; ".join(row["fact"] for row, ok in zip(facts, covered) if not ok)
    return sum(covered), missing


def load_text_units() -> list[dict]:
    units = pd.read_parquet(PROJ / "output" / "text_units.parquet")
    return [{"unit_id": int(row.human_readable_id), "doc_id": str(row.document_id), "text": str(row.text)}
            for row in units.itertuples()]


def build_groups(units: list[dict], enc, max_tokens: int = MAX_DATA_TOKENS) -> list[dict]:
    groups: list[dict] = []
    current: list[dict] = []
    tokens = 0
    for unit in units:
        size = len(enc.encode(unit["text"]))
        if current and tokens + size > max_tokens:
            groups.append({"units": current, "tokens": tokens})
            current, tokens = [], 0
        current.append(unit)
        tokens += size
    if current:
        groups.append({"units": current, "tokens": tokens})
    return [{"group_id": n,
             "unit_ids": [u["unit_id"] for u in g["units"]],
             "doc_ids": sorted({u["doc_id"] for u in g["units"]}),
             "tokens_o200k": g["tokens"],
             "context_data": "\n\n".join(f"----TextUnit {u['unit_id']}----\n{u['text']}" for u in g["units"])}
            for n, g in enumerate(groups, start=1)]


def load_prompt(name: str) -> str:
    return (PROJ / "prompts" / name).read_text(encoding="utf-8")


def call_chat(key: str, system: str, user: str, max_tokens: int,
              json_mode: bool = False, retries: int = 5) -> dict:
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "reasoning": {"enabled": False},
        "max_tokens": max_tokens,
        "provider": PROVIDER,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    started = time.perf_counter()
    last_error = None
    for attempt in range(retries):
        try:
            resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                                 headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json"},
                                 json=payload, timeout=600)
            if resp.status_code == 200:
                data = resp.json()
                usage = data.get("usage") or {}
                prompt_tokens = int(usage.get("prompt_tokens", 0))
                completion_tokens = int(usage.get("completion_tokens", 0))
                cost_actual = float(usage.get("cost", 0.0))
                prompt_cost = float((usage.get("cost_details") or {}).get(
                    "upstream_inference_prompt_cost", 0.0))
                if prompt_tokens and prompt_cost and prompt_cost / prompt_tokens > MAX_PROMPT_RATE:
                    raise SystemExit(
                        f"provider troppo caro: {prompt_cost / prompt_tokens * 1e6:.4f} USD/M "
                        f"in ingresso (provider {data.get('provider')})")
                return {
                    "content": data["choices"][0]["message"]["content"] or "",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_actual": cost_actual,
                    "provider": data.get("provider"),
                    "seconds": round(time.perf_counter() - started, 2),
                }
            last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
        except Exception as exc:  # rete o timeout: si riprova
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(min(2 ** attempt * 3, 30))
    raise RuntimeError(f"chiamata fallita dopo {retries} tentativi: {last_error}")


def parse_points(content: str) -> tuple[list[dict], bool]:
    """Legge i punti JSON del prompt di mappa (stesso formato di GlobalSearch)."""
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            return [], False
        try:
            parsed = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return [], False
    points = []
    for element in parsed.get("points") or []:
        if not isinstance(element, dict):
            continue
        description = element.get("description")
        if description is None:
            continue
        try:
            score = int(element.get("score", 0))
        except (TypeError, ValueError):
            score = 0
        points.append({"answer": str(description), "score": score})
    return points, True


def format_reduce_data(points: list[dict], enc, max_tokens: int = MAX_DATA_TOKENS) -> str:
    """Come la riduzione di global: punti per punteggio decrescente, tetto di token."""
    ranked = sorted((p for p in points if p["score"] > 0), key=lambda p: p["score"], reverse=True)
    blocks, total = [], 0
    for index, point in enumerate(ranked):
        block = f"----Analyst {index + 1}----\nImportance Score: {point['score']}\n{point['answer']}"
        size = len(enc.encode(block))
        if total + size > max_tokens:
            break
        blocks.append(block)
        total += size
    return "\n\n".join(blocks)


def run_v1(key: str, question: str, corpus_blocks: str, reduce_prompt: str, facts: list[dict],
           prices: dict) -> dict:
    system = reduce_prompt.format(report_data=corpus_blocks, response_type=RESPONSE_TYPE,
                                  max_length=REDUCE_MAX_LENGTH)
    started = time.perf_counter()
    reply = call_chat(key, system, question, ANSWER_MAX_TOKENS)
    covered, missing = score_answer(reply["content"], facts)
    return {
        "answer": reply["content"],
        "facts_total": len(facts), "facts_covered": covered, "facts_missing": missing,
        "prompt_tokens": reply["prompt_tokens"], "completion_tokens": reply["completion_tokens"],
        "llm_calls": 1, "map_calls": 0, "failed_maps": 0,
        "cost_actual_usd": reply["cost_actual"],
        "cost_usd": cost(reply["prompt_tokens"], reply["completion_tokens"], prices),
        "cost_previous_usd": cost(reply["prompt_tokens"], reply["completion_tokens"], PREVIOUS_PRICES),
        "seconds": round(time.perf_counter() - started, 2),
        "answer_chars": len(reply["content"]),
    }


def run_v2(key: str, question: str, groups: list[dict], enc, map_prompt: str,
           reduce_prompt: str, facts: list[dict], prices: dict, map_workers: int) -> dict:
    started = time.perf_counter()

    def one_map(group: dict) -> dict:
        system = map_prompt.format(context_data=group["context_data"], max_length=MAP_MAX_LENGTH)
        reply = call_chat(key, system, question, MAP_MAX_TOKENS, json_mode=True)
        points, ok = parse_points(reply["content"])
        reply["points"] = points
        reply["parsed"] = ok
        return reply

    map_replies = []
    with ThreadPoolExecutor(max_workers=map_workers) as pool:
        futures = [pool.submit(one_map, group) for group in groups]
        for future in as_completed(futures):
            map_replies.append(future.result())

    all_points: list[dict] = []
    failed = 0
    map_prompt_tokens = map_completion_tokens = 0
    map_cost_actual = 0.0
    for reply in map_replies:
        if not reply["parsed"] or not reply["points"]:
            failed += 1
        all_points.extend(reply["points"])
        map_prompt_tokens += reply["prompt_tokens"]
        map_completion_tokens += reply["completion_tokens"]
        map_cost_actual += reply["cost_actual"]

    report_data = format_reduce_data(all_points, enc)
    system = reduce_prompt.format(report_data=report_data, response_type=RESPONSE_TYPE,
                                  max_length=REDUCE_MAX_LENGTH)
    reduce_reply = call_chat(key, system, question, ANSWER_MAX_TOKENS)
    covered, missing = score_answer(reduce_reply["content"], facts)

    prompt_tokens = map_prompt_tokens + reduce_reply["prompt_tokens"]
    completion_tokens = map_completion_tokens + reduce_reply["completion_tokens"]
    return {
        "answer": reduce_reply["content"],
        "facts_total": len(facts), "facts_covered": covered, "facts_missing": missing,
        "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
        "llm_calls": len(groups) + 1, "map_calls": len(groups), "failed_maps": failed,
        "cost_actual_usd": map_cost_actual + reduce_reply["cost_actual"],
        "cost_usd": cost(prompt_tokens, completion_tokens, prices),
        "cost_previous_usd": cost(prompt_tokens, completion_tokens, PREVIOUS_PRICES),
        "seconds": round(time.perf_counter() - started, 2),
        "answer_chars": len(reduce_reply["content"]),
        "reduce_prompt_tokens": reduce_reply["prompt_tokens"],
        "map_prompt_tokens": map_prompt_tokens,
        "map_completion_tokens": map_completion_tokens,
    }


def pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mean_x) ** 2 for x in xs) * sum((y - mean_y) ** 2 for y in ys))
    return round(num / den, 3) if den else None


def summarize(rows: list[dict], corpus_tokens: int, prices: dict, groups_count: int) -> dict:
    summary = {"prices_usd_per_token_today": prices, "corpus_tokens_o200k": corpus_tokens,
               "variants": {}}
    for variant in ("V1", "V2"):
        vrows = [r for r in rows if r["variant"] == variant]
        by_rep = {}
        for row in vrows:
            by_rep.setdefault(row["rep"], []).append(row)
        rep_totals = {str(rep): sum(r["facts_covered"] for r in rr) for rep, rr in sorted(by_rep.items())}
        totals = sorted(rep_totals.values())
        per_question = {}
        for qid in sorted({r["question_id"] for r in vrows}):
            qrows = [r for r in vrows if r["question_id"] == qid]
            per_question[qid] = {"min": min(r["facts_covered"] for r in qrows),
                                 "max": max(r["facts_covered"] for r in qrows),
                                 "facts_total": qrows[0]["facts_total"]}
        question_means = [statistics.fmean([r["facts_covered"] for r in vrows if r["question_id"] == qid])
                          for qid in sorted({r["question_id"] for r in vrows})]
        chars_per_question = [statistics.fmean([r["answer_chars"] for r in vrows if r["question_id"] == qid])
                              for qid in sorted({r["question_id"] for r in vrows})]
        runs = len(vrows)
        summary["variants"][variant] = {
            "runs": runs,
            "questions": len(per_question),
            "map_groups": groups_count if variant == "V2" else None,
            "facts_total_per_rep": rep_totals,
            "facts_total_min": totals[0] if totals else None,
            "facts_total_median": statistics.median(totals) if totals else None,
            "facts_total_max": totals[-1] if totals else None,
            "facts_per_question_min_max": per_question,
            "mean_prompt_tokens_per_question": round(statistics.fmean(r["prompt_tokens"] for r in vrows), 1),
            "total_prompt_tokens_7_questions_mean": round(statistics.fmean(
                sum(r["prompt_tokens"] for r in vrows if r["rep"] == rep) for rep in by_rep), 1),
            "total_prompt_tokens_all_runs": sum(r["prompt_tokens"] for r in vrows),
            "ratio_prompt_to_corpus_per_question": round(
                statistics.fmean(r["prompt_tokens"] for r in vrows) / corpus_tokens, 3),
            "ratio_prompt_to_corpus_all_runs": round(
                sum(r["prompt_tokens"] for r in vrows) / corpus_tokens, 3),
            "mean_completion_tokens_per_question": round(statistics.fmean(r["completion_tokens"] for r in vrows), 1),
            "mean_calls_per_question": round(statistics.fmean(r["llm_calls"] for r in vrows), 1),
            "mean_cost_usd_per_question": round(statistics.fmean(r["cost_usd"] for r in vrows), 6),
            "total_cost_usd_7_questions_mean": round(statistics.fmean(
                sum(r["cost_usd"] for r in vrows if r["rep"] == rep) for rep in by_rep), 6),
            "total_cost_usd_all_runs": round(sum(r["cost_usd"] for r in vrows), 6),
            "total_cost_actual_usd_all_runs": round(sum(r["cost_actual_usd"] for r in vrows), 6),
            "mean_cost_actual_usd_per_question": round(statistics.fmean(r["cost_actual_usd"] for r in vrows), 6),
            "total_cost_previous_prices_usd_all_runs": round(sum(r["cost_previous_usd"] for r in vrows), 6),
            "mean_answer_chars": round(statistics.fmean(r["answer_chars"] for r in vrows), 1),
            "mean_seconds_per_question": round(statistics.fmean(r["seconds"] for r in vrows), 1),
            "total_seconds_all_runs": round(sum(r["seconds"] for r in vrows), 1),
            "failed_maps_total": sum(r["failed_maps"] for r in vrows),
            "correlation_chars_coverage_21_rows": pearson(
                [r["answer_chars"] for r in vrows], [r["facts_covered"] for r in vrows]),
            "correlation_chars_coverage_7_means": pearson(chars_per_question, question_means),
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=3)
    parser.add_argument("--map-workers", type=int, default=8)
    parser.add_argument("--max-spend", type=float, default=0.60,
                        help="tetto di sicurezza sul costo fatturato dell'esperimento")
    args = parser.parse_args()

    LOGS.mkdir(exist_ok=True)
    key = read_api_key()
    prices = fetch_today_prices(key)
    enc = tiktoken.get_encoding("o200k_base")

    questions = load_questions()
    facts = load_facts()
    facts_by_question = {q["question_id"]: [f for f in facts if f["question_id"] == q["question_id"]]
                         for q in questions}

    documents = sorted((PROJ / "input").glob("*.txt"))
    document_texts = [p.read_text(encoding="utf-8") for p in documents]
    corpus_tokens = sum(len(enc.encode(t)) for t in document_texts)
    corpus_blocks = "\n\n".join(f"----Document {n}----\n{t}"
                                for n, t in enumerate(document_texts, start=1))
    units = load_text_units()
    groups = build_groups(units, enc)
    map_prompt = load_prompt("global_search_map_system_prompt.txt")
    reduce_prompt = load_prompt("global_search_reduce_system_prompt.txt")

    inventory = {"max_data_tokens": MAX_DATA_TOKENS, "groups": len(groups),
                 "units": len(units), "units_tokens_o200k": sum(u["tokens_o200k"] for u in groups),
                 "group_tokens_min": min(g["tokens_o200k"] for g in groups),
                 "group_tokens_max": max(g["tokens_o200k"] for g in groups),
                 "inventory": [{"group_id": g["group_id"], "units": len(g["unit_ids"]),
                                "unit_ids": g["unit_ids"], "doc_ids": g["doc_ids"],
                                "tokens_o200k": g["tokens_o200k"]} for g in groups]}
    (HERE / "senza-indice-gruppi.json").write_text(json.dumps(inventory, indent=1, ensure_ascii=False))

    csv_path = HERE / "results-senza-indice.csv"
    answers_path = HERE / "senza-indice-risposte.json"
    log_path = LOGS / "senza-indice-run.log"
    fields = ["question_id", "topic", "variant", "rep", "facts_total", "facts_covered", "facts_missing",
              "prompt_tokens", "completion_tokens", "llm_calls", "map_calls", "failed_maps",
              "cost_usd", "cost_actual_usd", "cost_previous_usd", "seconds", "answer_chars"]
    lock = threading.Lock()
    spent = {"actual": 0.0}
    rows: list[dict] = []
    answers: list[dict] = []
    started = time.perf_counter()

    def log(message: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {message}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    log(f"start: {len(questions)} domande, {len(facts)} fatti, {len(documents)} documenti "
        f"({corpus_tokens} token), {len(groups)} gruppi V2, prezzi {prices['prompt']:.6f}/"
        f"{prices['completion']:.6f}")

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()

    def record(variant: str, question: dict, rep: int, result: dict) -> None:
        with lock:
            row = {"question_id": question["question_id"], "topic": question["topic"],
                   "variant": variant, "rep": rep, **result}
            row.pop("answer", None)
            rows.append(row)
            answers.append({"question_id": question["question_id"], "variant": variant,
                            "rep": rep, "answer": result["answer"]})
            spent["actual"] += result["cost_actual_usd"]
            with csv_path.open("a", newline="", encoding="utf-8") as fh:
                csv.DictWriter(fh, fieldnames=fields).writerow(
                    {k: row[k] for k in fields})
            answers_path.write_text(json.dumps(answers, indent=1, ensure_ascii=False))
            log(f"{variant} rep {rep} {question['question_id']} fatti {row['facts_covered']}/"
                f"{row['facts_total']} | token {row['prompt_tokens']}+{row['completion_tokens']} | "
                f"{row['seconds']} s | {row['cost_usd']:.4f} USD | speso {spent['actual']:.4f}")

    # V1: una chiamata per domanda, 21 chiamate in tutto, pool da 4
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {}
        for rep in range(1, args.reps + 1):
            for question in questions:
                futures[pool.submit(run_v1, key, question["question"], corpus_blocks,
                                    reduce_prompt, facts_by_question[question["question_id"]],
                                    prices)] = (question, rep)
        for future in as_completed(futures):
            question, rep = futures[future]
            record("V1", question, rep, future.result())
            if spent["actual"] > args.max_spend:
                raise SystemExit(f"tetto di spesa raggiunto: {spent['actual']:.4f} USD")

    # V2: per ogni domanda e ripetizione, mappa su 38 gruppi poi riduzione
    def run_one_v2(question: dict, rep: int) -> None:
        result = run_v2(key, question["question"], groups, enc, map_prompt, reduce_prompt,
                        facts_by_question[question["question_id"]], prices, args.map_workers)
        record("V2", question, rep, result)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = []
        for rep in range(1, args.reps + 1):
            for question in questions:
                futures.append(pool.submit(run_one_v2, question, rep))
        for future in as_completed(futures):
            future.result()
            if spent["actual"] > args.max_spend:
                raise SystemExit(f"tetto di spesa raggiunto: {spent['actual']:.4f} USD")

    summary = summarize(rows, corpus_tokens, prices, len(groups))
    summary["run_seconds"] = round(time.perf_counter() - started, 1)
    summary["total_actual_cost_usd"] = round(spent["actual"], 4)
    summary["model"] = MODEL
    summary["provider_preference"] = PROVIDER
    summary["response_type"] = RESPONSE_TYPE
    summary["reps"] = args.reps
    (HERE / "results-senza-indice-riepilogo.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    log(f"done: speso fatturato {spent['actual']:.4f} USD in {summary['run_seconds']} s")
    print(json.dumps(summary["variants"], indent=1, ensure_ascii=False)[:4000])


if __name__ == "__main__":
    main()
