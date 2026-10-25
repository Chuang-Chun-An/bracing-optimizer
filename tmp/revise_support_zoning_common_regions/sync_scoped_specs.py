"""Scoped semantic merge; defaults to a read-only preview."""
from pathlib import Path
import hashlib
import json
import re
import sys

root=Path.cwd().resolve()
change=root/'openspec/changes/revise-support-zoning-common-regions'
snapshot=json.loads((root/'tmp/revise_support_zoning_common_regions/specs_instructions.json').read_text(encoding='utf-16'))
assert Path(snapshot['planningHome']['root']).resolve()==root
paths=[Path(path) for path in snapshot['existingOutputPaths']]
assert {path.parent.name for path in paths}=={'support-adjacency','support-common-regions','support-jack-configuration'}

def requirements(text):
    markers=list(re.finditer(r'^### Requirement: (.+)$',text,re.M))
    values={}
    for index,marker in enumerate(markers):
        body=text[marker.end():markers[index+1].start() if index+1<len(markers) else len(text)]
        body=re.split(r'^## ',body,flags=re.M)[0].strip()
        assert marker[1] not in values
        values[marker[1]]=body
    return values

def scenarios(text):return re.findall(r'^#### Scenario: (.+)$',text,re.M)

adjacency_prefix='''# support-adjacency Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「DXF 新匯入支撐必須保留未分組」、「Zoning geometry shall be valid before Phase 2」及「Adjacent Jack spacing shall use longitudinal station offset」。
- **P1 實作前閱讀**：同向、SharedLayoutGroup physical lane facts、Phase2、人工、minimum及diagnostics；共同柱列、target mapping與成果來源讀 `../support-common-regions/spec.md`。
- **P2 需要時再讀**：Main edits、failure preservation及unrelated behavior；Jack／必要接點讀 `../support-jack-configuration/spec.md` 與 `../support-required-joints/spec.md`。Waler及DXF member recognition可先跳過。
- **規則分類**：同向、正長overlap與同共同區域相鄰spacing是Engineering Hard Constraints；自動target為搜尋條件，人工豁免。來源marker、local／common分離及None為資料契約；不調整Phase1評分或RequiredJoints station。

## Purpose

定義使用者依設計圖指定 Support Zoning、新 DXF 支撐留白、同組長短及錯開幾何驗證、與輸入順序無關的相鄰 units，以及求解、人工修改、minimum與diagnostics共用的現場 Jack 投影比較。雙路以一個layout unit保留全部physical lane facts，歷史成果附比較來源限定。

## Requirements

'''
common_nav='''# support-common-regions Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「投影數值判定必須保留工程門檻」、「局部目標區域必須唯一對應共同區域」及「成果比較語意必須獨立辨識」。
- **P1 實作前閱讀**：共同位置、柱列來源、嚴格目標、完整提交、typed projection及來源輸出；相鄰pairs讀 `../support-adjacency/spec.md`。
- **P2 需要時再讀**：局部保存、人工豁免及必要接點獨立契約；Jack讀 `../support-jack-configuration/spec.md`，必要接點讀 `../support-required-joints/spec.md`。DXF recognition及Waler可先跳過。

## Purpose

'''

staged=[];report=[]
for delta_path in paths:
    delta=delta_path.read_text(encoding='utf-8')
    target=root/'openspec/specs'/delta_path.parent.name/'spec.md'
    base=target.read_text(encoding='utf-8') if target.exists() else ''
    merged=requirements(base)
    original=dict(merged);changed=set()
    for old,new in re.findall(r'^- FROM: `### Requirement: (.+)`\s*^- TO: `### Requirement: (.+)`',delta,re.M):
        assert old in merged and new not in merged
        merged={new if key==old else key:value for key,value in merged.items()}
        changed.add(old);changed.add(new)
    sections=re.split(r'^## (ADDED|MODIFIED|REMOVED) Requirements\s*$',delta,flags=re.M)
    for index in range(1,len(sections),2):
        op=sections[index]
        for name,body in requirements(sections[index+1]).items():
            changed.add(name)
            if op=='REMOVED':
                assert name in merged;del merged[name]
            elif op=='MODIFIED':
                assert name in merged
                assert set(scenarios(merged[name]))<=set(scenarios(body)),('lost scenarios',name)
                merged[name]=body
            else:
                assert name not in merged;merged[name]=body
    assert merged
    if target.parent.name=='support-adjacency':
        prefix=adjacency_prefix
    elif base:
        prefix=base.split('### Requirement:',1)[0]
    else:
        purpose=re.search(r'^## Purpose\s*\n(.*?)(?=^## )',delta,re.S|re.M)[1].strip()
        prefix=common_nav+purpose+'\n\n## Requirements\n\n'
    text=prefix+'\n\n'.join('### Requirement: '+name+'\n\n'+body for name,body in merged.items())+'\n'
    assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements',text,re.M)
    assert all(merged[key]==value for key,value in original.items() if key not in changed)
    staged.append((target,text))
    report.append({'capability':target.parent.name,'requirements':len(merged),
                   'scenarios':sum(len(scenarios(body)) for body in merged.values()),
                   'preserved_unmodified':sum(key not in changed for key in original)})

if '--write' in sys.argv:
    for target,text in staged:
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(text,encoding='utf-8')
print(json.dumps({'mode':'write' if '--write' in sys.argv else 'preview','specs':report},ensure_ascii=False,indent=2))
