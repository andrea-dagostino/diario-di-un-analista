"""Build the v2 article notebook for ollama-vs-llama-cpp (single session, 4 arms)."""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "notebook.ipynb"
STAGING = Path("/workspace/hermes/cache/scratch/kernel-run-v2")

TOOL_SHA = "8c497c9cc550347885a447f2fc6dfeab0e025885"
QUESTIONS = [
    "Spiega in italiano, in poche frasi, perché il cielo è blu.",
    "Elenca tre vantaggi dell'inferenza locale di un modello linguistico.",
    "Che cos'è la quantizzazione di un modello linguistico? Rispondi in italiano.",
    "Spiega la differenza tra Ollama e llama.cpp in italiano.",
    "Descrivi in italiano che cosa fa un server di inferenza.",
    "Spiega in italiano a cosa serve il formato GGUF.",
    "Qual è la differenza tra GPU e CPU nell'esecuzione di un modello? Rispondi in italiano.",
    "Spiega in italiano che cos'è una richiesta HTTP in streaming.",
    "Elenca tre misure utili per valutare la velocità di un LLM locale.",
    "Spiega in italiano perché la memoria della GPU è un vincolo.",
    "Dai una definizione semplice di token in italiano.",
    "Spiega in italiano quando conviene usare vLLM invece di un server singolo.",
]

cells: list[dict] = []


def md(text: str) -> None:
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip().splitlines(keepends=True)})


def code(text: str) -> None:
    cells.append({
        "cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
        "source": text.strip("\n").splitlines(keepends=True),
    })


md("""
# Ollama vs llama.cpp vs vLLM — griglia v2 (una sessione, 4 bracci, T4)

Notebook del pezzo `ollama-vs-llama-cpp` (diariodiunanalista.it), serie **v2**: una sola
sessione Kaggle, quattro bracci (Ollama default, Ollama `NUM_PARALLEL=32`, llama.cpp
`-np 32`, vLLM AWQ), stessi pesi base Qwen2.5-7B-Instruct (GGUF Q4_K_M per Ollama e
llama.cpp, AWQ per vLLM), **stesso contesto per slot (2.048 token)** su Ollama e
llama.cpp; vLLM con KV fissata (`--kv-cache-memory-bytes`). Griglia 1/4/8/32 richieste
concorrenti, 3 ripetizioni, 12 domande italiane distinte (`--prompt-file`), `max_tokens=64`,
`temperature=0`; 10 richieste a c1, 12 a c4/c8, 32 a c32. Tutti i bracci su una sola GPU
(`CUDA_VISIBLE_DEVICES=0`). Configurazione congelata in `run-plan-v2.md`.
Griglia eseguita con `local-llm-bench` (commit pinnato). Risultati in `results/`.
""")

