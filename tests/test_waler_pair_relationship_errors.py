"""Current active-body facts, not patches to assessment/color/pending flags."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import inspect
import json
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_body_disposition import _CornerBraceBodyDisposition
from dxf_import.models import ValidationMessage, DXFImportError
from dxf_import.waler_pair_models import WalerPairDefinition, WalerPairSettings, waler_source_reference
from dxf_import.waler_pair_projection import prepare_waler_pair_settings, current_waler_pair_relationships
from dxf_import.waler_pair_relationships import format_member_impact
from dxf_import.validation import build_problem_records, build_review_items
from dxf_import.dialog import DXFImportDialog
import tests.test_double_waler_state as source_fixtures
from tests.test_corner_brace_body_disposition import _admission, _successful_loser
from tests.test_waler_pair_projection import review_context


def relationship_failure(world, members, *, target_indices=(0,), root_only=False, no_target=False):
    """An admitted current body fails its local relationship/late gate.

    Finite candidate targets are explicit source facts, independent of the
    engineering line subsequently selected for either child.
    """
    admission = _admission('CURRENT-ACTIVE-BODY', admitted=True)
    relationships = tuple(replace(admission.relationships[0],
        waler_source_handles=members[index].source_handles,
        waler_subject=None if root_only else members[index].split_subject,
        strut_source_handles=world.struts[0].source_handles) for index in target_indices)
    admission = replace(admission, relationships=() if no_target else relationships)
    disposition = _CornerBraceBodyDisposition(admission.group_key, admission.body_signature, admission,
        ('CURRENT-UNIT',), admission.body_signature, 'unresolved', True,
        ('current_local_relationship_failed',), selection_proof_kinds=('single_principal_body_core',))
    message = ValidationMessage('error', 'CORNER_BRACE_RELATIONSHIP_UNRESOLVED',
        'Arbitrary prose must not decide the target', 'corner_brace', admission.source_handles)
    return replace(world, _corner_brace_admission_evidence=(admission,),
        _corner_brace_body_dispositions=(disposition,), messages=(*world.messages, message))


class PairRelationshipErrorTests(unittest.TestCase):
    def setUp(self):
        fixture = source_fixtures.DoubleWalerParentLifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.session = fixture.workflow
        self.world = fixture.workflow.world_result
        self.children = tuple(sorted(fixture.children(self.world), key=lambda m: m.start[1]))
        self.near, self.far = self.children
        self.pair = WalerPairDefinition(*(waler_source_reference(m, self.world.layer_classification)
                                          for m in self.children))

    def prepare(self, world, settings=None, **kwargs):
        return prepare_waler_pair_settings(world, settings or WalerPairSettings(), review_context(world),
            tolerances=self.fixture.importer.tolerances, **kwargs)

    def test_direct_partner_identity_line_and_actual_gates_together(self):
        current = relationship_failure(self.world, self.children)
        before = deepcopy(current)
        prepared = self.prepare(current)
        assessment, = prepared.relationships
        self.assertTrue(assessment.completion_blocked)
        self.assertEqual(assessment.permission_effect, 'preserve')
        proof, = prepared.permissions
        self.assertFalse(proof.zero_pending)  # The whole group is NOT zero-pending.
        self.assertTrue(proof.own_subject_zero_pending)
        self.assertTrue(proof.partner_completion_blocked)
        self.assertEqual(proof.own_subject, self.far.split_subject)
        far = next(m for m in prepared.result.walers if m.id == self.far.id)
        self.assertTrue(far.has_available_layout_line)
        self.assertEqual(far.engineering_line_authority, 'paired_face')
        resolution, = prepared.projection.resolutions
        self.assertTrue(resolution.can_add)
        self.assertTrue(resolution.allows_pair_permission)
        self.assertIn('WALER_GROUP_PENDING_CONNECTION', {i.code for i in resolution.issues})
        self.assertNotIn('WALER_PAIR_ENGINEERING_LINE', {i.code for i in resolution.issues})
        self.assertFalse(prepared.result.can_import)
        with self.assertRaises(DXFImportError):
            prepared.result.to_project_rows()
        from dxf_import.waler_pair_relationships import assessment_connection_facts
        from dxf_import.waler_pair_engineering import pair_engineering_data
        from bracing_optimizer.application.waler_group_contract import require_waler_group_contract
        from bracing_optimizer.application.solver_input_builder import SolverInputBuildError
        data = pair_engineering_data(prepared.result, assessment.member_ids)
        with self.assertRaises(SolverInputBuildError):
            require_waler_group_contract(data, connection_facts=assessment_connection_facts(assessment))
        self.assertEqual(current, before)
        self.assertEqual(prepared.result.messages, current.messages)
        items = {i.member_id: i for i in build_review_items(prepared.result)}
        for member in self.children:
            self.assertEqual(items[member.id].highest_severity, 'error')
            self.assertEqual(items[member.id].presentation_category, 'error')
        direct = next(i for i in assessment.review_impacts if i.kind == 'direct')
        partner = next(i for i in assessment.review_impacts if i.kind == 'partner')
        self.assertEqual(direct.affected_member, self.near.id)
        self.assertEqual(partner.affected_member, self.far.id)
        self.assertTrue(partner.no_direct_relationships)
        self.assertIn(self.near.id, format_member_impact(partner))
        self.assertIn('本支未發現直接連接', format_member_impact(partner))
        self.assertNotEqual(items[next(m.id for m in self.world.walers if m not in self.children)].highest_severity, 'error')
        # Both list/preview consume exactly these existing ReviewItems.
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_items = tuple(items.values())
        levels = dialog._member_issue_levels()
        self.assertEqual(levels[self.near.id], 'error')
        self.assertEqual(levels[self.far.id], 'error')

    def test_root_only_missing_target_and_both_candidates_never_prove_zero(self):
        for options in ({'root_only': True}, {'no_target': True}, {'target_indices': (0, 1)}, {'target_indices': (1,)}):
            with self.subTest(options=options):
                staged = self.prepare(relationship_failure(self.world, self.children, **options))
                assessment, = staged.relationships
                self.assertTrue(assessment.completion_blocked)
                self.assertFalse(staged.permissions)
                self.assertFalse(assessment.proves_no_relationships(self.far.split_subject.identity))
                self.assertTrue(all('本支未發現直接連接' not in format_member_impact(i)
                                    for i in assessment.review_impacts))
                if options.get('target_indices') == (0, 1):
                    self.assertEqual({i.affected_member for i in assessment.review_impacts if i.kind == 'direct'},
                                     {m.id for m in self.children})
                if options.get('root_only') or options.get('no_target'):
                    self.assertTrue(assessment.pair_unresolved_relationships)

    def test_successful_loser_does_not_resurrect_but_same_code_real_failure_does(self):
        failed = relationship_failure(self.world, self.children)
        real, = failed._corner_brace_admission_evidence
        stopped = replace(real, body_signature='STOPPED-ALTERNATIVE', admitted=False,
                          rejection_reasons=('visible_length_below_minimum',))
        loser = _successful_loser(stopped)
        clean = replace(self.world, _corner_brace_admission_evidence=(stopped,),
                        _corner_brace_body_dispositions=(loser,))
        self.assertFalse(self.prepare(clean).relationships[0].completion_blocked)
        mixed = replace(failed, _corner_brace_admission_evidence=(stopped, real),
                        _corner_brace_body_dispositions=(loser, *failed._corner_brace_body_dispositions))
        assessment, = self.prepare(mixed).relationships
        self.assertTrue(assessment.completion_blocked)
        self.assertEqual({i.trace.body_key for i in assessment.review_impacts}, {real.body_signature})

    def test_same_body_cause_deduplicates_impacts_without_deleting_investigation(self):
        failed = relationship_failure(self.world, self.children)
        admission, = failed._corner_brace_admission_evidence
        other = replace(admission, admitted=False, rejection_reasons=('visible_length_below_minimum',))
        current = replace(failed, _corner_brace_admission_evidence=(admission,other))
        assessment, = self.prepare(current).relationships
        self.assertEqual(len(assessment.review_impacts),2)  # one direct + one partner
        self.assertEqual(sum(t.pending for refs in assessment.direct_relationships for t in refs),2)
        self.assertEqual(len(current._corner_brace_admission_evidence),2)

    def test_template_not_run_is_neither_failure_nor_zero_proof(self):
        # No Terminal/Ownership fields are required by the consumer. Current
        # local finite targets, not the prototype, decide the failure scope.
        staged = self.prepare(self.world)
        self.assertFalse(staged.relationships[0].completion_blocked)
        unresolved = relationship_failure(self.world, self.children, no_target=True)
        self.assertTrue(self.prepare(unresolved).relationships[0].pair_unresolved_relationships)

    def test_actual_completion_gate_consumes_typed_evidence_even_without_duplicate_message(self):
        failed = relationship_failure(self.world, self.children)
        current = replace(failed, messages=())
        self.assertFalse(current.can_import)
        staged = self.prepare(current)
        self.assertTrue(staged.permissions)
        self.assertFalse(staged.result.can_import)
        self.assertEqual(staged.result.messages, ())
        with self.assertRaises(DXFImportError):
            staged.result.to_project_rows()

    def test_pending_body_without_proved_contact_owner_cannot_manufacture_zero_zero_axes(self):
        failed = replace(relationship_failure(self.world, self.children), struts=())
        staged = self.prepare(failed)
        self.assertTrue(staged.relationships[0].completion_blocked)
        self.assertFalse(staged.permissions)
        self.assertFalse(any(m.engineering_line_authority == 'paired_axis' for m in staged.result.walers))

    def test_immutable_trace_freshness_and_no_self_grant_proof(self):
        current = relationship_failure(self.world, self.children)
        staged = self.prepare(current)
        assessment, = staged.relationships
        with self.assertRaises(FrozenInstanceError):
            assessment.permission_effect = 'revoke'
        with self.assertRaises(FrozenInstanceError):
            assessment.review_impacts[0].trace.body_key = 'changed'
        altered = replace(staged, relationships=())
        with self.assertRaises(ValueError):
            altered.require_current(current, WalerPairSettings(), self.fixture.importer.tolerances,
                                     staged.operation.context)
        poisoned = replace(current, walers=tuple(replace(m, start=(1., 999.), end=(2., 999.),
            world_start=(1., 999.), world_end=(2., 999.)) if m.id == self.far.id else m for m in current.walers))
        rebuilt = self.prepare(poisoned)
        self.assertEqual(rebuilt.permissions[0].selected_line, staged.permissions[0].selected_line)
        repeated = self.prepare(staged.result)
        self.assertEqual(repeated.permissions[0].selected_line, staged.permissions[0].selected_line)
        with self.assertRaises(ValueError):
            staged.require_current(replace(current, _corner_brace_body_dispositions=()), WalerPairSettings(),
                                   self.fixture.importer.tolerances, staged.operation.context)

    def test_workflow_repair_removal_repair_and_pause_do_not_keep_impacts(self):
        self.session.world_result = relationship_failure(self.world, self.children)
        self.session._rebuild_derived_state()
        self.assertFalse(self.session.completion_status().can_import)
        self.assertEqual(self.session.completion_status().blocking_error_count, 1)
        self.assertTrue(next(m for m in self.session.world_result.walers if m.id == self.far.id).has_available_layout_line)
        saved = json.dumps(self.session.serialize_review_state())
        self.assertNotIn('WALER_PAIR_PARTNER_RELATIONSHIP_BLOCKED', saved)
        self.assertNotIn('review_impacts', saved)
        # A source repair removes the active failure facts; no color/grant
        # cache needs clearing and info cannot cover a surviving error.
        self.session.world_result = self.world
        self.session._rebuild_derived_state()
        self.assertFalse(any(a.completion_blocked for a in current_waler_pair_relationships(self.session.world_result)))
        self.assertFalse(any(i.code.startswith('WALER_PAIR_PARTNER') for i in self.session.problem_records))
        blocked = relationship_failure(self.world, self.children)
        removed = self.prepare(blocked, WalerPairSettings(excluded_auto_pairs=(self.pair,)))
        self.assertFalse(removed.relationships)
        self.assertFalse(removed.permissions)
        self.assertFalse(any(i.code.startswith('WALER_PAIR_PARTNER') for i in build_problem_records(removed.result)))
        restored = self.prepare(removed.result, WalerPairSettings(manual_pairs=(self.pair,), excluded_auto_pairs=(self.pair,)))
        self.assertTrue(restored.permissions)
        self.assertTrue(restored.relationships[0].completion_blocked)

    def test_exclusion_restore_and_third_partner_use_only_current_binding(self):
        from dxf_import.models import ExcludedSource
        failed = relationship_failure(self.world, self.children)
        excluded = replace(failed, excluded_sources=(ExcludedSource('waler', self.near.source_handles),))
        self.assertFalse(self.prepare(excluded).relationships)
        restored = self.prepare(replace(excluded, excluded_sources=()))
        self.assertTrue(restored.relationships[0].completion_blocked)
        third = next(m for m in self.world.walers if m not in self.children)
        replacement = WalerPairDefinition(waler_source_reference(self.far, self.world.layer_classification),
                                          waler_source_reference(third, self.world.layer_classification))
        settings = WalerPairSettings(manual_pairs=(replacement,), excluded_auto_pairs=(self.pair,))
        changed = self.prepare(failed, settings)
        self.assertFalse(changed.permissions)
        self.assertFalse(any(i.affected_member == third.id for a in changed.relationships for i in a.review_impacts))
        self.assertFalse(any(i.kind == 'partner' and i.cause_member == self.near.id
                             for a in changed.relationships for i in a.review_impacts))

    def test_helper_boundaries_and_normal_info_success(self):
        import dxf_import.waler_pair_relationships as module
        text = inspect.getsource(module)
        for forbidden in ('from .waler_pair_projection', 'import tkinter', 'bracing_optimizer.presentation',
                          'bracing_optimizer.algorithms', 'open(', 'read_text(', 'write_text('):
            self.assertNotIn(forbidden, text)
        current = replace(self.world, messages=(ValidationMessage('info', 'DOUBLE_WALER_RECOGNIZED',
            'untrusted wording', 'waler', self.near.source_handles),))
        records = build_problem_records(current)
        self.assertIn('已辨識為雙圍令', records[0].description)
        self.assertNotIn('無法完成', records[0].description)
        self.assertNotIn('split_subject', json.dumps(self.near.to_project_row()))


if __name__ == '__main__':
    unittest.main()
