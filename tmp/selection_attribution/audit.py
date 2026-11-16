"""Final read-only integrity audit; output only under the probe directory."""
from pathlib import Path
import ast
import hashlib
import json

OUT=Path(__file__).parent
ROOT=OUT.parents[1]
BASE=ROOT/'tmp/reduce_dxf_preview_selection_b2'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
baseline=load(BASE/'baseline.json')
analysis=load(OUT/'analysis.json')
source_names=('dxf_import/dialog.py','dxf_import/preview.py','dxf_import/preview_pan.py','dxf_import/candidate_points.py')
provenance={p:dict(before=sha(BASE/'before'/p),before_baseline=baseline[p],before_match=sha(BASE/'before'/p)==baseline[p],
                   after=sha(ROOT/p),historical_after=load(BASE/'after-verified.json')['implementation_sha256'][p],
                   after_match=sha(ROOT/p)==load(BASE/'after-verified.json')['implementation_sha256'][p]) for p in source_names}
reports={p.stem:load(p) for p in OUT.glob('*.json') if any(token in p.stem for token in ('-low-','-pointer-','-profile-final','-ablation-final'))}
all_rows=[r for d in reports.values() for r in d['samples']]
comparisons=[r for d in analysis['low'].values() for r in d.get('comparability',[])]
result=dict(protected=analysis['protected'],source_provenance=provenance,
    additional_main_py_prior_apply_baseline=dict(expected=baseline.get('main.py'),actual=sha(ROOT/'main.py'),matches=baseline.get('main.py')==sha(ROOT/'main.py')),
    official_runs=load(OUT/'runs.json'),pointer_runs=load(OUT/'pointer-runs.json'),
    report_hash_matches={label:all(d['hashes'][p]==provenance[p]['before' if d['version']=='before' else 'after'] for p in source_names) for label,d in reports.items()},
    seed_hashes=sorted({d['recognized_input_hash'] for d in reports.values()}),
    official_samples=len(all_rows),all_changed=all(r['changed'] for r in all_rows),all_formal_equal=all(r['formal_equal'] for r in all_rows),
    all_final_reference=all(r['reference_final'] for r in all_rows),callback_errors={n:d['errors'] for n,d in reports.items() if d['errors']},
    pairs=len(comparisons),pair_failures=[r for r in comparisons if not all(v for k,v in r.items() if k not in ('round','index'))],
    full_counts={label:sorted({r['full'] for r in d['samples']}) for label,d in reports.items()},tmp_python_ast={})
for p in OUT.glob('*.py'):
    ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
    result['tmp_python_ast'][p.name]='valid'
assert not result['protected']['changed'] and not result['protected']['new']
assert all(d['before_match'] and d['after_match'] for d in provenance.values())
assert all(result['report_hash_matches'].values())
assert len(result['seed_hashes'])==1
assert result['official_samples']==543 and result['pairs']==189
assert all(result[k] for k in ('all_changed','all_formal_equal','all_final_reference'))
assert not result['callback_errors'] and not result['pair_failures']
assert all(r['exit']==0 for r in result['official_runs']+result['pointer_runs'])
result['evidence_files']={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.iterdir() if p.is_file() and p.name!='integrity.json'}
(OUT/'integrity.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:result[k] for k in ('official_samples','pairs','all_changed','all_formal_equal','all_final_reference','callback_errors','pair_failures','protected','tmp_python_ast')},ensure_ascii=True))
