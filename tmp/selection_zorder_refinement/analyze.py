"""Validate all paired samples and summarize without dropping slow trials."""
from pathlib import Path
import hashlib
import json
import math
import statistics as st

root=Path(__file__).resolve().parents[2]
out=Path(__file__).parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
rows=[]; reports={}
for round_ in range(1,4):
    for version in ('before','after'):
        report=load(out/f'{version}-refine-{round_}.json')
        assert not report['errors']
        assert len(report['samples'])==50
        reports[version,round_]=report
        for row in report['samples']:
            assert row['changed'] and row['formal_equal'] and row['reference_final']
            assert row['reference_before_repair'] and row['full']==0
            assert row['native_created']==row['native_deleted']==0
            assert row['native_ids_preserved']
            assert all(row['counts'].get(k,0)==0 for k in ('delete','candidate_hits','member_hits','error_hits'))
            assert row['initial']['bounds']==row['final']['bounds']
            assert row['initial']['coverage']==row['final']['coverage']=='PreparedPanScene'
            assert row['initial']['resource']==row['final']['resource']
            if version=='after':
                assert row['counts'].get('restore',0)==row['counts'].get('tag_raise',0)==0
            rows.append(dict(row,version=version,round=round_))

pairs=[]
for round_ in range(1,4):
    before,after=reports['before',round_],reports['after',round_]
    assert before['environment']==after['environment']
    assert before['recognized_input_hash']==after['recognized_input_hash']
    for a,b in zip(before['samples'],after['samples']):
        assert (a['kind'],a['index'])==(b['kind'],b['index'])
        assert a['initial']==b['initial'],(round_,a['kind'],a['index'],'initial')
        assert a['final']==b['final'],(round_,a['kind'],a['index'],'final')
        pairs.append(dict(kind=a['kind'],round=round_,index=a['index'],delta_ms=b['total_ms']-a['total_ms']))

def dist(values):
    v=sorted(values)
    return dict(n=len(v),median=st.median(v),p95=v[math.ceil(.95*len(v))-1],min=v[0],max=v[-1])

summary={}
for kind in ('candidate_canvas','candidate_tree','swap','restore','cancel'):
    summary[kind]={}
    for version in ('before','after'):
        selected=[r for r in rows if r['kind']==kind and r['version']==version]
        summary[kind][version]={field:dist([r[field] for r in selected]) for field in
            ('total_ms','flush_ms','drain_ms','residual_ms')}
        summary[kind][version]['counts']={key:sorted({r['counts'].get(key,0) for r in selected})
            for key in ('restore','tag_raise','delete','member_hits','candidate_hits','error_hits')}
        summary[kind][version]['round_medians']={str(i):st.median(r['total_ms'] for r in selected if r['round']==i) for i in range(1,4)}
    delta=[p['delta_ms'] for p in pairs if p['kind']==kind]
    summary[kind]['paired_delta_ms']=dist(delta)
    summary[kind]['after_faster']=sum(d<0 for d in delta)

baseline=load(out/'baseline.json')
current={str(p.relative_to(root)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
    for folder in ('dxf_import','bracing_optimizer','tests','docs','openspec') for p in (root/folder).rglob('*')
    if p.is_file() and '__pycache__' not in p.parts}
for name in ('README.md','AGENTS.md','main.py','pyproject.toml'):
    current[name]=hashlib.sha256((root/name).read_bytes()).hexdigest()
changed=[name for name,sha in baseline.items() if current.get(name)!=sha]
added=sorted(set(current)-set(baseline))
history=load(out/'history-hashes.json')
assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==sha for name,sha in history.items())
expected={'dxf_import/dialog.py','tests/test_dxf_preview_local_refresh.py',
    'openspec/changes/reduce-dxf-preview-selection-full-redraws/design.md',
    'openspec/changes/reduce-dxf-preview-selection-full-redraws/tasks.md',
    'openspec/changes/reduce-dxf-preview-selection-full-redraws/verification.md'}
assert set(changed)<=expected and not added,(changed,added)
after_hash=hashlib.sha256((root/'dxf_import/dialog.py').read_bytes()).hexdigest()
assert all(reports['after',i]['hashes']['dxf_import/dialog.py']==after_hash for i in range(1,4))
result=dict(samples=len(rows),pairs=len(pairs),summary=summary,changed=changed,added=added,
    source_audit=load(out/'source-audit.json'),history_files_unchanged=len(history),
    environment=reports['after',3]['environment'],source_hashes=reports['after',3]['hashes'])
(out/'analysis.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
