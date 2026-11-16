"""Scoped semantic merge and archive evidence; preserves unrelated requirements."""
from pathlib import Path
import hashlib
import json
import re
import sys

root=Path(__file__).resolve().parents[2]
out=Path(__file__).parent
change=root/'openspec/changes/reduce-dxf-preview-selection-full-redraws'
caps=('dxf-review-member-selection','dxf-review-preview-local-refresh')
def blocks(text):
    return {m.group(1):m.group(0).strip() for m in re.finditer(
        r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |^## |\Z)',text,re.M|re.S)}

member=root/'openspec/specs'/caps[0]/'spec.md'
local=root/'openspec/specs'/caps[1]/'spec.md'
if '--verify' in sys.argv:
    saved=json.loads((out/'merge.json').read_text(encoding='utf-8'))
    for cap in caps:
        delta=blocks((change/'specs'/cap/'spec.md').read_text(encoding='utf-8'))
        current=(root/'openspec/specs'/cap/'spec.md').read_text(encoding='utf-8')
        merged=blocks(current)
        assert all(merged.get(n)==b for n,b in delta.items()),cap
        assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements',current,re.M)
        assert current.count('## Requirements\n')==1
        if cap==caps[0]:
            assert all(merged.get(n)==b for n,b in saved['preserved'].items())
    print('All 7 delta requirements / 42 scenarios synchronized; 3 unrelated requirements preserved.')
    sys.exit(0)

assert not local.exists(),'New capability unexpectedly exists; reassess before sync'
before=member.read_text(encoding='utf-8')
d1=(change/'specs'/caps[0]/'spec.md').read_text(encoding='utf-8')
d2=(change/'specs'/caps[1]/'spec.md').read_text(encoding='utf-8')
old=blocks(before);delta=blocks(d1)
modified=blocks(d1.split('## MODIFIED Requirements\n',1)[1].split('## ADDED Requirements\n',1)[0])
added=blocks(d1.split('## ADDED Requirements\n',1)[1])
assert len(old)==4 and len(modified)==1 and len(added)==1 and len(blocks(d2))==5
result=before
for name,block in modified.items():
    assert name in old
    old_scenarios=set(re.findall(r'^#### Scenario: (.+)$',old[name],re.M))
    assert old_scenarios<=set(re.findall(r'^#### Scenario: (.+)$',block,re.M))
    result=result.replace(old[name],block)
for name,block in added.items():
    assert name not in old
    result=result.rstrip()+'\n\n'+block+'\n'
nav='- **P0 現在必讀**：「固定視野的純構件改選應保留既有基礎場景」R1；一般清單 refit／focus 變更仍保留 FULL，先跳過效能量測。\n'
result=result.replace('## 閱讀導航\n\n','## 閱讀導航\n\n'+nav,1)
result=result.replace('- **P1 實作前閱讀**：','- **P1 實作前閱讀**：[局部刷新規格](../dxf-review-preview-local-refresh/spec.md) R4／R5 的 B2 coverage／命中契約；',1)
purpose=d2.split('## Purpose\n',1)[1].split('## ADDED Requirements\n',1)[0].strip()
local_text='''# dxf-review-preview-local-refresh Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：R2／R3 適用範圍、R4 的 B2 coverage／guard／資源邊界、R5 的畫面與命中等價；R6 量測明細可先跳過。
- **P1 實作前閱讀**：本文件完整 scenarios、[構件選取規格](../dxf-review-member-selection/spec.md) R1，以及 [封存設計](../../changes/archive/2026-11-16-reduce-dxf-preview-selection-full-redraws/design.md) D1～D6／z-order implementation note。
- **P2 需要時再讀**：[Pan 規格](../dxf-review-preview-pan/spec.md)、[圖層資格](../dxf-review-layer-visibility/spec.md)、[Column lifecycle](../dxf-column-association-repair/spec.md) 及 [封存驗證](../../changes/archive/2026-11-16-reduce-dxf-preview-selection-full-redraws/verification.md)；Solver／辨識／持久化可先跳過。

## Purpose

'''+purpose+'\n\n## Requirements\n\n'+'\n\n'.join(blocks(d2).values())+'\n'
preserved={n:b for n,b in old.items() if n not in modified}
assert len(preserved)==3
assert all(blocks(result)[n]==b for n,b in preserved.items())
summary=dict(added=6,modified=1,removed=0,renamed=0,delta_requirements=7,
    delta_scenarios=sum(len(re.findall(r'^#### Scenario:',t,re.M)) for t in (d1,d2)),
    preserved=preserved,spec_rules_snapshot_valid=True)
assert summary['delta_scenarios']==42
if '--apply' in sys.argv:
    out.mkdir(parents=True,exist_ok=True)
    (out/'member-before.md').write_bytes(member.read_bytes())
    paths=[p for folder in ('dxf_import','bracing_optimizer','tests','docs','openspec') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += [root/n for n in ('README.md','AGENTS.md','main.py','pyproject.toml')]
    baseline={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (out/'baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf-8')
    for name,h in json.loads((root/'tmp/selection_zorder_refinement/analysis.json').read_text(encoding='utf-8'))['source_hashes'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name
    member.write_text(result,encoding='utf-8')
    local.parent.mkdir(parents=True,exist_ok=True)
    local.write_text(local_text,encoding='utf-8')
    (out/'merge.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='preserved'},ensure_ascii=False))