code(f'''
import csv, glob, json, os, re, shutil, signal, statistics, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path("/kaggle/working")
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)

TOOL_SHA = "{TOOL_SHA}"
TOOL_URL = f"git+https://github.com/andrea-dagostino/diario-di-un-analista-tools@{{TOOL_SHA}}#subdirectory=local-llm-bench"
GGUF_URL = "https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q4_K_M.gguf"
GGUF_PATH = MODELS / "Qwen2.5-7B-Instruct-Q4_K_M.gguf"
LLAMA_RELEASE = "b13793"
LLAMA_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{{LLAMA_RELEASE}}/llama-{{LLAMA_RELEASE}}-bin-ubuntu-cuda-12.8-x64.tar.gz"
CUDART_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{{LLAMA_RELEASE}}/cudart-llama-{{LLAMA_RELEASE}}-bin-ubuntu-cuda-12.8-x64.tar.gz"
QUESTIONS = {QUESTIONS!r}
LEVELS = [1, 4, 8, 32]
REQUESTS_PER_LEVEL = {{1: 10, 4: 12, 8: 12, 32: 32}}
REPEATS = 3
MAX_TOKENS = 64
VLLM_KV_BYTES = 4294967296  # 4 GiB
QUESTIONS_FILE = RESULTS / "questions_it.txt"
QUESTIONS_FILE.write_text("\\n".join(QUESTIONS) + "\\n", encoding="utf-8")
TIMINGS = {{}}
VERSIONS = {{}}

print(subprocess.run(["nvidia-smi", "--query-gpu=index,name,memory.total,driver_version", "--format=csv,noheader"],
                     capture_output=True, text=True).stdout.strip())
print("python:", sys.version.split()[0], "| cwd:", os.getcwd())
print("uv:", shutil.which("uv"), "| curl:", shutil.which("curl"))


def run(cmd, timeout=3600, env=None, check=True):
    cmd = [str(c) for c in cmd]
    print("$", " ".join(cmd), flush=True)
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    dt = time.perf_counter() - t0
    out = (proc.stdout or "")[-1500:] + (proc.stderr or "")[-800:]
    if out.strip():
        print(out, flush=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"command failed rc={{proc.returncode}}: {{cmd}}")
    return proc, dt


def gpu_memory():
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip()
    return [line.strip() for line in out.splitlines() if line.strip()]


def wait_http(url, timeout=600, interval=2.0):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                if response.status == 200:
                    return round(time.perf_counter() - t0, 1)
        except Exception:
            pass
        time.sleep(interval)
    raise TimeoutError(f"timeout waiting for {{url}}")


def start_server(cmd, log_path, env=None):
    log = open(log_path, "w", encoding="utf-8")
    print("start:", " ".join(str(c) for c in cmd), "->", Path(log_path).name, flush=True)
    return subprocess.Popen([str(c) for c in cmd], stdout=log, stderr=subprocess.STDOUT,
                            env=env, start_new_session=True)


def stop_server(proc, patterns=()):
    if proc is not None and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
    for pattern in patterns:
        subprocess.run(["pkill", "-f", pattern], capture_output=True)
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 45:
        used = gpu_memory()
        try:
            busy = max(float(u.split(",")[1].replace("MiB", "").strip()) for u in used)
        except Exception:
            busy = 0.0
        if busy < 1000:
            break
        time.sleep(2)
    return round(time.perf_counter() - t0, 1)


def run_grid(label, base_url, model, out_name):
    """Per-level tool calls (10/12/12/32 requests) merged into one CSV/JSON."""
    all_rows = []
    all_samples = {{}}
    meta = None
    wall = 0.0
    for level in LEVELS:
        requests = REQUESTS_PER_LEVEL[level]
        tmp_csv = RESULTS / f"_tmp_{{out_name}}_{{level}}.csv"
        tmp_json = RESULTS / f"_tmp_{{out_name}}_{{level}}.json"
        cmd = ["uvx", "--from", TOOL_URL, "local-llm-bench",
               "--base-url", base_url, "--model", model, "--label", label,
               "--concurrency", str(level), "--requests", str(requests), "--repeats", str(REPEATS),
               "--max-tokens", str(MAX_TOKENS), "--temperature", "0",
               "--prompt-file", str(QUESTIONS_FILE),
               "--out", str(tmp_csv), "--json-out", str(tmp_json)]
        if level == LEVELS[0]:
            cmd.append("--warmup")
        proc, dt = run(cmd, timeout=3600, check=False)
        wall += dt
        if tmp_csv.exists():
            with open(tmp_csv, newline="", encoding="utf-8") as handle:
                all_rows.extend(list(csv.DictReader(handle)))
            if tmp_json.exists():
                data = json.loads(tmp_json.read_text(encoding="utf-8"))
                meta = meta or data.get("meta")
                all_samples.update(data.get("samples", {{}}))
            tmp_csv.unlink()
            tmp_json.unlink()
        print(f"{{out_name}} c{{level}}: rc={{proc.returncode}} wall={{dt:.1f}} s", flush=True)
    all_rows.sort(key=lambda r: (int(r["repeat"]), int(r["concurrency"])))
    columns = ["runtime", "repeat", "concurrency", "requested", "completed", "failed",
               "elapsed_s", "total_tokens", "agg_tok_s", "per_req_tok_s_median",
               "ttft_median_s", "ttft_max_s", "vram_peak_gb", "error_sample"]
    with open(RESULTS / f"{{out_name}}.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in all_rows:
            writer.writerow({{key: row.get(key) for key in columns}})
    payload = {{"meta": meta, "rows": all_rows, "samples": all_samples}}
    (RESULTS / f"{{out_name}}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"{{out_name}}: righe={{len(all_rows)}}, fallite={{sum(int(r['failed']) for r in all_rows)}}, wall={{wall:.1f}} s")
    TIMINGS[f"grid_{{out_name}}_s"] = round(wall, 1)
    return all_rows


def extract_lines(log_path, pattern, out_name):
    log_path = Path(log_path)
    if not log_path.exists():
        return []
    keep = [line.rstrip() for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if re.search(pattern, line, re.I)]
    (RESULTS / out_name).write_text("\\n".join(keep) + "\\n", encoding="utf-8")
    return keep
''')

md("""
## Setup comune: GGUF e domande

Si scarica una volta il GGUF Q4_K_M (4,68 GB) e si scrive il file con le 12 domande
italiane distinte (`results/questions_it.txt`), usato da tutti i bracci via `--prompt-file`.
""")

code('''
t0 = time.perf_counter()
if not GGUF_PATH.exists() or GGUF_PATH.stat().st_size < 4_000_000_000:
    run(["curl", "-L", "--fail", "-o", GGUF_PATH, GGUF_URL], timeout=1800)
TIMINGS["download_gguf_s"] = round(time.perf_counter() - t0, 1)
print("gguf size GB:", round(GGUF_PATH.stat().st_size / 1e9, 2),
      "| download_s:", TIMINGS["download_gguf_s"])
print("domande:", len(QUESTIONS))
''')

