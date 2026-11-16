import copy
from dataclasses import replace
import hashlib
import unittest
from unittest.mock import patch

from bracing_optimizer.application.design_conversion import build_project_conversion, conversion_report
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
from bracing_optimizer.application.support_design_editing import SupportDesignEditing, SupportDesignEditRequest, support_design_baseline
from bracing_optimizer.domain.member_design import MemberAssignment, MemberDesignZone, MemberForm, ZoneForms, resolve_member_design, assign_member_zone
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectSerializer
from tests.test_schema3_project_loading import FIXTURES, fixture


def explicitly_preserve_members(draft):
    """Test-only user decisions: add a separate zone where candidate facts conflict."""
    settings = draft.settings
    for index, member in enumerate(draft.members):
        current = resolve_member_design(settings, member.role, member.member_id)
        if member.role == 'beam' or not (member.material_spec and member.material_spec != current.material_spec
                                        or member.elevation_mm is not None and member.elevation_mm != current.elevation_mm):
            continue
        form = next((f for f in settings.forms if (f.role, f.material_spec) == (member.role, member.material_spec)), None)
        if form is None:
            form = MemberForm(f'preserve-form-{index}', member.role, member.material_spec)
            settings = replace(settings, forms=(*settings.forms, form))
        zone = MemberDesignZone(f'preserve-zone-{index}', f'明確整理 {index}', member.elevation_mm,
                                ZoneForms(**{member.role: form.id}))
        settings = replace(settings, zones=(*settings.zones, zone))
        settings = assign_member_zone(settings, member.role, member.member_id, zone.id)
    return settings


