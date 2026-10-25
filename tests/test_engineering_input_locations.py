"""Locations supplement original verdicts; they do not create validation rules."""
import copy
import unittest

from bracing_optimizer.application.engineering_draft import parse_engineering_draft
from bracing_optimizer.application.project_validation import ProjectDataValidator, ValidationIssue
from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.input_problems import project_problems, issue_locations
from bracing_optimizer.application.input_issue_locations import InputIssueLocation
from tests.test_engineering_input_change_impact import project
from tests.test_project_validation_rules import direction_project


class EngineeringInputLocationsTests(unittest.TestCase):
    def parse(self, **changes):
        data = project()
        baseline = copy.deepcopy(data.struts[0])
        before = copy.deepcopy(data.__dict__)
        result = parse_engineering_draft(data, 'struts', baseline, {**baseline, **changes}, '0')
        self.assertEqual(data.__dict__, before)
        self.assertEqual(result.errors, tuple(issue.message for issue in result.issues))
        self.assertTrue(all(type(message) is str for message in result.errors))
        return result

    def test_legacy_constructor_equality_and_unknown_slot_fallback(self):
        issue = ValidationIssue('error', 'struts', 1, 'legacy', 'RequiredJoints')
        self.assertEqual(issue_locations(issue), (InputIssueLocation('RequiredJoints', 'struts', 1),))
        self.assertEqual(issue, ValidationIssue('error', 'struts', 1, 'legacy', 'RequiredJoints',
                                               (InputIssueLocation('RequiredJoints', slot=2),)))
        self.assertEqual(issue_locations(ValidationIssue('warning', 'walers', 1, 'unknown')),
                         (InputIssueLocation('', 'walers', 1),))

    def test_multiple_draft_errors_keep_original_text_and_original_slot(self):
        slots = [{'position': None, 'jack_side': 'any'},
                 {'position': 'bad', 'jack_side': 'any'},
                 {'position': None, 'jack_side': 'any'}]
        parsed = self.parse(StartX='abc', RequiredJoints=slots)
        self.assertEqual(parsed.errors, ('StartX必須是有限數字。', '斷點 2 請輸入單一正整數 mm。'))
        self.assertEqual(parsed.issues[0].locations[0].field, 'StartX')
        self.assertEqual(parsed.issues[1].locations[0].slot, 1)
        self.assertEqual(parsed.issues[1].locations[0].subfield, 'position')

    def test_zero_length_and_position_bounds_have_distinct_locations(self):
        parsed = self.parse(EndY=0)
        zero = next(issue for issue in parsed.issues if issue.message == '構件長度必須大於 0。')
        self.assertEqual({loc.field for loc in zero.locations}, {'StartX', 'StartY', 'EndX', 'EndY'})
        parsed = self.parse(ColumnPositions='12000', BeamPositions='-1')
        self.assertEqual([issue.locations[0].field for issue in parsed.issues], ['ColumnPositions', 'BeamPositions'])

    def test_from_equals_to_has_both_locations_in_draft_and_formal(self):
        parsed = self.parse(ToWaler='W1')
        issue = next(issue for issue in parsed.issues if issue.message == '起點圍令與終點圍令不可相同。')
        self.assertEqual([loc.field for loc in issue.locations], ['FromWaler', 'ToWaler'])
        data = project()
        data.struts[0]['ToWaler'] = 'W1'
        report = ProjectDataValidator().validate(data)
        issue = next(i for i in report.errors if '不可相同' in i.message)
        self.assertEqual({loc.field for loc in issue.locations}, {'FromWaler', 'ToWaler'})

    def test_formal_numeric_and_endpoint_locations(self):
        data = project()
        data.struts[0]['StartX'] = 'bad'
        issue = next(i for i in ProjectDataValidator().validate(data).errors if i.message == 'StartX 必須是數字')
        self.assertEqual(issue.locations, (InputIssueLocation('StartX', 'struts', 1),))
        data.struts[0].update(StartX=1000, StartY=1500)
        issue = next(i for i in ProjectDataValidator().validate(data).errors if '起點未落' in i.message)
        self.assertEqual({loc.field for loc in issue.locations}, {'FromWaler', 'StartX', 'StartY'})

    def test_direction_keeps_unsorted_original_slot_and_target_summary(self):
        data = direction_project(targets=(2,), joints=((7000, 'any'), (None, 'any'), (2000, 'inside')))
        issues = [i for i in ProjectDataValidator().validate(data).errors if i.field == 'RequiredJoints']
        self.assertEqual(len(issues), 1)
        self.assertEqual([loc.slot for loc in issues[0].locations if loc.field == 'RequiredJoints'], [2, 2])
        self.assertIn('TargetJackRegions', [loc.field for loc in issues[0].locations])

    def test_partner_contract_locations_include_both_rows_and_local_apply_allows_it(self):
        data = project()
        data.struts[0]['SharedLayoutGroup'] = data.struts[1]['SharedLayoutGroup'] = 'G1'
        old = copy.deepcopy(data.struts[0])
        parsed = parse_engineering_draft(data, 'struts', old, {**old, 'TargetJackRegions': [1]}, '0')
        self.assertTrue(parsed.valid)
        data.struts[0] = parsed.row
        issue = next(i for i in ProjectDataValidator().validate(data).errors if '必須完全相同' in i.message)
        self.assertEqual({loc.row_index for loc in issue.locations}, {1, 2})
        self.assertEqual({loc.field for loc in issue.locations}, {'JackCount', 'TargetJackRegions'})

    def test_readiness_preserves_operations_scope_and_never_changes_inputs(self):
        from bracing_optimizer.application.project_solver_readiness import CalculationOperation as Op
        data = project()
        data.struts[0]['TargetJackRegions'] = [99]
        before = copy.deepcopy(data.__dict__)
        report = check_project(data)
        problems = project_problems(report)
        target = next(p for p in problems if p.issue.field == 'TargetJackRegions')
        original = next(item for item in report.preparation if item.issue is target.issue)
        self.assertEqual(target.operations, original.operations)
        self.assertEqual(target.scope_label, original.scope_label)
        self.assertEqual(target.member_ids, original.member_ids)
        self.assertTrue(report.can_execute(Op.SINGLE_WALER, 'W1'))
        self.assertFalse(report.can_execute(Op.SUPPORT_ZONE, 'Z1'))
        self.assertEqual(target.locations[0].slot, 0)
        self.assertEqual(data.__dict__, before)


if __name__ == '__main__':
    unittest.main()