md("""
## Braccio 1 e 2 — Ollama (0.40.26), default e `NUM_PARALLEL=32`

Stessa installazione (`OLLAMA_VERSION=0.40.26`), `ollama create` dal GGUF. Env comune:
`CUDA_VISIBLE_DEVICES=0`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_CONTEXT_LENGTH=2048`
(2.048 token per slot; con 32 slot = 65.536). Prima **default** (senza
`OLLAMA_NUM_PARALLEL`), poi **`OLLAMA_NUM_PARALLEL=32`**. In entrambi i casi griglia
1/4/8/32 × 3 ripetizioni con 10/12/12/32 richieste e 12 domande distinte.
""")

code('''
t0 = time.perf_counter()
if shutil.which("ollama") is None:
    run(["bash", "-c", "apt-get update -qq && apt-get install -y -qq zstd >/dev/null 2>&1"], check=False)
    run(["bash", "-c", "curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=0.40.26 sh"], timeout=900)
TIMINGS["ollama_install_s"] = round(time.perf_counter() - t0, 1)
ver = subprocess.run(["ollama", "--version"], capture_output=True, text=True)
version_text = (ver.stdout + ver.stderr).strip()
print("ollama:", version_text)
assert "0.40.26" in version_text, f"attesa Ollama 0.40.26, trovata: {version_text}"
VERSIONS["ollama"] = "0.40.26"
(ROOT / "Modelfile").write_text(f"FROM {GGUF_PATH}\\n", encoding="utf-8")
''')

code('''
OLLAMA_ENV = os.environ.copy()
OLLAMA_ENV.update({"CUDA_VISIBLE_DEVICES": "0", "OLLAMA_MAX_LOADED_MODELS": "1",
                   "OLLAMA_CONTEXT_LENGTH": "2048"})
OLLAMA_ENV.pop("OLLAMA_NUM_PARALLEL", None)
ollama_server = start_server(["ollama", "serve"], ROOT / "ollama-default.log", env=OLLAMA_ENV)
TIMINGS["ollama_serve_default_ready_s"] = wait_http("http://127.0.0.1:11434/api/tags", timeout=120)
listing = subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout
if "qwen25-7b-q4km" not in listing:
    _, create_s = run(["ollama", "create", "qwen25-7b-q4km", "-f", ROOT / "Modelfile"], timeout=900)
    TIMINGS["ollama_create_s"] = round(create_s, 1)
else:
    TIMINGS["ollama_create_s"] = 0.0
run_grid("ollama-default-np", "http://127.0.0.1:11434/v1", "qwen25-7b-q4km", "ollama-default-np")
TIMINGS["stop_ollama_default_s"] = stop_server(ollama_server, patterns=["ollama serve", "ollama runner"])
''')

code('''
OLLAMA_ENV["OLLAMA_NUM_PARALLEL"] = "32"
ollama_server = start_server(["ollama", "serve"], ROOT / "ollama-np32.log", env=OLLAMA_ENV)
TIMINGS["ollama_serve_np32_ready_s"] = wait_http("http://127.0.0.1:11434/api/tags", timeout=120)
run_grid("ollama-np32", "http://127.0.0.1:11434/v1", "qwen25-7b-q4km", "ollama-np32")
extract_lines(ROOT / "ollama-default.log", r"n_ctx|num_parallel|KV|model buffer|gpu_count|memory|binary", "ollama-default-config.txt")
extract_lines(ROOT / "ollama-np32.log", r"n_ctx|num_parallel|KV|model buffer|gpu_count|memory|binary", "ollama-np32-config.txt")
TIMINGS["stop_ollama_np32_s"] = stop_server(ollama_server, patterns=["ollama serve", "ollama runner"])
''')

md("""
## Braccio 3 — llama.cpp (b13793), `-c 65536 -np 32`

Prebuilt CUDA 12.8, `LD_LIBRARY_PATH` con tutte le cartelle `.so*` (inclusa `cudart`),
`CUDA_VISIBLE_DEVICES=0` con assert `CUDA0` presente e `CUDA1` assente. `-c 65536 -np 32`
dà **2.048 token per slot** (stesso contesto per slot di Ollama) con `n_slots = 32`.
""")

