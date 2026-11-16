from tests.elevation_fixtures import same_plane_project
import copy
import dataclasses
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
from bracing_optimizer.application.optimize_waler import OptimizeWaler, OptimizeWalerRequest
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder
from bracing_optimizer.domain.support_required_joints import RequiredJointSetting
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from tests import test_optimize_support_zone as support_fixture
from tests.support_comparison_fixtures import zone_from_configs
from tests.test_engineering_input_change_impact import project


class EngineeringRenameCacheTests(unittest.TestCase):
    def test_waler_and_required_joint_keys_miss_after_rename_without_rekey(self):
        data = project()
        item = WalerInputBuilder.build_all(data)['W1']
        use_case = OptimizeWaler()
        targets = MaterialRatioTargets.normalized(50, 50, 0)
        old = use_case.build_cache_key(OptimizeWalerRequest(item, targets))
        new = use_case.build_cache_key(OptimizeWalerRequest(dataclasses.replace(item, waler_id='W1A'), targets))
        self.assertNotEqual(old, new)
        cache = {old: object()}
        self.assertNotIn(new, cache)
        self.assertEqual(list(cache), [old])
        config = support_fixture.OptimizeSupportZoneTests.request().input.configs[0]
        config.required_joints = (RequiredJointSetting(4000, 'any'), RequiredJointSetting(), RequiredJointSetting())
        renamed = copy.deepcopy(config)
        renamed.support_id = 'S1A'
        policy = dict(max_length_combinations=5, beam_width=5, max_layouts_per_combo=5)
        self.assertNotEqual(support.build_support_candidate_cache_key(config, **policy),
                            support.build_support_candidate_cache_key(renamed, **policy))

    def test_ordinary_support_cache_hit_clones_current_id_without_mutating_entry(self):
        request = support_fixture.OptimizeSupportZoneTests.request()
        config = request.input.configs[0]
        plan = support.SupportPlan(support_id='S1', pieces=[('steel', 4000), ('jack', 600), ('steel', 6000)],
                                   joints=[4000], gap=0, jack_placements=(support.JackPlacement(1, 4300, 2),),
                                   score=10, valid=True, material_spec=config.material_spec)
        cache = {}
        first_use_case = OptimizeSupportZone(cache)
        def assemble_solution(**kwargs):
            units = [group[0] for group in kwargs['candidates_by_support']]
            value = support.GlobalSolution([p for unit in units for p in unit.plans], 10, True)
            value._adjacency_units = units
            return value
        with (patch('bracing_optimizer.application.optimize_support_zone.support.generate_single_support_candidates', return_value=[plan]) as generate,
              patch('bracing_optimizer.application.optimize_support_zone.support.build_global_solution', side_effect=assemble_solution)):
            first = first_use_case.execute(request)
            first_use_case.adopt_candidate_cache_updates(first)
            before = copy.deepcopy(cache)
            renamed = copy.deepcopy(config)
            renamed.support_id = 'S1A'
            renamed_request = dataclasses.replace(request, input=zone_from_configs((renamed,)))
            second = first_use_case.execute(renamed_request)
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(second.solution.plans[0].support_id, 'S1A')
        self.assertEqual(second.solution.plans[0].material_spec, renamed.material_spec)
        self.assertEqual(cache, before)
        self.assertEqual(second.candidate_cache_updates, {})


if __name__ == '__main__':
    unittest.main()
