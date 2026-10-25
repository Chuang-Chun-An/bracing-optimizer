import json
from pathlib import Path
p=Path(__file__).resolve().parent/'source-recovery.candidate.json'
d=json.loads(p.read_text(encoding='utf-8'))
for e in d['edges']:
    if e['id']=='candidate-accepted':e['label']='可採用'
    if e['id']=='cancel-source-recovery':e.update(fromSide='top',toSide='right',route='auto')
    if e['id']=='source-invalid':e.update(label='否，選重試',fromSide='bottom',toSide='top',route='straight')
    if e['id']=='candidate-rejected':e.update(fromSide='bottom',toSide='bottom',route='bottom-channel')
    if e['id']=='source-ok':e.update(label='是，恢復',fromSide='right',toSide='left',route='straight')
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