code('''
t0 = time.perf_counter()
llama_dir = ROOT / "llama.cpp"
if not (llama_dir.exists() and list(llama_dir.rglob("llama-server"))):
    llama_dir.mkdir(exist_ok=True)
    run(["curl", "-L", "--fail", "-o", ROOT / "llama.tar.gz", LLAMA_URL], timeout=900)
    run(["curl", "-L", "--fail", "-o", ROOT / "cudart.tar.gz", CUDART_URL], timeout=900)
    run(["tar", "-xzf", ROOT / "llama.tar.gz", "-C", llama_dir])
    run(["tar", "-xzf", ROOT / "cudart.tar.gz", "-C", llama_dir])
    (ROOT / "llama.tar.gz").unlink()
    (ROOT / "cudart.tar.gz").unlink()
TIMINGS["llama_download_extract_s"] = round(time.perf_counter() - t0, 1)
llama_bin = Path(sorted(llama_dir.rglob("llama-server"))[0])
print("llama-server:", llama_bin)
VERSIONS["llama_cpp"] = "b13793"

llama_env = os.environ.copy()
llama_env["CUDA_VISIBLE_DEVICES"] = "0"
lib_dirs = sorted({str(p.parent) for p in llama_dir.rglob("*.so*")})
llama_env["LD_LIBRARY_PATH"] = ":".join(
    [*lib_dirs, str(llama_bin.parent), llama_env.get("LD_LIBRARY_PATH", "")])
print("CUDA_VISIBLE_DEVICES =", llama_env["CUDA_VISIBLE_DEVICES"], "| lib dirs:", lib_dirs)
llama_server = start_server(
    [llama_bin, "-m", GGUF_PATH, "--alias", "qwen25-7b-q4km", "--host", "127.0.0.1",
     "--port", "8081", "-ngl", "99", "-c", "65536", "-np", "32", "--no-warmup", "--verbose"],
    ROOT / "llama-server.log", env=llama_env)
TIMINGS["llama_ready_s"] = wait_http("http://127.0.0.1:8081/health", timeout=300)
pre_log = (ROOT / "llama-server.log").read_text(encoding="utf-8", errors="replace")
assert "CUDA0" in pre_log, "llama.cpp non vede la GPU: " + pre_log[:1500]
assert "CUDA1" not in pre_log, "llama.cpp vede più di una GPU con CUDA_VISIBLE_DEVICES=0: " + pre_log[:1500]
cuda_devices = sorted(set(re.findall(r"using device (CUDA[0-9])", pre_log)))
print("CUDA devices seen by llama.cpp:", cuda_devices)
print([line for line in pre_log.splitlines() if "common_param:" in line and "CUDA0" in line][0])
print("gpu memory right after ready:", gpu_memory())
run_grid("llama-cpp-np32", "http://127.0.0.1:8081/v1", "qwen25-7b-q4km", "llama-cpp-np32")

log_text = (ROOT / "llama-server.log").read_text(encoding="utf-8", errors="replace")
keep = [line for line in log_text.splitlines()
        if re.search(r"load_tensors|offload|model buffer|buffer size|n_slots|n_ctx_slot|CUDA|VRAM|flash|attn|device|KV", line, re.I)]
(RESULTS / "llama-cpp-offload.txt").write_text("\\n".join(keep) + "\\n", encoding="utf-8")
print("\\n".join(keep[:25]))
TIMINGS["stop_llama_s"] = stop_server(llama_server, patterns=["llama-server"])
''')

md("""
## Braccio 4 — vLLM 0.36.0, AWQ, KV fissata a 4 GiB

`uv pip install --system vllm==0.36.0`. Flag: `--max-model-len 2048 --kv-cache-memory-bytes
4294967296 --enforce-eager` (niente `--gpu-memory-utilization 0.90`: la KV è fissata a 4 GiB,
~74.500 token, ≥ 32 richieste × 2.048). Nel log si verificano `Maximum concurrency`,
`num_gpu_blocks`, KV allocata e assenza di preemption.
""")

code('''
t0 = time.perf_counter()
run(["uv", "pip", "install", "--system", "vllm==0.36.0"], timeout=1800)
TIMINGS["vllm_install_s"] = round(time.perf_counter() - t0, 1)
proc, _ = run(["python3", "-c", "import vllm; print(vllm.__version__)"], timeout=120)
vllm_version = proc.stdout.strip().splitlines()[-1]
print("vllm version:", vllm_version)
VERSIONS["vllm"] = vllm_version
assert vllm_version == "0.36.0", f"attesa vLLM 0.36.0, trovata: {vllm_version}"

vllm_env = os.environ.copy()
vllm_env.update({"CUDA_VISIBLE_DEVICES": "0", "HF_HUB_DISABLE_PROGRESS_BARS": "1",
                 "VLLM_LOGGING_LEVEL": "INFO"})
vllm_server = start_server(
    ["vllm", "serve", "Qwen/Qwen2.5-7B-Instruct-AWQ", "--served-model-name", "qwen25-7b",
     "--host", "127.0.0.1", "--port", "8000", "--max-model-len", "2048",
     "--kv-cache-memory-bytes", str(VLLM_KV_BYTES), "--enforce-eager"],
    ROOT / "vllm-awq.log", env=vllm_env)
TIMINGS["vllm_ready_s"] = wait_http("http://127.0.0.1:8000/v1/models", timeout=900)
vllm_cfg = extract_lines(
    ROOT / "vllm-awq.log",
    r"Maximum concurrency|num_gpu_blocks|GPU KV cache size|Available KV|preempt|gpu_memory|memory usage|model weights|KV cache memory",
    "vllm-config.txt")
print("\\n".join(vllm_cfg[:25]))
print("Maximum concurrency nel log vLLM:", any("Maximum concurrency" in line for line in vllm_cfg))
run_grid("vllm-awq", "http://127.0.0.1:8000/v1", "qwen25-7b", "vllm-awq")
TIMINGS["stop_vllm_s"] = stop_server(vllm_server, patterns=["vllm serve"])
''')

