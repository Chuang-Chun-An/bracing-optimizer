import sys
from tests.test_dxf_source_exclusion_fixture_regression import _workflow,Y05_PROJECT,Y05_DXF_PATH
def local_trace(frame,event,arg):
    if event=='line' and frame.f_lineno in {1203,1216,1303,1320,1345,1350,1362}:
        values=frame.f_locals
        if values.get('label','').startswith('CB66 '):
            current=values.get('current')
            provenance=values.get('provenance')
            print('REVIEW',frame.f_lineno,'targets',len(values.get('targets',())),
                  'matches',len(values.get('matches',())),
                  'plan',str(values.get('plan'))[:150],flush=True)
            if current:
                print('HEIGHT RECORDS',[(r.identity,r.status) for r in current.elevation_context.records
                      if r.source_identity=='corner_brace:'+ '|'.join(provenance.subject_key.source_handles)],flush=True)
    return local_trace
def global_trace(frame,event,arg):
    if frame.f_code.co_name=='replay_manual_overrides' and frame.f_code.co_filename.endswith('source_exclusion.py'):
        return local_trace
sys.settrace(global_trace)
w=_workflow(Y05_DXF_PATH,Y05_PROJECT)
sys.settrace(None)
print('INITIAL REPORT',w.last_manual_replay_report,flush=True)
print('RECORDS',[(r.identity,r.status) for r in w.member_elevations.records.values()
                  if r.identity.startswith('["corner_brace",')][:12],flush=True)
