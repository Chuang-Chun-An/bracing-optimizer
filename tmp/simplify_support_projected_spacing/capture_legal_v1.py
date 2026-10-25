"""Add a genuinely engineering-valid v1 snapshot using the isolated old producer."""
import json
from pathlib import Path
import capture_before as old

support=old.support
data=old.ProjectDataModel(struts=[{'StrutID':f'S{i}','Zoning':'Z','StartX':0,
    'StartY':i*1000,'EndX':9680,'EndY':i*1000,'TargetJackRegions':[1],'material_spec':'X'} for i in range(2)],
    inventory=[{'Spec':'X','Usage':'支撐','Length':length,'Qty':99} for length in (4000,5000)])
zone=old.SupportInputBuilder().build_geometry_zone(data,'Z')
plans={cfg.support_id:support.evaluate_single_support(cfg,
    [('steel',4000 if cfg.support_id=='S0' else 5000),('jack',600),
     ('steel',5000 if cfg.support_id=='S0' else 4000)]) for cfg in zone.configs}
assert all(plan.valid for plan in plans.values()),[p.reason for p in plans.values()]
units=[support.assemble_support_unit_candidates(unit.unit_id,{m:[plans[m]] for m in unit.member_ids},
    require_shared_layout=False,common_regions=zone.adjacency_contract.common_regions)[0] for unit in zone.units]
result=support.make_global_solution([p for u in units for p in u.plans],unit_candidates=units)
old.complete_common_result(result,units)
assert result.valid and result.min_jack_distance==1000
view=old.support_comparison_view('Z',result)
assert not view.evidence_issues
item=old.ProjectResultModel.serialize_result_item('Z',{'type':'support','result':result,'visible':True})
case={'name':'engineering-valid-v1','input':data.to_case_data(),'result_item':item,
      'saved_status':view.saved_status.value,'minimum':result.min_jack_distance}
path=Path('tests/fixtures/support_projected_spacing_v1_results.json')
cases=json.loads(path.read_text(encoding='utf-8'))
assert not any(c['name']==case['name'] for c in cases)
cases.append(case)
path.write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')
print('Added legal v1 snapshot from',support.__file__)
