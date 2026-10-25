"""Capture actual pre-common producer output; never import after changing producer."""
import contextlib
import copy
import io
import json
from dataclasses import asdict, replace, is_dataclass
from pathlib import Path

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
from tests.test_support_required_joints import settings, RequiredJointPersistenceTests
from tests.test_support_plural_workflows import payload

root = Path('tmp/revise_support_zoning_common_regions')
def json_value(value):
    if is_dataclass(value):
        return json_value(asdict(value))
    if isinstance(value,dict):
        return {str(key):json_value(item) for key,item in value.items()}
    if isinstance(value,(list,tuple)):
        return [json_value(item) for item in value]
    return value
cases = []
single = support.SupportConfig('S1',10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000])
dual = support.SupportConfig('S1',12280,[],[],jack_count=2,target_jack_regions=(1,1),steel_lengths=[2000,4000,5000])
configs = [single, dual,
    replace(single,required_joints=settings((5000,'outside'),(6600,'inside'))),
    replace(dual,required_joints=settings((5000,'outside'),(7600,'any'),(8200,'inside')))]
partner = replace(configs[2],support_id='S2',total_length=10684,required_joints=settings((6600,'inside')))
configs.append(replace(configs[2],shared_layout_group='G',required_joint_contexts=(configs[2],partner)))
for cfg in configs:
    diagnostics = {}
    with contextlib.redirect_stdout(io.StringIO()):
        plans=support.generate_single_support_candidates(cfg,diagnostics_out=diagnostics)
    assert plans, cfg
    cases.append({'config':asdict(cfg),'candidates':[asdict(plan) for plan in plans],'diagnostics':diagnostics})
    print('Captured',cfg.support_id,cfg.jack_count,len(plans),flush=True)
(root/'local_candidates.json').write_text(json.dumps(json_value(cases),ensure_ascii=False,indent=2),encoding='utf-8')
historical = {'ordinary_dual':payload(),'shared_dual':payload(shared=True),
              'required_invalid':RequiredJointPersistenceTests().payload(include_result=True),
              'no_result':RequiredJointPersistenceTests().payload()}
for name,data in historical.items():
    ProjectSerializer.validate_for_load(data)
    if data.get('result'):
        for item in data['result']['best_solution']['result_items']:
            if item.get('type')=='support':
                assert 'support_comparison_semantics' not in item['result'].get('search_diagnostics',{})
(root/'historical_projects.json').write_text(json.dumps(historical,ensure_ascii=False,indent=2),encoding='utf-8')
print('Captured real historical projects',len(historical))