md("""
## Aggregazione (3 ripetizioni) e grafici

Per ogni braccio e livello: mediana, minimo e massimo delle 3 ripetizioni
(`summary.csv`). Le due figure Plotly seguono `grafici-spec.md` (colori, legenda in alto,
altezza 460, nota Ollama default, numeri all'italiana).
""")

code('''
runtime_files = [
    ("ollama-default-np", "ollama-default-np.csv"),
    ("ollama-np32", "ollama-np32.csv"),
    ("llama-cpp-np32", "llama-cpp-np32.csv"),
    ("vllm-awq", "vllm-awq.csv"),
]
summary_rows = []
for runtime, filename in runtime_files:
    with open(RESULTS / filename, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    levels = sorted({int(row["concurrency"]) for row in rows})
    for level in levels:
        sel = [row for row in rows if int(row["concurrency"]) == level]
        def vals(key):
            return [float(row[key]) for row in sel if row.get(key) not in (None, "")]
        agg = vals("agg_tok_s")
        ttft = vals("ttft_median_s")
        vram = vals("vram_peak_gb")
        ttft_max = vals("ttft_max_s")
        summary_rows.append({
            "runtime": runtime, "concurrency": level, "repeats": len(sel),
            "completed_sum": sum(int(row["completed"]) for row in sel),
            "failed_sum": sum(int(row["failed"]) for row in sel),
            "agg_tok_s_median": round(statistics.median(agg), 2),
            "agg_tok_s_min": round(min(agg), 2), "agg_tok_s_max": round(max(agg), 2),
            "per_req_tok_s_median": round(statistics.median(vals("per_req_tok_s_median")), 2),
            "ttft_median_s_median": round(statistics.median(ttft), 3),
            "ttft_median_s_min": round(min(ttft), 3), "ttft_median_s_max": round(max(ttft), 3),
            "ttft_max_s_median": round(statistics.median(ttft_max), 3),
            "vram_peak_gb_median": round(statistics.median(vram), 3),
            "vram_peak_gb_max": round(max(vram), 3),
        })
fieldnames = list(summary_rows[0].keys())
with open(RESULTS / "summary.csv", "w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(summary_rows)

print(f"{'runtime':<18} {'conc':>4} {'tok/s med':>10} {'min-max':>15} {'TTFT med':>9} {'VRAM GB':>8} {'ok tot':>7}")
for row in summary_rows:
    print(f"{row['runtime']:<18} {row['concurrency']:>4} {row['agg_tok_s_median']:>10.2f} "
          f"{row['agg_tok_s_min']:>7.2f}-{row['agg_tok_s_max']:<7.2f} "
          f"{row['ttft_median_s_median']:>9.3f} {row['vram_peak_gb_median']:>8.3f} "
          f"{row['completed_sum']:>4}/{row['completed_sum'] + row['failed_sum']}")
print("scritto summary.csv, righe:", len(summary_rows))
''')

