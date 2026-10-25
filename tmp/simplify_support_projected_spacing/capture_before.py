"""Run once against the isolated, unmodified producer snapshot."""
import contextlib
import hashlib
import io
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / 'before'
sys.path.insert(0, str(SNAPSHOT))
from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.support_comparison import complete_common_result, support_comparison_view
from bracing_optimizer.domain.support_required_joints import EMPTY_REQUIRED_JOINTS, RequiredJointSetting


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def capture_local():
    cases = []
    for count in (1, 2):
        for shared in (False, True):
            for required in (False, True):
                length = 10680 if count == 1 else 12280
                settings = (RequiredJointSetting(5000, 'outside'), RequiredJointSetting(6600 if count == 1 else 8200, 'inside'), RequiredJointSetting(None, 'any')) if required else EMPTY_REQUIRED_JOINTS
                cfg = support.SupportConfig('A', length, [], [], jack_count=count,
                    target_jack_regions=(1,) * count, steel_lengths=[1000, 2000, 4000, 5000],
                    required_joints=settings, shared_layout_group='G' if shared else '')
                if shared:
                    partner = replace(cfg, support_id='B', total_length=length+4)
                    cfg.required_joint_contexts = (replace(cfg), partner)
                with contextlib.redirect_stdout(io.StringIO()):
                    plans = support.generate_single_support_candidates(cfg)
                assert plans, (count, shared, required)
                key = support.build_support_candidate_cache_key(cfg, max_length_combinations=100,
                    final_candidate_count=100, beam_width=50, max_layouts_per_combo=20)
                values = json.loads(json.dumps([asdict(plan) for plan in plans]))
                cases.append({'name':f'count{count}-shared{int(shared)}-required{int(required)}',
                    'config':asdict(cfg), 'cache_key_repr':repr(key), 'candidates':values,
                    'candidate_digest':digest(values), 'count':len(plans)})
                print(cases[-1]['name'], len(plans), flush=True)
    return cases


def capture_v1():
    cases = []
    shapes = [('same-region', ['', ''], [4000, 5000]),
              ('different-regions', ['', ''], [4000, 5000]),
              ('shared-minimum-ties', ['G1', 'G1', 'G2', 'G2'], [4000, 4000, 5000, 5000]),
              ('single-unit', [''], [4000]), ('zero-jacks', ['', ''], [None, 4000])]
    for name, groups, first_steels in shapes:
        rows = [{'StrutID':f'S{i}', 'Zoning':'Z', 'StartX':0, 'StartY':i*1000,
                 'EndX':10000, 'EndY':i*1000, 'SharedLayoutGroup':g, 'JackCount':1,
                 'TargetJackRegions':[1], 'ColumnPositions':'4500' if name=='different-regions' else ''}
                for i,g in enumerate(groups)]
        project = ProjectDataModel(struts=rows)
        zone = SupportInputBuilder().build_geometry_zone(project, 'Z')
        by_id = {}
        for cfg in zone.configs:
            first = first_steels[int(cfg.support_id[1:])]
            pieces = [('steel',4000),('steel',5000)] if first is None else [('steel',first),('jack',600),('steel',9000-first)]
            by_id[cfg.support_id] = support.evaluate_single_support(cfg, pieces)
        units = [support.assemble_support_unit_candidates(unit.unit_id,
                    {member:[by_id[member]] for member in unit.member_ids},
                    require_shared_layout=unit.require_shared_layout,
                    common_regions=zone.adjacency_contract.common_regions)[0] for unit in zone.units]
        plans = [plan for unit in units for plan in unit.plans]
        result = support.make_global_solution(plans, unit_candidates=units)
        complete_common_result(result, units)
        view = support_comparison_view('Z', result)
        assert not view.evidence_issues, view
        item = ProjectResultModel.serialize_result_item('Z', {'type':'support', 'result':result, 'visible':True})
        restored = ProjectResultModel.deserialize_result_item(item)['result']
        assert restored.search_diagnostics == result.search_diagnostics
        cases.append({'name':name, 'input':project.to_case_data(), 'result_item':item,
                      'saved_status':view.saved_status.value, 'minimum':result.min_jack_distance})
        print('v1', name, view.saved_status.value, result.min_jack_distance, flush=True)
    return cases


if __name__ == '__main__':
    assert 'before' in str(Path(support.__file__).resolve())
    local = capture_local()
    v1 = capture_v1()
    (HERE/'local_before.json').write_text(json.dumps(local, ensure_ascii=False, indent=2), encoding='utf-8')
    (HERE/'v1_before.json').write_text(json.dumps(v1, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Captured with unchanged snapshot producer', support.__file__, flush=True)
