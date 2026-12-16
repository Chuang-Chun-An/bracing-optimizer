"""Current active-body facts, not patches to assessment/color/pending flags.

Since relax-double-waler-pair-corner-brace-blocking (user decision 2026-12-16)
unresolved corner braces never revoke a double Waler pair or paint its Walers;
pair error propagation is exercised with Strut relationships instead.
"""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import inspect
import json
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_body_disposition import _CornerBraceBodyDisposition
from dxf_import.models import ValidationMessage, DXFImportError, SourceManualOverride
from dxf_import.waler_pair_models import WalerPairDefinition, WalerPairSettings, waler_source_reference
from dxf_import.waler_pair_projection import prepare_waler_pair_settings, current_waler_pair_relationships
from dxf_import.waler_pair_relationships import (
    assess_pair_relationships, current_connection_facts, format_member_impact)
from bracing_optimizer.application.waler_connection_facts import WalerConnectionFacts, WalerConnectionReference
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

    def assess(self, world, **extra_references):
        """Current facts plus extra typed references, through the same assessment."""
        facts = dict(current_connection_facts(world))
        for waler_id, references in extra_references.items():
            facts[waler_id] = WalerConnectionFacts(waler_id, (*facts[waler_id].references, *references))
        return assess_pair_relationships(world, self.pair, self.children, facts, identity_proven=True)

    def assert_pair_untouched_by_corner(self, prepared):
        """User decision 2026-12-16: unresolved corner braces never revoke or
        block a double Waler pair nor paint its Walers. The corner brace's own
        validation error still gates the import (dxf-double-waler-settings)."""
        assessment, = prepared.relationships
        self.assertFalse(assessment.completion_blocked)
        self.assertEqual(assessment.permission_effect, 'preserve')
        self.assertFalse(assessment.pair_unresolved_relationships)
        self.assertEqual(assessment.review_impacts, ())
        self.assertTrue(assessment.unresolved_corner_relationships)
        self.assertTrue(all(t.role == 'corner_brace' and t.pending for t in assessment.unresolved_corner_relationships))
        self.assertTrue(prepared.permissions)
        self.assertTrue(assessment.proves_no_relationships(self.far.split_subject.identity))
        self.assertFalse(prepared.result.can_import)
        with self.assertRaises(DXFImportError):
            prepared.result.to_project_rows()
        records = build_problem_records(prepared.result)
        self.assertFalse(any(r.code.startswith('WALER_PAIR') for r in records))
        self.assertEqual({r.role for r in records if r.severity == 'error'}, {'corner_brace'})
        items = {i.member_id: i for i in build_review_items(prepared.result)}
        for member in self.children:
            self.assertNotEqual(items[member.id].highest_severity, 'error')
        return assessment

    def test_direct_partner_identity_line_and_actual_gates_together(self):
        # The unresolved corner brace leaves identity, line and pair gates intact.
        current = relationship_failure(self.world, self.children)
        before = deepcopy(current)
        prepared = self.prepare(current)
        assessment = self.assert_pair_untouched_by_corner(prepared)
        proof, = prepared.permissions
        self.assertTrue(proof.zero_pending)
        self.assertFalse(proof.partner_completion_blocked)
        self.assertEqual(proof.own_subject, self.far.split_subject)
        far = next(m for m in prepared.result.walers if m.id == self.far.id)
        self.assertTrue(far.has_available_layout_line)
        self.assertEqual(far.engineering_line_authority, 'paired_face')
        resolution, = prepared.projection.resolutions
        self.assertTrue(resolution.can_add)
        self.assertTrue(resolution.allows_pair_permission)
        self.assertNotIn('WALER_GROUP_PENDING_CONNECTION', {i.code for i in resolution.issues})
        self.assertNotIn('WALER_PAIR_ENGINEERING_LINE', {i.code for i in resolution.issues})
        self.assertEqual(current, before)
        self.assertEqual(prepared.result.messages, current.messages)
        self.assertNotIn(self.near.id, {t.member_id for t in assessment.unresolved_corner_relationships})

    def test_pending_strut_shows_direct_and_partner_errors_with_actual_gates(self):
        # Partner propagation still holds for Strut/Brace relationships.
        pending = WalerConnectionReference('strut', 'S9', 'ToWaler', '', True)
        assessment = self.assess(self.world, **{self.near.id: (pending,)})
        self.assertTrue(assessment.completion_blocked)
        self.assertEqual(assessment.permission_effect, 'preserve')
        self.assertFalse(assessment.unresolved_corner_relationships)
        self.assertTrue(assessment.proves_no_relationships(self.far.split_subject.identity))
        direct = next(i for i in assessment.review_impacts if i.kind == 'direct')
        partner = next(i for i in assessment.review_impacts if i.kind == 'partner')
        self.assertEqual(direct.affected_member, self.near.id)
        self.assertEqual(partner.affected_member, self.far.id)
        self.assertTrue(partner.no_direct_relationships)
        self.assertIn(self.near.id, format_member_impact(partner))
        self.assertIn('支撐辨識問題', format_member_impact(partner))
        self.assertIn('本支未發現直接連接', format_member_impact(partner))
        from dxf_import.waler_pair_relationships import assessment_connection_facts
        from dxf_import.waler_pair_engineering import pair_engineering_data
        from bracing_optimizer.application.waler_group_contract import require_waler_group_contract
        from bracing_optimizer.application.solver_input_builder import SolverInputBuildError
        data = pair_engineering_data(self.world, assessment.member_ids)
        with self.assertRaises(SolverInputBuildError):
            require_waler_group_contract(data, connection_facts=assessment_connection_facts(assessment))

    def test_root_only_missing_target_and_both_candidates_never_prove_zero(self):
        # Corner braces: none of these scopes touches the pair any more.
        for options in ({'root_only': True}, {'no_target': True}, {'target_indices': (0, 1)}, {'target_indices': (1,)}):
            with self.subTest(corner=options):
                self.assert_pair_untouched_by_corner(self.prepare(relationship_failure(self.world, self.children, **options)))
        # Strut/Brace: an unknown target still never proves zero.
        unknown = replace(self.world, pending_manual_overrides=(SourceManualOverride('strut', ('9Z',), 'S9'),))
        staged = self.prepare(unknown)
        assessment, = staged.relationships
        self.assertTrue(assessment.completion_blocked)
        self.assertFalse(staged.permissions)
        self.assertTrue(assessment.pair_unresolved_relationships)
        self.assertFalse(assessment.proves_no_relationships(self.far.split_subject.identity))
        self.assertTrue(all('本支未發現直接連接' not in format_member_impact(i) for i in assessment.review_impacts))
        pending = WalerConnectionReference('strut', 'S9', 'ToWaler', '', True)
        both = self.assess(self.world, **{self.near.id: (pending,), self.far.id: (pending,)})
        self.assertTrue(both.completion_blocked)
        self.assertEqual(both.permission_effect, 'revoke')
        self.assertEqual({i.affected_member for i in both.review_impacts if i.kind == 'direct'},
                         {m.id for m in self.children})
        self.assertFalse(any(i.kind == 'partner' for i in both.review_impacts))

    def test_formal_corner_connection_still_counts_as_a_connected_side(self):
        formal = WalerConnectionReference('corner_brace', 'S1', 'ToWaler', 'corner:CB', False)
        assessment = self.assess(self.world, **{self.far.id: (formal,)})
        self.assertFalse(assessment.completion_blocked)
        self.assertEqual(assessment.permission_effect, 'revoke')  # both sides now connected
        self.assertFalse(assessment.proves_no_relationships(self.far.split_subject.identity))
        pending = self.assess(self.world, **{self.far.id: (replace(formal, pending=True),)})
        self.assertEqual(pending.permission_effect, 'preserve')
        self.assertTrue(pending.proves_no_relationships(self.far.split_subject.identity))
        self.assertEqual(len(pending.unresolved_corner_relationships), 1)
        self.assertEqual(pending.review_impacts, ())

    def test_pending_corner_repair_does_not_mark_pair_as_awaiting_connection(self):
        from dxf_import.models import (
            CornerBraceRepairProvenance, CornerBraceRepairReference, CornerBraceRepairSubjectKey)
        subject = CornerBraceRepairSubjectKey('F' * 64, ('CBX',), 'recognized', '[[0,0],[60,60]]')
        template = CornerBraceRepairReference(replace(subject, base_geometry_key='[[60,60],[120,0]]'),
                                              'CB2', 'automatic_primary')
        for target in (self.far, self.near):
            with self.subTest(target=target.id):
                repair = CornerBraceRepairProvenance(subject, (0., 0.), (60., 60.),
                    target.split_subject.identity, 'strut:S1', (template,))
                current = replace(self.world, pending_manual_overrides=(SourceManualOverride(
                    'corner_brace', ('CBX',), 'CB9', corner_brace_repair=repair),))
                prepared = self.prepare(current)
                assessment, = prepared.relationships
                self.assertFalse(assessment.completion_blocked)
                self.assertEqual(assessment.permission_effect, 'preserve')
                self.assertEqual(assessment.review_impacts, ())
                self.assertTrue(assessment.unresolved_corner_relationships)
                self.assertTrue(prepared.permissions)
                self.assertEqual(next(m for m in prepared.result.walers if m.id == self.far.id)
                                 .engineering_line_authority, 'paired_face')
                self.assertFalse(prepared.result.can_import)  # the pending repair itself still blocks

    def test_successful_loser_does_not_resurrect_but_same_code_real_failure_does(self):
        failed = relationship_failure(self.world, self.children)
        real, = failed._corner_brace_admission_evidence
        stopped = replace(real, body_signature='STOPPED-ALTERNATIVE', admitted=False,
                          rejection_reasons=('visible_length_below_minimum',))
        loser = _successful_loser(stopped)
        clean = replace(self.world, _corner_brace_admission_evidence=(stopped,),
                        _corner_brace_body_dispositions=(loser,))
        clean_assessment, = self.prepare(clean).relationships
        self.assertFalse(clean_assessment.completion_blocked)
        self.assertFalse(clean_assessment.unresolved_corner_relationships)
        mixed = replace(failed, _corner_brace_admission_evidence=(stopped, real),
                        _corner_brace_body_dispositions=(loser, *failed._corner_brace_body_dispositions))
        assessment, = self.prepare(mixed).relationships
        self.assertFalse(assessment.completion_blocked)
        self.assertEqual({t.body_key for t in assessment.unresolved_corner_relationships if t.body_key}, {real.body_signature})

    def test_same_body_cause_deduplicates_impacts_without_deleting_investigation(self):
        failed = relationship_failure(self.world, self.children)
        admission, = failed._corner_brace_admission_evidence
        other = replace(admission, admitted=False, rejection_reasons=('visible_length_below_minimum',))
        current = replace(failed, _corner_brace_admission_evidence=(admission,other))
        corner, = self.prepare(current).relationships
        self.assertEqual(corner.review_impacts, ())
        self.assertTrue(corner.unresolved_corner_relationships)
        self.assertEqual(len(current._corner_brace_admission_evidence),2)
        # Display deduplication itself, with one Strut cause on two endpoints.
        refs = tuple(WalerConnectionReference('strut', 'S9', end, '', True) for end in ('FromWaler', 'ToWaler'))
        assessment = self.assess(self.world, **{self.near.id: refs})
        self.assertEqual(len(assessment.review_impacts),2)  # one direct + one partner
        self.assertEqual(sum(t.pending for refs in assessment.direct_relationships for t in refs),2)

    def test_template_not_run_is_neither_failure_nor_zero_proof(self):
        # No Terminal/Ownership fields are required by the consumer. Current
        # local finite targets, not the prototype, decide the failure scope.
        staged = self.prepare(self.world)
        self.assertFalse(staged.relationships[0].completion_blocked)
        self.assertFalse(staged.relationships[0].unresolved_corner_relationships)
        unresolved, = self.prepare(relationship_failure(self.world, self.children, no_target=True)).relationships
        self.assertFalse(unresolved.pair_unresolved_relationships)
        self.assertTrue(unresolved.unresolved_corner_relationships)

    def test_actual_completion_gate_consumes_typed_evidence_even_without_duplicate_message(self):
        # The pair gate no longer consumes corner-brace evidence: the import is
        # gated by the corner brace's own messages, as for any corner brace.
        failed = relationship_failure(self.world, self.children)
        self.assertTrue(self.prepare(self.world).result.can_import)
        for messages in (failed.messages, ()):
            with self.subTest(messages=bool(messages)):
                current = replace(failed, messages=messages)
                staged = self.prepare(current)
                self.assertTrue(staged.permissions)
                self.assertFalse(staged.relationships[0].completion_blocked)
                self.assertTrue(staged.relationships[0].unresolved_corner_relationships)
                self.assertEqual(staged.result.can_import, not messages)
                self.assertEqual(staged.result.messages, messages)
                self.assertFalse(any(r.role == 'waler' and r.severity == 'error'
                                     for r in build_problem_records(staged.result)))
        # A typed Strut pending without a duplicate message still blocks.
        strut = self.prepare(replace(self.world, messages=(),
            pending_manual_overrides=(SourceManualOverride('strut', ('9Z',), 'S9'),)))
        self.assertTrue(strut.relationships[0].completion_blocked)
        self.assertFalse(strut.result.can_import)
        with self.assertRaises(DXFImportError):
            strut.result.to_project_rows()

    def test_pending_body_without_proved_contact_owner_cannot_manufacture_zero_zero_axes(self):
        # An unresolved corner brace no longer withholds the pair's axes.
        clean = self.prepare(replace(self.world, struts=()))
        failed = self.prepare(replace(relationship_failure(self.world, self.children), struts=()))
        self.assertFalse(failed.relationships[0].completion_blocked)
        self.assertEqual([m.engineering_line_authority for m in failed.result.walers],
                         [m.engineering_line_authority for m in clean.result.walers])
        self.assertFalse(failed.result.can_import)
        # A pending Strut with no proved contact owner still cannot.
        strut = self.prepare(replace(self.world, struts=(),
                                     pending_manual_overrides=(SourceManualOverride('strut', ('9Z',), 'S9'),)))
        self.assertTrue(strut.relationships[0].completion_blocked)
        self.assertFalse(strut.permissions)
        self.assertFalse(any(m.engineering_line_authority == 'paired_axis' for m in strut.result.walers))

    def test_immutable_trace_freshness_and_no_self_grant_proof(self):
        current = relationship_failure(self.world, self.children)
        staged = self.prepare(current)
        assessment, = staged.relationships
        with self.assertRaises(FrozenInstanceError):
            assessment.permission_effect = 'revoke'
        with self.assertRaises(FrozenInstanceError):
            assessment.unresolved_corner_relationships[0].body_key = 'changed'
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
        self.assertEqual({r.role for r in self.session.problem_records if r.severity == 'error'}, {'corner_brace'})
        self.assertTrue(next(m for m in self.session.world_result.walers if m.id == self.far.id).has_available_layout_line)
        saved = json.dumps(self.session.serialize_review_state())
        self.assertNotIn('WALER_PAIR_PARTNER_RELATIONSHIP_BLOCKED', saved)
        self.assertNotIn('review_impacts', saved)
        self.assertNotIn('unresolved_corner_relationships', saved)
        # A source repair removes the active failure facts; no color/grant
        # cache needs clearing and info cannot cover a surviving error.
        self.session.world_result = self.world
        self.session._rebuild_derived_state()
        self.assertFalse(any(a.completion_blocked or a.unresolved_corner_relationships
                             for a in current_waler_pair_relationships(self.session.world_result)))
        self.assertFalse(any(i.code.startswith('WALER_PAIR_PARTNER') for i in self.session.problem_records))
        blocked = relationship_failure(self.world, self.children)
        removed = self.prepare(blocked, WalerPairSettings(excluded_auto_pairs=(self.pair,)))
        self.assertFalse(removed.relationships)
        self.assertFalse(removed.permissions)
        self.assertFalse(any(i.code.startswith('WALER_PAIR_PARTNER') for i in build_problem_records(removed.result)))
        restored = self.prepare(removed.result, WalerPairSettings(manual_pairs=(self.pair,), excluded_auto_pairs=(self.pair,)))
        self.assertTrue(restored.permissions)
        self.assertFalse(restored.relationships[0].completion_blocked)
        self.assertTrue(restored.relationships[0].unresolved_corner_relationships)

    def test_exclusion_restore_and_third_partner_use_only_current_binding(self):
        from dxf_import.models import ExcludedSource
        failed = relationship_failure(self.world, self.children)
        excluded = replace(failed, excluded_sources=(ExcludedSource('waler', self.near.source_handles),))
        self.assertFalse(self.prepare(excluded).relationships)
        restored = self.prepare(replace(excluded, excluded_sources=()))
        self.assertTrue(restored.relationships[0].unresolved_corner_relationships)
        self.assertFalse(restored.relationships[0].completion_blocked)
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
