from tests.test_dxf_source_exclusion_fixture_regression import _workflow,Y05_DXF_PATH,Y05_PROJECT
workflow=_workflow(Y05_DXF_PATH,Y05_PROJECT)
print('COUNTS',len(workflow.world_result.struts),len(workflow.world_result.beams),flush=True)
print('MISSING',workflow.missing_elevations()[:12],flush=True)
for role,collection,handles in [('strut','struts',('D1A',)),('beam','beams',('E91',))]:
    print('TARGET',role,[(m.id,m.source_handles) for m in getattr(workflow.world_result,collection) if set(handles).intersection(m.source_handles)],flush=True)
print('GROUPS',workflow.member_elevations.group_values_mm,flush=True)
print('REVIEW',[(s.role,s.member_id,s.error,s.identity) for s in workflow._elevation_state().subjects if s.error][:12],flush=True)
