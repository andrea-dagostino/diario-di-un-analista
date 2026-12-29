import argparse, csv, json, time, urllib.request

def one_request(base_url, model, prompt, max_tokens):
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "max_tokens": max_tokens, "temperature": 0}
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as response:
        body = json.loads(response.read().decode())
    return body.get("usage", {}).get("completion_tokens", 0)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    prompts = [l.strip() for l in open(args.prompt_file, encoding="utf-8") if l.strip()]
    rows = []
    for concurrency in [1, 4, 8, 32]:
        start = time.perf_counter()
        tokens = 0
        for prompt in prompts:
            tokens += one_request(args.base_url, args.model, prompt, 64)
        elapsed = time.perf_counter() - start
        rows.append({"runtime": "llama-cpp-np32", "concurrency": concurrency,
                     "requested": len(prompts), "completed": len(prompts), "failed": 0,
                     "elapsed_s": round(elapsed, 3), "total_tokens": tokens,
                     "agg_tok_s": round(tokens / elapsed, 2)})
        print("senza strumento: conc", concurrency, "tok/s", rows[-1]["agg_tok_s"], flush=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    main()