class DesignConversionTests(unittest.TestCase):
    def test_paused_review_is_independently_staged_and_both_modes_commit_once(self):
        from tests import test_dxf_constraint_sources as fixtures
        from dxf_import.design_conversion import build_review_conversion
        fixture_case = fixtures.DxfConstraintSourcePortTests()
        fixture_case.setUp()
        self.addCleanup(fixture_case.doCleanups)
        state = fixture_case.session.serialize_review_state()
        data, results = ProjectDataModel(), ProjectResultModel()
        paused = build_review_conversion(state, data.material_specs)
        draft = build_project_conversion(data, results, paused_review=paused)
        review_settings = explicitly_preserve_members(paused)
        review_report = conversion_report(paused.members, review_settings)
        before = copy.deepcopy(state)
        request = SupportDesignEditRequest(draft.baseline, draft.settings, conversion=draft, current_review_state=state)
        with self.assertRaisesRegex(ValueError, '獨立整理'):
            SupportDesignEditing().prepare(data, results, request)
        request = replace(request, paused_review_settings=review_settings, paused_review_acknowledged=review_report.differences)
        prepared = SupportDesignEditing().prepare(data, results, request)
        self.assertTrue(prepared.update_dxf_state)
        self.assertEqual(prepared.dxf_import_state['support_design_settings'], review_settings.to_data())
        self.assertTrue(prepared.project_data.uses_member_design)
        self.assertFalse(prepared.project_data.support_design_settings.zones)
        self.assertEqual(state, before)
        payload = ProjectService().build_project_payload(BuildProjectPayloadRequest('paused', prepared.project_data,
            prepared.project_results, DxfWorkflowStatus.REVIEW, prepared.dxf_import_state, None))
        ProjectSerializer.validate_elevations(payload)
        corrupt = {**state, 'revision': 'changed'}
        with self.assertRaisesRegex(ValueError, '已變更'):
            SupportDesignEditing().prepare(data, results, replace(request, current_review_state=corrupt))
        self.assertIsNone(data.support_design_settings)

    def test_stale_conversion_and_failed_staging_never_adopt_any_page(self):
        data = ProjectDataModel(struts=[{'StrutID': 'S1', 'Zoning': 'A'}])
        results = ProjectResultModel()
        draft = build_project_conversion(data, results)
        request = SupportDesignEditRequest(draft.baseline, draft.settings, conversion=draft)
        before = support_design_baseline(data, results)
        with patch('bracing_optimizer.application.member_design_projection.apply_design_projection', side_effect=ValueError('conversion stage failed')):
            with self.assertRaisesRegex(ValueError, 'conversion stage failed'):
                SupportDesignEditing().prepare(data, results, request)
        self.assertEqual(support_design_baseline(data, results), before)
        data.struts[0]['StartX'] = 123
        with self.assertRaisesRegex(ValueError, '已變更'):
            SupportDesignEditing().prepare(data, results, request)

    def test_mixed_material_and_height_are_not_represented_or_split_automatically(self):
        data = ProjectDataModel(struts=[{'StrutID': 'S1', 'Zoning': 'A', 'material_spec': '甲'},
                                        {'StrutID': 'S2', 'Zoning': 'A', 'material_spec': '乙'}],
            material_specs=[{'Usage': '支撐', 'Spec': spec} for spec in ('甲', '乙')],
            member_elevations={'format_version': 1, 'walers': {}, 'struts': {'S1': 1000, 'S2': 2000}, 'braces': {}})
        results = ProjectResultModel()
        before = support_design_baseline(data, results)
        draft = build_project_conversion(data, results)
        self.assertEqual(len(draft.settings.zones), 1)
        self.assertIsNone(draft.settings.zones[0].form_ids.strut)
        self.assertIsNone(draft.settings.zones[0].elevation_mm)
        self.assertEqual({f.material_spec for f in draft.settings.forms}, {'甲', '乙'})
        self.assertTrue(conversion_report(draft.members, draft.settings).unresolved)
        with self.assertRaisesRegex(ValueError, '待處理'):
            SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(before, draft.settings, conversion=draft))
        settings = explicitly_preserve_members(draft)
        report = conversion_report(draft.members, settings)
        self.assertFalse(report.unresolved)
        with self.assertRaisesRegex(ValueError, '確認'):
            SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(before, settings, conversion=draft))
        outcome = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(before, settings, conversion=draft,
                                                         acknowledged_differences=report.differences))
        self.assertTrue(outcome.project_data.uses_member_design)
        self.assertEqual([r['material_spec'] for r in outcome.project_data.struts], ['甲', '乙'])
        self.assertEqual(outcome.project_data.member_elevations['struts'], {'S1': 1000, 'S2': 2000})
        self.assertEqual(support_design_baseline(data, results), before)

    def test_missing_height_and_unsourced_scalar_stay_missing_and_do_not_make_auxiliaries(self):
        data = ProjectDataModel(struts=[{'StrutID': 'S1', 'Zoning': 'A', 'material_spec': 'H400x400',
                                        'BeamPositions': '0,2000', 'FromBraceToWalerEndLen': 500}])
        results = ProjectResultModel()
        draft = build_project_conversion(data, results)
        self.assertIsNone(draft.settings.zones[0].elevation_mm)
        report = conversion_report(draft.members, draft.settings)
        self.assertFalse(report.unresolved)
        self.assertTrue(report.incomplete)
        prepared = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(draft.baseline, draft.settings,
            conversion=draft, acknowledged_differences=report.differences))
        self.assertEqual(prepared.project_data.member_elevations['struts'], {})
        self.assertEqual(prepared.project_data.struts[0]['BeamPositions'], '0,2000')
        self.assertEqual(prepared.project_data.struts[0]['FromBraceToWalerEndLen'], 500)
        self.assertFalse(prepared.project_data.auxiliary_design_members.members)
        self.assertIsNone(prepared.project_data.engineering_constraint_sources)

    def test_original_schema3_files_and_every_historical_layout_survive_explicit_conversion(self):
        service = ProjectService()
        original_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in FIXTURES.iterdir() if p.is_file()}
        for name in ('results', 'conflicts', 'y05', 'y29'):
            with self.subTest(name=name):
                payload = ProjectSerializer.prepare_for_load(fixture(name))
                loaded = service.hydrate_project(payload)
                data, results = loaded.project_data, loaded.project_results
                before = copy.deepcopy(results.enable_history().to_data())
                draft = build_project_conversion(data, results)
                settings = explicitly_preserve_members(draft)
                report = conversion_report(draft.members, settings)
                with patch('bracing_optimizer.algorithms.support.evaluate_single_support', side_effect=AssertionError('conversion evaluated')):
                    prepared = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(draft.baseline, settings,
                        conversion=draft, acknowledged_differences=report.differences))
                    saved = service.build_project_payload(BuildProjectPayloadRequest('converted', prepared.project_data,
                        prepared.project_results, DxfWorkflowStatus.NONE, None, None))
                    ProjectSerializer.validate(saved)
                    restored = service.hydrate_project(saved)
                after = restored.project_results.enable_history().to_data()
                self.assertEqual(after['plan_records'], before['plan_records'])
                self.assertEqual(after['batches'], before['batches'])
                self.assertEqual(after['selected_plan_ids'], before['selected_plan_ids'])
                self.assertEqual(restored.project_results.last_calculated_time, results.last_calculated_time)
                self.assertFalse(restored.project_data.auxiliary_design_members.members)
        self.assertEqual({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in FIXTURES.iterdir() if p.is_file()}, original_hashes)
