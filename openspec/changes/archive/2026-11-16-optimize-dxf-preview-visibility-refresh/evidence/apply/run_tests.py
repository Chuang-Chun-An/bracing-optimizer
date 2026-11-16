"""Run native checks with explicit process status and isolated logs."""
from pathlib import Path
import json
import os
import subprocess
import sys

out = Path(__file__).parent
label, *names = sys.argv[1:]
env = os.environ.copy()
env['PYTHONPATH'] = '.;tests'
env['TCL_LIBRARY'] = 'C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tcl8.6'
env['TK_LIBRARY'] = 'C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tk8.6'
args = [sys.executable, '-B', '-m', 'unittest', *names]
with (out/(label+'.log')).open('w',encoding='utf8') as log:
    result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, env=env)
(out/(label+'.json')).write_text(json.dumps({'arguments':args[1:], 'returncode':result.returncode},indent=2),encoding='utf8')
print((out/(label+'.log')).read_text(encoding='utf8')[-7000:])
sys.exit(result.returncode)
