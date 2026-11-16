import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone,
)
from dxf_import.design_zones import ReviewDesignState, review_design_from_data
from dxf_import.importer import DXFImporter
from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from tests import test_dxf_constraint_sources as source_fixtures


class DxfMemberDesignTests(unittest.TestCase):
    def setUp(self):
        fixture = source_fixtures.DxfConstraintSourcePortTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.path = fixture.path
        self.session = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path,
                                         support_design_enabled=True, support_design_version=2)
        self.session.recognize({'WALE': 'waler', 'SUPPORT': 'strut', 'BEAM': 'beam'})

    def settings(self, elevation=-3500):
        entries = self.session.support_design_entries()
        return MemberDesignSettings(zones=(MemberDesignZone('A', 'A', elevation),),
            assignments=tuple(MemberAssignment(entry.role, entry.key, 'A') for entry in entries if entry.role != 'beam'),
            beam_settings=tuple(BeamDesignSetting(entry.key, elevation_mm=elevation) for entry in entries if entry.role == 'beam'))

    def commit(self, settings):
        return self.session.set_support_design_settings(settings, expected_revision=self.session.revision,
            source_fingerprint=self.session._current_source_fingerprint())

    def test_fresh_v2_has_normal_zero_settings_and_remains_editable(self):
        self.assertFalse(self.session.missing_elevations())
        self.assertTrue(self.session.member_elevations.records)
        self.assertTrue(all(record.value_mm == 0 for record in self.session.member_elevations.records.values()))
        self.assertTrue(all(form.material_spec == '' for form in self.session.support_design_state.settings.forms))
        self.assertTrue(self.session.support_design_entries())
        self.assertTrue(all(entry.eligible for entry in self.session.support_design_entries()),
                        [(entry.role, entry.member_id, entry.reason) for entry in self.session.support_design_entries()])
        before = self.session.revision
        self.assertTrue(self.commit(self.settings()).changed)
        self.assertEqual(self.session.revision, before + 1)
        self.assertFalse(self.session.missing_elevations())
        self.assertTrue(all(self.session.elevation(entry.role, entry.member_id).value_mm == -3500
                            for entry in self.session.support_design_entries()))
        self.assertTrue(all(member.from_waler and member.to_waler for member in self.session.result.struts))

    def test_failed_combined_recognition_and_noop_leave_complete_session_and_revision(self):
        settings = self.settings()
        before = copy.deepcopy(self.session.serialize_review_state())
        revision = self.session.revision
        with patch.object(self.session.importer, 'convert', side_effect=ValueError('combined stage failed')):
            with self.assertRaisesRegex(ValueError, 'combined stage failed'):
                self.commit(settings)
        self.assertEqual(self.session.serialize_review_state(), before)
        self.assertEqual(self.session.revision, revision)
        self.commit(settings)
        before = copy.deepcopy(self.session.serialize_review_state())
        revision = self.session.revision
        with patch.object(self.session.importer, 'convert', side_effect=AssertionError('no-op recognized')):
            self.assertFalse(self.commit(settings).changed)
        self.assertEqual(self.session.serialize_review_state(), before)
        self.assertEqual(self.session.revision, revision)

    def test_v2_codec_pause_resume_and_individual_commands_do_not_override_settings(self):
        settings = self.settings(0)
        self.commit(settings)
        state = self.session.serialize_review_state()
        self.assertEqual(review_design_from_data(state['support_design_settings']), ReviewDesignState(settings))
        resumed = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state,
                                   support_design_enabled=True, support_design_version=2, resume_review=True)
        resumed.recognize(self.session.layer_roles)
        self.assertEqual(resumed.support_design_state.settings, settings)
        self.assertFalse(resumed.missing_elevations())
        before = resumed.serialize_review_state()
        for change in (lambda: resumed.set_member_elevation('strut', resumed.result.struts[0].id, '-1'),
                       lambda: resumed.set_elevation_groups({'primary_support': '-1'}),
                       lambda: resumed.set_material_spec(resumed.result.walers[0].id, 'other')):
            with self.assertRaisesRegex(DXFImportError, '設計分區'):
                change()
        self.assertEqual(resumed.serialize_review_state(), before)

    def _mark_elevations_for_review(self):
        for key, record in tuple(self.session.member_elevations.records.items()):
            self.session.member_elevations.records[key] = replace(
                record, status='requires_review', reason='Explicit confirmation required')
        self.session._rebuild_derived_state()

    def test_explicit_same_value_reconfirms_sources_once_but_passive_reads_do_not(self):
        settings = self.settings()
        self.commit(settings)
        self._mark_elevations_for_review()
        before = copy.deepcopy(self.session.serialize_review_state())
        revision = self.session.revision
        entries = self.session.support_design_entries()
        self.assertTrue(entries)
        self.assertTrue(all(entry.eligible for entry in entries))
        for entry in entries:
            self.assertTrue(self.session.elevation(entry.role, entry.member_id).requires_review)
        self.assertEqual(self.session.snapshot.revision, revision)
        self.assertEqual(self.session.serialize_review_state(), before)
        self.assertEqual(self.session.revision, revision)
        with patch.object(self.session.importer, 'convert', wraps=self.session.importer.convert) as recognize:
            mutation = self.commit(settings)
        self.assertTrue(mutation.changed)
        self.assertEqual(recognize.call_count, 1)
        self.assertEqual(self.session.revision, revision + 1)
        self.assertEqual(set(mutation.elevation_changes), {(e.role, e.member_id) for e in entries})
        self.assertFalse(self.session.missing_elevations())
        self.assertTrue(all(record.status == 'active' for record in self.session.member_elevations.records.values()))
        with patch.object(self.session.importer, 'convert', side_effect=AssertionError('no-op recognized')):
            self.assertFalse(self.commit(settings).changed)

    def test_same_value_reconfirmation_failure_and_stale_request_preserve_review_flags(self):
        settings = self.settings()
        self.commit(settings)
        self._mark_elevations_for_review()
        before = copy.deepcopy(self.session.serialize_review_state())
        revision = self.session.revision
        with patch.object(self.session.importer, 'convert', side_effect=ValueError('reconfirmation failed')):
            with self.assertRaisesRegex(ValueError, 'reconfirmation failed'):
                self.commit(settings)
        self.assertEqual(self.session.serialize_review_state(), before)
        self.assertEqual(self.session.revision, revision)
        with self.assertRaises(ValueError):
            self.session.set_support_design_settings(settings, expected_revision=revision - 1,
                source_fingerprint=self.session._current_source_fingerprint())
        self.assertEqual(self.session.serialize_review_state(), before)

    def test_same_value_cannot_reconfirm_ineligible_sources(self):
        settings = self.settings()
        self.commit(settings)
        self._mark_elevations_for_review()
        before = copy.deepcopy(self.session.serialize_review_state())
        entries = tuple(replace(entry, eligible=False) for entry in self.session.support_design_entries())
        with patch.object(self.session, 'support_design_entries', return_value=entries):
            with patch.object(self.session.importer, 'convert', side_effect=AssertionError('blocked source recognized')):
                self.assertFalse(self.commit(settings).changed)
        self.assertEqual(self.session.serialize_review_state(), before)
        self.assertTrue(all(record.status == 'requires_review' for record in self.session.member_elevations.records.values()))

    def test_geometry_blocker_and_source_collision_cannot_join_by_changing_zone(self):
        from dxf_import.design_zones import design_entries, stage_review_design
        from dxf_import.validation import build_review_items, build_problem_records
        from dxf_import.models import ValidationMessage
        current = self.session.result
        no_supports = replace(current, struts=(), walers=tuple(replace(w, contact_face_state='provisional',
            engineering_line_authority='automatic') for w in current.walers),
            messages=tuple(ValidationMessage('error', 'WALER_CONTACT_FACE_UNRESOLVED', 'No side evidence',
                'waler', w.source_handles, (w.id,)) for w in current.walers))
        entries = design_entries(no_supports, build_review_items(no_supports, build_problem_records(no_supports)),
                                 self.session.support_design_state)
        self.assertTrue(all(not entry.eligible for entry in entries if entry.role == 'waler'))
        collided = replace(current, walers=(*current.walers, replace(current.walers[0], id='W999')))
        entries = design_entries(collided, build_review_items(collided, build_problem_records(collided)),
                                 self.session.support_design_state)
        collision_entries = [entry for entry in entries if entry.key == self.session.support_design_entries()[0].key]
        self.assertTrue(collision_entries)
        self.assertTrue(all(not entry.eligible for entry in collision_entries))
        with self.assertRaisesRegex(ValueError, '幾何／來源'):
            stage_review_design(self.session.support_design_state, self.settings(), {}, entries)

    def test_combined_derived_projection_failure_preserves_confirmations_and_owners(self):
        before = copy.deepcopy(self.session.serialize_review_state())
        revision = self.session.revision
        with patch.object(DXFReviewWorkflow, '_rebuild_derived_state', side_effect=ValueError('derived failed')):
            with self.assertRaisesRegex(ValueError, 'derived failed'):
                self.commit(self.settings())
        self.assertEqual(self.session.serialize_review_state(), before)
        self.assertEqual(self.session.revision, revision)

    def test_incomplete_pause_is_allowed_and_completion_requires_zone_elevation_but_not_forms(self):
        self.commit(MemberDesignSettings())  # Explicit user clear must survive Resume.
        self.assertFalse(self.session.completion_status().can_import)
        state = self.session.serialize_review_state()
        resumed = DXFReviewWorkflow(DXFImporter(self.path).read(), self.path, initial_state=state,
                                   support_design_enabled=True, support_design_version=2, resume_review=True)
        resumed.recognize(self.session.layer_roles)
        self.assertTrue(resumed.missing_elevations())
        self.assertFalse(resumed.member_elevations.records)
        self.commit(self.settings())
        status = self.session.completion_status()
        self.assertTrue(status.can_import)
        self.assertGreater(status.unconfirmed_count, 0)  # Existing confirmation gate still applies separately.
        self.assertFalse(self.session.support_design_state.settings.forms)

    def test_split_children_inherit_parent_zone_and_cancel_removes_only_retired_children(self):
        from tests.test_dxf_member_elevations import workflow
        from tests.test_dxf_waler_split import split_result
        from dxf_import.waler_identity import waler_subject_identity
        session = workflow(split_result())
        session.support_design_state = ReviewDesignState(MemberDesignSettings(
            zones=(MemberDesignZone('A', 'A', 0),), assignments=(MemberAssignment('waler', 'waler:HW', 'A'),)))
        session.commit_waler_split(session.plan_waler_split('W1', 8000))
        children = [waler_subject_identity(member) for member in session.world_result.walers]
        self.assertTrue(all(any(a.member_id == child and a.zone_id == 'A' for a in session.support_design_state.settings.assignments)
                            for child in children))
        self.assertTrue(all(session.elevation('waler', member.id).value_mm == 0 for member in session.world_result.walers))
        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        self.assertEqual(session.support_design_state.settings.assignments, (MemberAssignment('waler', 'waler:HW', 'A'),))

    def test_recovery_uses_role_source_proof_and_never_display_codes(self):
        from dxf_import.design_zones import recovery_design_source_mapping, rebind_review_design
        settings = self.settings()
        identity_map = {entry.key: tuple(next(member.source_handles for member in self.session.result.walers
                                              if member.id == entry.member_id))
                        for entry in self.session.support_design_entries() if entry.role == 'waler'}
        mapping = recovery_design_source_mapping(settings, identity_map, self.session.result)
        recovered = rebind_review_design(ReviewDesignState(settings), mapping)
        self.assertTrue(all(a.member_id in mapping for a in recovered.settings.assignments if a.role == 'waler'))
        self.assertTrue(all(a.member_id.startswith('strut:pending:') for a in recovered.settings.assignments if a.role == 'strut'))
        self.assertTrue(all(b.member_id.startswith('beam:pending:') for b in recovered.settings.beam_settings))
