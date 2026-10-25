import copy
from dataclasses import replace
import unittest

from bracing_optimizer.application.engineering_input_editing import EngineeringEditRequest, EngineeringInputEditing, StaleEngineeringEdit
from bracing_optimizer.application.elevation_validation import require_valid_project
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, WalerInputBuilder
from tests.test_engineering_input_change_impact import project


class ProjectElevationConnectionTests(unittest.TestCase):
    def setUp(self):
        self.data = project()

    def edit_height(self, table, index, value):
        row = copy.deepcopy(self.data.rows(table)[index])
        field = {'walers':'WalerID', 'struts':'StrutID', 'braces':'BraceID'}[table]
        return EngineeringEditRequest(table, index, row, row, value,
                                     self.data.member_elevations[table].get(row[field]))

    def test_exact_one_mm_and_fixed_refs_block_the_whole_project(self):
        self.data.member_elevations['struts']['S1'] = 1
        report = ProjectDataValidator().validate(self.data)
        self.assertTrue(any('中心高程不同' in issue.message for issue in report.errors))
        self.assertEqual(self.data.struts[0]['FromWaler'], 'W1')
        for build in (lambda: SupportInputBuilder().build_one(self.data, 'S2'),
                      lambda: SupportInputBuilder().build_all(self.data),
                      lambda: SupportInputBuilder().build_zone(self.data, 'Z1'),
                      lambda: WalerInputBuilder.build_all(self.data)):
            with self.assertRaises(ValueError):
                build()

    def test_loaded_missing_is_not_zero_and_unrelated_missing_blocks_public_not_editing(self):
        del self.data.member_elevations['walers']['W3']
        with self.assertRaises(ValueError):
            require_valid_project(self.data)
        request = self.edit_height('struts', 0, 1)
        plan = EngineeringInputEditing().plan(self.data, request)
        self.assertEqual(plan.affected_supports, ('S1',))
        self.assertEqual(plan.affected_walers, ('W1', 'W2'))
        self.assertNotIn('W3', plan.project_data.member_elevations['walers'])

    def test_isolated_numeric_height_change_has_no_layout_effect(self):
        plan = EngineeringInputEditing().plan(self.data, self.edit_height('walers', 2, -9000))
        self.assertTrue(plan.changed)
        self.assertFalse(plan.affected_supports or plan.affected_walers)
        self.assertEqual(self.data.member_elevations['walers']['W3'], 0)

    def test_stale_height_is_atomic(self):
        request = self.edit_height('struts', 0, 1000)
        self.data.member_elevations['struts']['S1'] = 5
        before = copy.deepcopy(self.data.__dict__)
        with self.assertRaises(StaleEngineeringEdit):
            EngineeringInputEditing().plan(self.data, request)
        self.assertEqual(self.data.__dict__, before)

    def test_changed_plane_duplicate_preserves_ids_and_blocks_without_merging(self):
        self.data.struts[1].update({key:self.data.struts[0][key] for key in ('StartX','StartY','EndX','EndY')})
        self.data.member_elevations['struts']['S2'] = 1000
        plan = EngineeringInputEditing().plan(self.data, self.edit_height('struts', 1, 0))
        self.assertEqual([row['StrutID'] for row in plan.project_data.struts], ['S1','S2','S3'])
        self.assertEqual(plan.affected_supports, ('S1','S2'))
        self.assertTrue(any('同高程重複' in issue.message for issue in ProjectDataValidator().validate(plan.project_data).errors))

    def test_legacy_auxiliary_values_pass_unchanged_when_formal_members_qualify(self):
        self.data.struts[0].update(BeamPositions='0,4000', FromBraceToWalerEndLen=600)
        before = self.data.to_case_data()
        require_valid_project(self.data)
        config = SupportInputBuilder().build_one(self.data, 'S1')
        self.assertEqual(config.waler_centers, [0,4000])
        self.assertIn(1600, WalerInputBuilder.build_all(self.data)['W1'].forbidden_points)
        self.assertEqual(self.data.to_case_data(), before)
        self.assertIsNone(self.data.engineering_constraint_sources)

    def test_non_strict_private_waler_projection_withdraws_both_ends_of_invalid_brace(self):
        self.data.replace_table('braces', [{'BraceID':'B1','FromWaler':'W1','ToWaler':'W2',
            'StartX':1000,'StartY':0,'EndX':8000,'EndY':10000}])
        self.data.member_elevations['braces']['B1'] = 0
        first = WalerInputBuilder._build_prepared(self.data)
        self.assertIn(8000, first['W2'].forbidden_points)
        self.data.member_elevations['walers']['W1'] = 1
        after = WalerInputBuilder._build_prepared(self.data)
        self.assertNotIn(8000, after['W2'].forbidden_points)

    def test_invalid_persisted_height_types_are_issues_not_crashes(self):
        for value in (True, 0., '0'):
            self.data.member_elevations['struts']['S1'] = value
            self.assertFalse(ProjectDataValidator().validate(self.data).valid)

    def test_mixed_plane_zoning_is_allowed_when_each_own_waler_pair_qualifies(self):
        self.data.walers.extend(dict(row,WalerID={'W1':'W4','W2':'W5'}[row['WalerID']]) for row in self.data.walers[:2])
        self.data.member_elevations['walers'].update(W4=-1000,W5=-1000)
        self.data.struts[1].update(FromWaler='W4',ToWaler='W5')
        self.data.member_elevations['struts']['S2']=-1000
        require_valid_project(self.data)
        self.assertEqual(len(SupportInputBuilder().build_zone(self.data,'Z1').configs),3)
        self.data.struts[0]['SharedLayoutGroup']=self.data.struts[1]['SharedLayoutGroup']='G'
        self.assertTrue(any('必須同高程' in issue.message for issue in ProjectDataValidator().validate(self.data).errors))

    def test_upper_rc_waler_brace_and_lower_steel_waler_support_keep_their_own_planes(self):
        from tests.elevation_fixtures import same_plane_project
        model=same_plane_project(walers=[{'WalerID':identifier,'StartX':x,'EndX':x,
            'StartY':-1000,'EndY':3000,'material_spec':material} for identifier,x,material in
            (('U1',0,'RC'),('U2',10000,'RC'),('L1',0,'H400'),('L2',10000,'H400'))],
            struts=[{'StrutID':'S','StartX':0,'StartY':1000,'EndX':10000,'EndY':1000,
                     'FromWaler':'L1','ToWaler':'L2','Zoning':'Z'}],
            braces=[{'BraceID':'B','StartX':0,'StartY':0,'EndX':10000,'EndY':2000,
                     'FromWaler':'U1','ToWaler':'U2'}])
        model.member_elevations['walers'].update(L1=-1000,L2=-1000)
        model.member_elevations['struts']['S']=-1000
        require_valid_project(model)
        prepared=WalerInputBuilder.build_all(model)
        self.assertEqual(prepared['U1'].forbidden_points,(1000,))
        self.assertEqual(prepared['U2'].forbidden_points,(3000,))
        self.assertEqual(prepared['L1'].forbidden_points,(2000,))
        self.assertEqual(prepared['L2'].forbidden_points,(2000,))
        self.assertEqual(len(model.walers),4)
        model.member_elevations['braces']['B']=-1000
        self.assertFalse(ProjectDataValidator().validate(model).valid)
        self.assertEqual(model.braces[0]['FromWaler'],'U1')
        prepared=WalerInputBuilder._build_prepared(model)
        self.assertEqual(prepared['U1'].forbidden_points,())
        self.assertEqual(prepared['U2'].forbidden_points,())
        self.assertEqual(prepared['L1'].forbidden_points,(2000,))
