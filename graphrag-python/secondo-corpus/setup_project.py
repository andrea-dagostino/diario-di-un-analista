"""Create the GraphRAG project for the second corpus (same settings as the piece)."""

import importlib.util
import shutil
from pathlib import Path

BASE = Path('/workspace/team/blog/drafts/graphrag-python')
SECOND = BASE / 'secondo-corpus'
PROJ = SECOND / 'proj'

spec = importlib.util.spec_from_file_location('build_notebook', BASE / 'build_notebook.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
settings = mod.SETTINGS

# Only addition to the piece's settings: pin the OpenRouter provider (today the same
# model ranges 0.035-0.15 USD per 1M prompt tokens; ModelRun is the cheapest stable).
needle = "    call_args:\n      reasoning:\n        enabled: false\n"
replacement = ("    call_args:\n      reasoning:\n        enabled: false\n"
               "      extra_body:\n        provider:\n          only:\n            - ModelRun\n")
assert settings.count(needle) == 1, settings.count(needle)
settings = settings.replace(needle, replacement)

PROJ.mkdir(parents=True, exist_ok=True)
if (PROJ / 'prompts').exists():
    shutil.rmtree(PROJ / 'prompts')
shutil.copytree(BASE / 'proj/prompts', PROJ / 'prompts')
(PROJ / 'settings.yaml').write_text(settings)
inp = PROJ / 'input'
if inp.exists():
    shutil.rmtree(inp)
inp.mkdir()
for src in sorted((SECOND / 'input').glob('*.txt')):
    shutil.copy2(src, inp / src.name)
env_file = PROJ / '.env'
if env_file.exists():
    env_file.unlink()
print('project ready:', PROJ, '| input files', len(list(inp.glob('*.txt'))),
      '| prompts', len(list((PROJ / 'prompts').glob('*.txt'))))
print('settings lines', len(settings.splitlines()))
