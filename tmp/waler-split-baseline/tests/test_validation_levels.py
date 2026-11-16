"""Editing owns member consistency; project readiness owns operation scope."""
import copy
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.engineering_draft import parse_engineering_draft
from bracing_optimizer.application.project_validation import ProjectDataValidator
from tests.test_engineering_input_change_impact import project
from tests import test_engineering_member_draft_transactions as draft_fixture
from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.project_solver_readiness import CalculationOperation as Op


class OwnMemberValidationTests(unittest.TestCase):
    def parse(self, **changes):
        data = project()
        old = copy.deepcopy(data.struts[0])
        return parse_engineering_draft(data, 'struts', old, {**old, **changes}, '0')

    def test_all_three_member_types_reject_zero_length(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        for table, identifier in [('walers', 'WalerID'), ('struts', 'StrutID'), ('braces', 'BraceID')]:
            with self.subTest(table=table):
                data = ProjectDataModel(**{table: [{identifier: 'A', 'StartX': 0, 'StartY': 0,
                                                   'EndX': 0, 'EndY': 0}]})
                old = data.rows(table)[0]
                parsed = parse_engineering_draft(data, table, old, {**old, 'Remark': 'changed'}, '')
                self.assertFalse(parsed.valid)
                self.assertTrue(any('長度' in error for error in parsed.errors))

    def test_column_and_beam_bounds_use_same_final_geometry(self):
        for field in ('ColumnPositions', 'BeamPositions'):
            for position, valid in [('-1', False), ('0', True), ('0.5', True),
                                    ('10000', True), ('10001', False)]:
                with self.subTest(field=field, position=position):
                    self.assertEqual(self.parse(**{field: position}).valid, valid)
            self.assertTrue(self.parse(EndY=8000, **{field: '7000'}).valid)
            self.assertFalse(self.parse(EndY=8000, **{field: '9000'}).valid)
        self.assertTrue(self.parse(ColumnPositions='3000,3000').valid)

    def test_unknown_length_never_uses_old_length(self):
        parsed = self.parse(StartX='bad', ColumnPositions='-1,12000')
        self.assertEqual(len(parsed.errors), 2, parsed.errors)
        self.assertTrue(any('負數' in error for error in parsed.errors))
        self.assertFalse(any('12000' in error for error in parsed.errors))

    def test_formal_data_from_other_entry_is_rechecked(self):
        data = project()
        for field in ('ColumnPositions', 'BeamPositions'):
            data.struts[0][field] = '12000'
        report = ProjectDataValidator().validate(data)
        self.assertFalse(report.valid)
        self.assertEqual(sum('12000' in issue.message for issue in report.errors), 2)


class DraftValidityAndModificationTests(unittest.TestCase):
    def setUp(self):
        fixture = draft_fixture.MemberDraftTransactionTests()
        fixture.setUp()
        self.app = fixture.app
        self.snapshot = fixture.snapshot

    def test_existing_invalid_values_are_not_pending_modifications(self):
        a = self.app
        a.struts[0]['ColumnPositions'] = '12000'
        a._member_draft = a._new_member_draft('struts', 0)
        a._ask_member_draft_action = Mock(side_effect=AssertionError('unexpected draft guard'))
        before = self.snapshot()
        self.assertFalse(a._member_draft_modified())

        self.assertTrue(a._resolve_pending_engineering_draft())
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(before, self.snapshot())
        self.assertFalse(ProjectDataValidator().validate(a.project_data).valid)

    def test_editing_remark_requires_fixing_known_own_error_then_cancel_can_leave(self):
        a = self.app
        a.struts[0]['ColumnPositions'] = '12000'
        a._member_draft = a._new_member_draft('struts', 0)
        before = self.snapshot()
        # Strut's existing descriptive input is an association, not Remark.
        a._member_draft.values['AssociatedColumnIDs'] = 'changed'
        self.assertFalse(a._apply_engineering_draft())
        self.assertTrue(a._member_draft_modified())
        self.assertEqual(before, self.snapshot())
        a._cancel_engineering_draft()
        self.assertFalse(a._member_draft_modified())
        a._member_draft.values.update(AssociatedColumnIDs='changed', ColumnPositions='7000')
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]['ColumnPositions'], '7000')

    def test_invalid_joint_text_changes_remain_pending(self):
        a = self.app
        a._member_draft.values['RequiredJoints'][0]['position'] = 'bad'
        self.assertTrue(a._member_draft_modified())
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a._member_draft.values['RequiredJoints'][0]['position'], 'bad')

    def test_unchanged_numeric_and_tk_slot_representations_are_noop(self):
        a = self.app
        a.struts[0]['ColumnPositions'] = '12000'
        a.struts[0]['RequiredJoints'][0] = {'position': 4500, 'jack_side': 'any'}
        a._member_draft = a._new_member_draft('struts', 0)
        a._member_draft.values['StartX'] = '1000.0'
        a._member_draft.values['RequiredJoints'] = [
            {'position': '4500', 'jack_side': 'any'},
            {'position': '', 'jack_side': 'any'}, {'position': '', 'jack_side': 'any'}]
        self.assertFalse(a._member_draft_modified())

    def test_equivalent_compound_inputs_stay_noop_despite_unrelated_old_error(self):
        a = self.app
        a.struts[0].update(ColumnPositions='12000', JackCount=2, TargetJackRegions=[2, 3])
        a.struts[0]['RequiredJoints'][0] = {'position': 4500, 'jack_side': 'any'}
        a._member_draft = a._new_member_draft('struts', 0)
        a._member_draft.values['TargetJackRegions'] = [3, 2]
        a._member_draft.values['RequiredJoints'][0]['position'] = '04500'
        self.assertFalse(a._member_draft_modified())
        before = self.snapshot()
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(before, self.snapshot())


