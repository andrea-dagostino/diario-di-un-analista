"""Run `graphrag index` on the second corpus and record the wall-clock time."""

import json
import os
import subprocess
import time
from pathlib import Path

SECOND = Path(__file__).resolve().parent
PROJ = SECOND / 'proj'
LOG = SECOND / 'logs' / 'index.log'

key = None
for line in open('/workspace/hermes/.env'):
    if line.startswith('OPENROUTER_API_KEY='):
        key = line.strip().split('=', 1)[1].strip().strip('"').strip("'")
assert key, 'OPENROUTER_API_KEY not found'
env = dict(os.environ, GRAPHRAG_API_KEY=key)

cmd = ['uv', 'run', '--python', '3.12', '--with', 'graphrag==3.3.0',
       'graphrag', 'index', '--root', 'proj']
started = time.perf_counter()
proc = subprocess.run(cmd, cwd=SECOND, env=env, capture_output=True, text=True)
wall = time.perf_counter() - started
LOG.write_text(proc.stdout + proc.stderr)
(PROJ / 'output').mkdir(parents=True, exist_ok=True)
(PROJ / 'output' / 'index-wall.txt').write_text(f'{wall:.1f} {proc.returncode}\n')
print(json.dumps({'returncode': proc.returncode, 'wall_seconds': round(wall, 1),
                  'log': str(LOG)}))
