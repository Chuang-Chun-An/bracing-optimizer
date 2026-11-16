"""Supplement: true native Canvas clicks, unique P07, three paired rounds."""
from pathlib import Path
import json
import os
import subprocess
import sys

out=Path(__file__).parent
os.environ['TCL_LIBRARY']='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tcl8.6'
os.environ['TK_LIBRARY']='C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tk8.6'
results=[]
for i,order in enumerate((('before','after'),('after','before'),('before','after')),1):
    for version in order:
        label=f'{version}-pointer-{i}'
        print('START',label,flush=True)
        with (out/(label+'.log')).open('w',encoding='utf-8') as log:
            p=subprocess.run([sys.executable,'-B',str(out/'probe.py'),version,'pointer',str(i)],stdout=log,stderr=subprocess.STDOUT)
        results.append(dict(label=label,exit=p.returncode))
        (out/'pointer-runs.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
        print('DONE',label,p.returncode,flush=True)
        if p.returncode:
            print((out/(label+'.log')).read_text(encoding='utf-8')[-7000:],flush=True)
            sys.exit(p.returncode)
