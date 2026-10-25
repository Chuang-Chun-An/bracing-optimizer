import json
from pathlib import Path
import re

base=Path(__file__).resolve().parent
for name in ['candidate.json','source-recovery.candidate.json']:
    p=base/name
    d=json.loads(p.read_text(encoding='utf-8'))
    for c in d['cards']:
        c['items']=[re.sub(r'[A-Za-z0-9_./:–-]{25,}',lambda m:'\u200b'.join(m[0][i:i+18] for i in range(0,len(m[0]),18)),t) for t in c['items']]
    if name=='candidate.json':
        for e in d['edges']:
            if e['id']=='commit-success':e['label']='成功'
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