code('''
try:
    import plotly.graph_objects as go
except ImportError:
    run(["uv", "pip", "install", "--system", "plotly"], timeout=600)
    import plotly.graph_objects as go

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
TEXT = "#1e1e1e"
MUTED = "#55606b"
GRID = "#e6e8eb"
AXIS = "#c9ced4"
LEVELS_FIG = ["1", "4", "8", "32"]

def it(value, digits):
    return f"{value:.{digits}f}".replace(".", ",")

def rgba(hex_color, alpha=0.6):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"

STYLES = [
    ("llama-cpp-np32", "llama.cpp (-np 32)", "#0f766e", "lines+markers"),
    ("vllm-awq", "vLLM (AWQ)", "#c2410c", "lines+markers"),
    ("ollama-np32", "Ollama (np32)", "#5b53c7", "lines+markers"),
    ("ollama-default-np", "Ollama default", "#64707a", "lines+markers"),
]

def series_rows(runtime):
    return sorted([r for r in summary_rows if r["runtime"] == runtime], key=lambda r: r["concurrency"])

def common_layout(yaxis):
    return dict(
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", height=460,
        margin=dict(l=68, r=18, t=52, b=72),
        font=dict(family=FONT, size=12, color=TEXT),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=AXIS, font=dict(family=FONT, size=12, color=TEXT)),
        showlegend=True,
        legend=dict(orientation="h", x=0.5, xanchor="center", y=1.0, yanchor="bottom",
                    bgcolor="rgba(0,0,0,0)", borderwidth=0,
                    font=dict(family=FONT, size=12, color=TEXT),
                    itemclick=False, itemdoubleclick=False),
        xaxis=dict(title=dict(text="Richieste concorrenti", font=dict(size=13, color=TEXT)),
                   type="category", categoryorder="array", categoryarray=LEVELS_FIG,
                   showgrid=False, zeroline=False, showline=True, linecolor=AXIS, linewidth=1,
                   ticks="", tickfont=dict(size=12, color=MUTED)),
        yaxis=yaxis,
        annotations=([dict(xref="paper", yref="paper", x=0, y=-0.16, xanchor="left", yanchor="top",
                           showarrow=False, align="left",
                           text="Ollama default: misurato solo a 1 e 32 richieste",
                           font=dict(family=FONT, size=11, color=MUTED))]
                     if len(series_rows("ollama-default-np")) < 4 else []),
    )

def make_figure(value_key, min_key, max_key, digits, yaxis, unit):
    fig = go.Figure()
    for runtime, name, color, mode in STYLES:
        rows = series_rows(runtime)
        if not rows:
            continue
        x = [str(r["concurrency"]) for r in rows]
        y = [r[value_key] for r in rows]
        custom = [[it(r[value_key], digits), it(r[min_key], digits) + "–" + it(r[max_key], digits)]
                  for r in rows]
        fig.add_trace(go.Scatter(
            x=x, y=y, name=name, mode=mode,
            line=dict(color=color, width=3, shape="linear"),
            marker=dict(size=8.5, color=color, line=dict(color="#ffffff", width=1.5)),
            error_y=dict(type="data", symmetric=False,
                         array=[r[max_key] - r[value_key] for r in rows],
                         arrayminus=[r[value_key] - r[min_key] for r in rows],
                         color=rgba(color, 0.6), thickness=1.3, width=5),
            customdata=custom,
            hovertemplate=name + " · %{x} richieste: %{customdata[0]} " + unit
                          + " (min–max %{customdata[1]})<extra></extra>",
        ))
    fig.update_layout(**common_layout(yaxis))
    return fig

HTML_STYLE = ("<meta name='viewport' content='width=device-width, initial-scale=1'>"
              "<style>html,body{margin:0;background:#fff}"
              "div.plotly-graph-div{width:100%;height:100%}</style>")
MOBILE_SCRIPT = (
    "var gd=document.querySelector('.plotly-graph-div');"
    "function shrink(fs,w){if(fs<9)return;"
    "Plotly.relayout(gd,{'legend.font.size':fs}).then(function(){"
    "var L=gd._fullLayout&&gd._fullLayout.legend;"
    "if(L&&L._length&&L._length>w-12){shrink(fs-1,w);}});}"
    "function fit(){if(!gd||!window.Plotly)return;var w=window.innerWidth;"
    "if(w<480){Plotly.relayout(gd,{margin:{l:52,r:10,t:52,b:72}}).then(function(){shrink(11,w);});}"
    "else{Plotly.relayout(gd,{margin:{l:68,r:18,t:52,b:72},'legend.font.size':12});}}"
    "window.addEventListener('resize',fit);"
    "if(document.readyState!=='loading'){fit();}else{document.addEventListener('DOMContentLoaded',fit);}"
)

def write_chart(fig, path, html_title, post_script=MOBILE_SCRIPT):
    fig.write_html(
        path, include_plotlyjs="cdn", full_html=True,
        config={"responsive": True, "displayModeBar": False, "scrollZoom": False},
        post_script=post_script,
    )
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<title>.*?</title>", "", text, count=1)
    text = text.replace("<head>", "<head>" + HTML_STYLE + f"<title>{html_title}</title>", 1)
    path.write_text(text, encoding="utf-8")

throughput_yaxis = dict(
    title=dict(text="token/s aggregati", font=dict(size=13, color=TEXT)),
    type="linear", range=[0, 550],
    tickvals=[0, 100, 200, 300, 400, 500],
    ticktext=["0", "100", "200", "300", "400", "500"],
    showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False,
    showline=True, linecolor=AXIS, linewidth=1, ticks="",
    tickfont=dict(size=12, color=MUTED),
)
fig = make_figure("agg_tok_s_median", "agg_tok_s_min", "agg_tok_s_max", 1,
                  throughput_yaxis, "tok/s")
write_chart(fig, RESULTS / "throughput.html", "Token al secondo aggregati per richieste concorrenti")
print("scritto throughput.html")

ttft_yaxis = dict(
    title=dict(text="Tempo alla prima risposta (s, scala log)", font=dict(size=13, color=TEXT)),
    type="log", range=[-2, 2],
    tickvals=[0.01, 0.1, 1, 10, 100],
    ticktext=["0,01", "0,1", "1", "10", "100"],
    showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False,
    showline=True, linecolor=AXIS, linewidth=1, ticks="",
    tickfont=dict(size=12, color=MUTED),
)
fig2 = make_figure("ttft_median_s_median", "ttft_median_s_min", "ttft_median_s_max", 3,
                   ttft_yaxis, "s")
write_chart(fig2, RESULTS / "ttft.html", "Tempo alla prima risposta (s, scala log) per richieste concorrenti")
print("scritto ttft.html")

# --- Quarto grafico: le tre ripetizioni (grafici-spec.md §11)
OFFSETS = {
    "llama-cpp-np32": -0.30,
    "vllm-awq": -0.10,
    "ollama-np32": 0.10,
    "ollama-default-np": 0.30,
}
RAW_RUNS = {}
for runtime, filename in runtime_files:
    with open(RESULTS / filename, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for level in (1, 4, 8, 32):
        vals = sorted(float(r["agg_tok_s"]) for r in rows if int(r["concurrency"]) == level)
        RAW_RUNS[(runtime, level)] = vals

fig3 = go.Figure()
for runtime, name, color, mode in STYLES:
    offset = OFFSETS[runtime]
    stem_x, stem_y = [], []
    dash_x, dash_y, dash_custom = [], [], []
    point_x, point_y, point_custom = [], [], []
    for level in (1, 4, 8, 32):
        vals = RAW_RUNS[(runtime, level)]
        med = statistics.median(vals)
        x = (1, 4, 8, 32).index(level) + offset
        stem_x += [x, x, None]
        stem_y += [vals[0], vals[-1], None]
        text = (name + " · " + str(level) + " richieste · mediana " + it(med, 2)
                + " tok/s (rep " + " / ".join(it(v, 2) for v in vals) + ")")
        dash_x.append(x)
        dash_y.append(med)
        dash_custom.append(text)
        for v in vals:
            point_x.append(x)
            point_y.append(v)
            point_custom.append(text)
    fig3.add_trace(go.Scatter(
        x=[-0.49], y=[-50], mode="lines+markers", name=name, hoverinfo="skip",
        line=dict(color=rgba(color, 1.0), width=2.5),
        marker=dict(size=8, color=rgba(color, 0.62), line=dict(color="#ffffff", width=1)),
        cliponaxis=True,
    ))
    fig3.add_trace(go.Scatter(
        x=stem_x, y=stem_y, mode="lines", hoverinfo="skip", showlegend=False,
        line=dict(color=rgba(color, 0.35), width=1),
    ))
    fig3.add_trace(go.Scatter(
        x=point_x, y=point_y, mode="markers", showlegend=False,
        marker=dict(size=8, color=rgba(color, 0.62), line=dict(color="#ffffff", width=1)),
        customdata=point_custom, hovertemplate="%{customdata}<extra></extra>",
    ))
    fig3.add_trace(go.Scatter(
        x=dash_x, y=dash_y, mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(symbol="line-ew", size=16, color=rgba(color, 1.0),
                    line=dict(color=rgba(color, 1.0), width=2.5)),
    ))

rep_axis = dict(
    title=dict(text="Richieste concorrenti", font=dict(size=13, color=TEXT)),
    type="linear", range=[-0.5, 3.5],
    tickvals=[0, 1, 2, 3], ticktext=["1", "4", "8", "32"],
    showgrid=False, zeroline=False, showline=True, linecolor=AXIS, linewidth=1,
    ticks="", tickfont=dict(size=12, color=MUTED),
)
fig3.update_layout(
    paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", height=460,
    margin=dict(l=68, r=18, t=34, b=104),
    font=dict(family=FONT, size=12, color=TEXT),
    hovermode="closest",
    hoverlabel=dict(bgcolor="#ffffff", bordercolor=AXIS, font=dict(family=FONT, size=12, color=TEXT)),
    showlegend=True,
    legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.22, yanchor="top",
                bgcolor="rgba(0,0,0,0)", borderwidth=0,
                font=dict(family=FONT, size=12, color=TEXT),
                itemclick=False, itemdoubleclick=False),
    xaxis=rep_axis, yaxis=throughput_yaxis,
    annotations=[dict(xref="paper", yref="paper", x=0, y=1.0, xanchor="left", yanchor="top",
                      showarrow=False, align="left",
                      text="Punti: le 3 ripetizioni · trattino: mediana",
                      font=dict(family=FONT, size=11, color=MUTED))],
)
REP_MOBILE_SCRIPT = (
    "var gd=document.querySelector('.plotly-graph-div');"
    "function shrink(fs,w){if(fs<9)return;"
    "Plotly.relayout(gd,{'legend.font.size':fs}).then(function(){"
    "var L=gd._fullLayout&&gd._fullLayout.legend;"
    "if(L&&L._length&&L._length>w-12){shrink(fs-1,w);}});}"
    "function fit(){if(!gd||!window.Plotly)return;var w=window.innerWidth;"
    "if(w<480){Plotly.relayout(gd,{margin:{l:52,r:10,t:34,b:120},legend:{y:-0.30}})"
    ".then(function(){shrink(11,w);});}"
    "else{Plotly.relayout(gd,{margin:{l:68,r:18,t:34,b:104},legend:{y:-0.22},'legend.font.size':12});}}"
    "window.addEventListener('resize',fit);"
    "if(document.readyState!=='loading'){fit();}else{document.addEventListener('DOMContentLoaded',fit);}"
)
write_chart(fig3, RESULTS / "repetitions.html",
            "Le tre ripetizioni dei token al secondo per configurazione e richieste concorrenti: punti = ripetizioni, trattino = mediana; Ollama default, Ollama con NUM_PARALLEL=32, llama.cpp, vLLM",
            post_script=REP_MOBILE_SCRIPT)
print("scritto repetitions.html")
''')

