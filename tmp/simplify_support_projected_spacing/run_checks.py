"""Keep UTF-8 test output and truthful process status outside PowerShell streams."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

folder = Path(__file__).resolve().parent
name, *args = sys.argv[1:]
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
start = time.monotonic()
path = folder / (name + '.log')
with path.open('wb') as output:
    result = subprocess.run([sys.executable, '-m', 'unittest', *args], stdout=output, stderr=subprocess.STDOUT, env=env)
entry = {'name':name, 'args':args, 'exit_code':result.returncode, 'seconds':round(time.monotonic()-start,2)}
with (folder/'checks.jsonl').open('a', encoding='utf-8') as output:
    output.write(json.dumps(entry)+'\n')
print(json.dumps(entry))
print('\n'.join(path.read_text(encoding='utf-8').splitlines()[-20:]))
sys.exit(result.returncode)