class ProjectOperationScopeTests(unittest.TestCase):
    def test_support_preparation_does_not_block_walers_or_fixed_neighbor_targets(self):
        for changes in ({'TargetJackRegions': [99]}, {'material_spec': 'H350x350'}):
            with self.subTest(changes=changes):
                data = project()
                data.struts[0].update(changes)
                report = check_project(data)
                self.assertTrue(report.basic_valid, report.basic.errors)
                self.assertTrue(report.preparation)
                self.assertTrue(report.can_execute(Op.SINGLE_WALER, 'W1'))
                self.assertTrue(report.can_execute(Op.GLOBAL_WALER))
                self.assertFalse(report.can_execute(Op.SINGLE_SUPPORT, 'S1'))
                self.assertTrue(report.can_execute(Op.SINGLE_SUPPORT, 'S2'))
                self.assertFalse(report.can_execute(Op.SUPPORT_ZONE, 'Z1'))

    def test_missing_zoning_and_other_zone_direction_are_local_preparation(self):
        data = project()
        data.struts[0]['Zoning'] = ''
        self.assertFalse(check_project(data).can_execute(Op.SINGLE_SUPPORT, 'S1'))
        self.assertTrue(check_project(data).can_execute(Op.SUPPORT_ZONE, 'Z1'))
        data = project()
        data.struts[2]['Zoning'] = 'Z2'
        data.struts[0].update(StartY=10000, EndY=0, FromWaler='W2', ToWaler='W1')
        report = check_project(data)
        self.assertTrue(report.basic_valid)
        self.assertFalse(report.can_execute(Op.SUPPORT_ZONE, 'Z1'))
        self.assertFalse(report.can_execute(Op.SINGLE_SUPPORT, 'S2'))
        self.assertTrue(report.can_execute(Op.SUPPORT_ZONE, 'Z2'))
        self.assertTrue(report.can_execute(Op.SINGLE_WALER, 'W1'))

    def test_shared_length_and_projection_geometry_apply_to_whole_zone(self):
        data = project()
        for row in data.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        data.struts[0]['EndY'] = 10006
        report = check_project(data)
        self.assertTrue(report.basic_valid, report.basic.errors)
        self.assertFalse(report.can_execute(Op.SINGLE_SUPPORT, 'S3'))
        self.assertTrue(report.can_execute(Op.GLOBAL_WALER))
        from tests.test_project_validation_rules import support_project
        data = support_project()
        data.struts[1].update(StartX=20000, EndX=30000, StartY=0, EndY=0)
        report = check_project(data)
        self.assertTrue(report.basic_valid)
        self.assertFalse(report.can_execute(Op.SUPPORT_ZONE, 'Z1'))

    def test_waler_material_is_scoped_and_qty_zero_still_purchasable(self):
        data = project()
        data.walers[1]['material_spec'] = 'H350x350'
        report = check_project(data)
        self.assertTrue(report.basic_valid)
        self.assertTrue(report.can_execute(Op.SINGLE_WALER, 'W1'))
        self.assertFalse(report.can_execute(Op.SINGLE_WALER, 'W2'))
        self.assertFalse(report.can_execute(Op.GLOBAL_WALER))
        self.assertTrue(report.can_execute(Op.SUPPORT_ZONE, 'Z1'))
        data.inventory = [dict(Usage='圍令', Spec='H350x350', Length=6000, Qty=0)]
        self.assertTrue(check_project(data).can_execute(Op.GLOBAL_WALER))
        data.walers[1]['material_spec'] = 'RC'
        self.assertFalse(check_project(data).can_execute(Op.SINGLE_WALER, 'W2'))

    def test_any_basic_error_blocks_all_operations_before_preparation(self):
        changes = [{'FromWaler': 'missing'}, {'ColumnPositions': '12000'},
                   {'SharedLayoutGroup': 'alone'},
                   {'RequiredJoints': [{'position': 2000, 'jack_side': 'inside'},
                                       {'position': None, 'jack_side': 'any'},
                                       {'position': None, 'jack_side': 'any'}]}]
        for change in changes:
            with self.subTest(change=change):
                data = project()
                data.struts[0].update(change)
                with patch('bracing_optimizer.application.project_checks.ProjectSolverReadiness') as readiness:
                    report = check_project(data)
                readiness.assert_not_called()
                self.assertFalse(report.basic_valid)
                for operation, target in [(Op.SINGLE_WALER, 'W3'), (Op.GLOBAL_WALER, ''),
                                          (Op.SINGLE_SUPPORT, 'S3'), (Op.SUPPORT_ZONE, 'Z1')]:
                    self.assertFalse(report.can_execute(operation, target))

    def test_report_is_read_only_never_searches_and_requires_fresh_input(self):
        data = project()
        before = copy.deepcopy(data.__dict__)
        with patch('bracing_optimizer.application.optimize_support_zone.OptimizeSupportZone.execute') as search, \
             patch('bracing_optimizer.algorithms.support.preflight_required_joints') as arithmetic:
            self.assertEqual(check_project(data), check_project(data))
        search.assert_not_called()
        arithmetic.assert_not_called()
        self.assertEqual(data.__dict__, before)
        data.struts[0]['TargetJackRegions'] = [99]
        self.assertFalse(check_project(data).can_execute(Op.SINGLE_SUPPORT, 'S1'))
        data.struts[0]['TargetJackRegions'] = [2]
        self.assertTrue(check_project(data).can_execute(Op.SINGLE_SUPPORT, 'S1'))
        self.assertFalse(check_project(data).can_execute(Op.SINGLE_SUPPORT, 'missing'))
        from tests.elevation_fixtures import same_plane_project
        self.assertFalse(check_project(same_plane_project()).can_execute(Op.GLOBAL_WALER))