md("""
## Salvataggio e pulizia

Log e ritagli di configurazione restano in `results/`; pesi GGUF, binari e tarball vengono
cancellati dal working, così l'output del kernel è leggero.
""")

code('''
for name in ["ollama-default.log", "ollama-np32.log", "vllm-awq.log"]:
    src = ROOT / name
    if src.exists():
        shutil.copy2(src, RESULTS / name)
verbose_llama_log = ROOT / "llama-server.log"
if verbose_llama_log.exists():
    verbose_llama_log.unlink()
for name in ["ollama-default.log", "ollama-np32.log", "vllm-awq.log"]:
    root_log = ROOT / name
    if root_log.exists():
        root_log.unlink()

meta = {
    "tool_sha": TOOL_SHA,
    "versions": VERSIONS,
    "timings_s": TIMINGS,
    "gpu": subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                          capture_output=True, text=True).stdout.strip(),
    "max_tokens": MAX_TOKENS,
    "temperature": 0,
    "levels": LEVELS,
    "requests_per_level": {str(k): v for k, v in REQUESTS_PER_LEVEL.items()},
    "repeats": REPEATS,
    "prompt_file": "questions_it.txt",
    "questions": len(QUESTIONS),
    "config": {
        "ollama": "OLLAMA_CONTEXT_LENGTH=2048; default: no OLLAMA_NUM_PARALLEL; np32: OLLAMA_NUM_PARALLEL=32",
        "llama_cpp": "-ngl 99 -c 65536 -np 32 --no-warmup --verbose (n_ctx_slot=2048)",
        "vllm": f"--max-model-len 2048 --kv-cache-memory-bytes {VLLM_KV_BYTES} --enforce-eager",
        "single_gpu": "CUDA_VISIBLE_DEVICES=0 for all arms",
    },
    "gguf": "bartowski/Qwen2.5-7B-Instruct-GGUF Qwen2.5-7B-Instruct-Q4_K_M.gguf (4.68 GB)",
    "vllm_model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
}
(RESULTS / "run-meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

shutil.rmtree(MODELS, ignore_errors=True)
shutil.rmtree(ROOT / "llama.cpp", ignore_errors=True)
for leftover in ["llama.tar.gz", "cudart.tar.gz"]:
    path = ROOT / leftover
    if path.exists():
        path.unlink()

for path in sorted(RESULTS.iterdir()):
    if path.is_file():
        print(f"{path.name:<28} {path.stat().st_size:>8} bytes")
print("righe summary:", len(summary_rows), "| righe griglia totale:",
      sum(int(r["repeats"]) for r in summary_rows))
''')

for index, cell in enumerate(cells):
    cell["id"] = f"cell-{index:02d}"

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.13"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

import nbformat  # noqa: E402
nbformat.validate(nbformat.read(OUT, as_version=4))
print("notebook valid:", OUT, "cells:", len(cells))

STAGING.mkdir(parents=True, exist_ok=True)
(STAGING / "notebook.ipynb").write_text(OUT.read_text(encoding="utf-8"), encoding="utf-8")
metadata = {
    "id": "tangelus/ollama-vs-llama-cpp-v2",
    "title": "ollama-vs-llama-cpp-v2",
    "code_file": "notebook.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_internet": True,
    "dataset_sources": [],
    "competition_sources": [],
    "kernel_sources": [],
    "model_sources": [],
}
(STAGING / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
print("staging ready:", STAGING)
