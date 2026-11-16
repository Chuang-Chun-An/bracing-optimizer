"""Run regression only after all serial native measurements have finished."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

out=Path(__file__).parent
deadline=time.monotonic()+1800
while True:
    assert time.monotonic()<deadline,'measurement driver did not finish'
    try:
        runs=json.loads((out/'runs.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):
        runs=[]
    if any(r['exit'] for r in runs):
        sys.exit('measurement failed; inspect preserved logs')
    if len(runs)==6:
        break
    time.sleep(1)
os.environ['TCL_LIBRARY']='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tcl8.6'
os.environ['TK_LIBRARY']='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tk8.6'
print('All six native probes complete. Starting serial regression.',flush=True)
code=subprocess.call([sys.executable,'-B',str(out/'regression.py')])
print('Regression exit:',code,flush=True)
sys.exit(code)
