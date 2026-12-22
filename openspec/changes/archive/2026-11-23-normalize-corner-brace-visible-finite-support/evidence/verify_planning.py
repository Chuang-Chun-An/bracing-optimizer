"""Planning evidence only; P0 proposal + consistency review, P1 design/spec.
Read product/history manifests; write only this change's evidence folder.
No recognition, tests, implementation tasks, or main-spec writes.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json,subprocess,hashlib,re
ROOT=Path(__file__).resolve().parents[4]
CHANGE=Path(__file__).resolve().parents[1]
OUT=CHANGE/'evidence'
NAME=CHANGE.name
sys.path.insert(0,str(ROOT/'tmp/corner_brace_visible_support_investigation'))
import audit_common as audit

def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')

before=audit.load(OUT/'blocking-review/before-manifest.json')
after=audit.manifest();prefix=CHANGE.relative_to(ROOT).as_posix()+'/'
changed=[p for p,h in before.items() if after.get(p)!=h and not p.startswith(prefix)]
unexpected=[p for p in after if p not in before and not p.startswith(prefix)]
assert not changed and not unexpected,(changed,unexpected)
corpus=audit.load(OUT/'blocking-review/B1-saved-corpus.json')
saved_changes=[r['path'] for r in corpus['files'] if hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()!=r['file_sha256']]
assert not saved_changes,saved_changes
save('scope-verification.json',{'comparison_reference':str((OUT/'blocking-review/before-manifest.json').relative_to(ROOT)),
 'monitored_existing_files':len(before),'existing_changed':changed,'unexpected_added':unexpected,
 'allowed_new_files_prefix':prefix,'production_tests_main_specs_docs_DXF_history_unchanged':True,
 'preexisting_worktree_changes_not_reverted':True,'real_saved_project_files_checked':len(corpus['files']),'real_saved_project_changes':saved_changes})
specs=list((CHANGE/'specs').rglob('spec.md'))
tasks=(CHANGE/'tasks.md').read_text(encoding='utf8')
new=(CHANGE/'specs/dxf-corner-brace-visible-finite-support/spec.md').read_text(encoding='utf8')
modified=(CHANGE/'specs/dxf-corner-brace-occluded-rail-recognition/spec.md').read_text(encoding='utf8')
assert new.count('### Requirement:')==8 and modified.count('### Requirement:')==1
assert not re.search(r'^- \[[xX]\]',tasks,re.M)
assert len(re.findall(r'^- \[ \]',tasks,re.M))==26
for p in [CHANGE/'proposal.md',CHANGE/'design.md',CHANGE/'tasks.md',CHANGE/'planning-evidence.md',CHANGE/'planning-consistency-review.md',*specs]:
    assert p.exists() and '閱讀導航' in p.read_text(encoding='utf8')
    assert '\ufffd' not in p.read_text(encoding='utf8')
save('consistency-checks.json',{'requirements':9,'new_R1_R8':8,'modified_full_requirement':1,
 'scenarios':sum(p.read_text(encoding='utf8').count('#### Scenario:') for p in specs),
 'unchecked_tasks':26,'executed_tasks':0,'planning_artifacts_complete':True,'apply_ready':False,
 'blocking':['B1 all-consumer/manual/elevation/Resume compatibility and persistence impact','B2 full D3 engineering body/diagnostic expected'],
 'B3_planning_closed':True,'current_entry_scope':{'safe':0,'fallback':149,'producer_metadata_not_implemented':True},
 'real_manual_target_census':corpus['target_mapping_census'],
 'real_corner_elevation_records':104,'elevation_canonical_transition_proven':False,
 'pure_saved_template_reconstruction_executed':True,'no_recognize_adopt_commit_benchmark_or_tests_executed':True})
sources=['tmp/corner_brace_visible_support_investigation/final-checks.json',
 'tmp/corner_brace_visible_support_investigation/authoritative-runtime-stage-counts.json',
 'tmp/corner_brace_visible_support_investigation/y05-engineering-comparison.json',
 'tmp/corner_brace_visible_support_investigation/seed-and-junction-proof.json',
 'tmp/corner_brace_visible_geometry_semantics/synthetic-results/offset_band.multi.current.json']
save('read-only-source-fingerprints.json',[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in sources])
status=subprocess.run(['openspec','status','--change',NAME,'--json'],cwd=ROOT,capture_output=True,text=True,encoding='utf8',shell=True)
assert status.returncode==0,status.stderr
save('planning-status.json',json.loads(status.stdout))
validation=subprocess.run(['openspec','validate',NAME,'--strict'],cwd=ROOT,capture_output=True,text=True,encoding='utf8',shell=True)
save('strict-validation.json',{'command':'openspec validate '+NAME+' --strict','exit_code':validation.returncode,'stdout':validation.stdout,'stderr':validation.stderr,'not_implementation_verification':True})
assert validation.returncode==0,validation.stderr
print(json.dumps({'scope_unchanged':True,'unchecked_tasks':26,'apply_ready':False,'strict_validation':validation.stdout.strip()},ensure_ascii=False))
