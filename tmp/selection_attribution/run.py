"""Run native probes serially; alternate version order across three rounds."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

out=Path(__file__).parent
os.environ['TCL_LIBRARY']='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tcl8.6'
os.environ['TK_LIBRARY']='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tk8.6'
jobs=[(v,'low',str(i)) for i,order in enumerate((('before','after'),('after','before'),('before','after')),1) for v in order]
jobs += [('before','profile','final'),('after','profile','final'),('after','ablation','final')]
results=[]
for version,mode,run in jobs:
    label=f'{version}-{mode}-{run}'
    print('START',label,flush=True)
    start=time.perf_counter()
    with (out/(label+'.log')).open('w',encoding='utf-8') as log:
        p=subprocess.run([sys.executable,'-B',str(out/'probe.py'),version,mode,run],stdout=log,stderr=subprocess.STDOUT)
    results.append(dict(label=label,exit=p.returncode,seconds=time.perf_counter()-start))
    (out/'runs.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print('DONE',results[-1],flush=True)
    if p.returncode:
        print((out/(label+'.log')).read_text(encoding='utf-8')[-7000:],flush=True)
        sys.exit(p.returncode)
