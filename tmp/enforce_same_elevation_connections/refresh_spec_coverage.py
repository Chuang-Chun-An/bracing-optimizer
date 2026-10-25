import json
from pathlib import Path
import re

requirements=[]
for path in sorted(Path('openspec/changes/enforce-same-elevation-connections/specs').glob('*/spec.md')):
    section=None
    current=None
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            section=line
            current=None
        elif line.startswith('### Requirement:') and section in ('## ADDED Requirements','## MODIFIED Requirements'):
            current={'capability':path.parent.name,'requirement':line.split(':',1)[1].strip(),'scenarios':[]}
            requirements.append(current)
        elif current is not None and line.startswith('#### Scenario:'):
            current['scenarios'].append(line.split(':',1)[1].strip())
report={'change':'enforce-same-elevation-connections','status':'final full regression running; A approved',
        'active_requirement_count':len(requirements),'scenario_count':sum(len(r['scenarios']) for r in requirements),
        'requirements':requirements}
Path('tmp/enforce_same_elevation_connections/spec-coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(report['active_requirement_count'],report['scenario_count'])
