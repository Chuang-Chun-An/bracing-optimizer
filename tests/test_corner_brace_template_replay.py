"""Mode-specific replay against real operation-local Importer source records."""
from dataclasses import asdict, replace
from contextlib import ExitStack
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_replay_trace import (
    _CornerBraceReplayOperation, _corner_brace_template_trace_valid,
)
from dxf_import.corner_brace_repair import (
    _resolve_saved_corner_brace_template, apply_corner_brace_repair, plan_corner_brace_repair,
)
from dxf_import.corner_brace_visible_support import _make_support_bundle
from dxf_import.models import ExcludedSource, SourceGeometry
from dxf_import.recognition import _corner_brace_source_rows
from dxf_import.source_exclusion import capture_manual_overrides, replay_manual_overrides
from dxf_import.validation import build_problem_records, build_review_items
from tests.test_corner_brace_visible_support_geometry import scoped_group
from tests.test_dxf_corner_brace_repair import _result


class TemplateReplayTests(unittest.TestCase):
    def fixture(self, operation, *, secondary=False, reverse=False):
        lines = (((100., 3900.), (900., 3100.)),) if secondary else (((100., 900.), (900., 100.)),)
        # Different actual leaf count gives a distinct producer root, without
        # guessing namespaces or mutating IDs into aliases.
        if secondary:
            lines = (*lines, ((200., 3800.), (300., 3700.)))
        if reverse:
            lines = tuple(tuple(reversed(line)) for line in lines)
        group, contexts = scoped_group(lines)
        rows = _corner_brace_source_rows(group)
        current, _ = _result()
        handles = tuple(sorted(group.handles))
        member = replace(current.corner_braces[0], source_handles=handles,
            start=(0., 3800.) if secondary else (0., 800.),
            end=(800., 3000.) if secondary else (800., 0.),
            world_start=None, world_end=None)
        current = replace(current, source_fingerprint='F' * 64,
            corner_braces=(member, *current.corner_braces[1:]),
            source_geometry=tuple(SourceGeometry('corner_brace', row[0].source_handle,
                row[4], False, group.layer, 'LINE') for row in rows))
        items = build_review_items(current, build_problem_records(current))
        item, = tuple(i for i in items if i.member_id == member.id)
        plan = plan_corner_brace_repair(current, item, base_revision=0, review_items=items)
        selected, = tuple(c for c in plan.candidates if c.target_waler_id == 'W1'
                          and c.target_strut_id == ('S2' if secondary else 'S1'))
        saved, _ = apply_corner_brace_repair(current, item, plan, selected.id, explicit_adoption=True)
        override, = tuple(o for o in capture_manual_overrides(saved) if o.corner_brace_repair is not None)
        context = replace(contexts[0], authority='protected', elevation_owner=None,
            elevation_status='unknown', proofs=tuple((k, '' if k == 'elevation' else v)
                for k, v in contexts[0].proofs),
            protected_references=(('manual_or_pending', override.subject_identity),),
            target_owners=(override.subject_identity,))
        operation.collect(group, (context,))
        return saved, current, override, item, group, context

    def replay(self, current, overrides, operation, **kwargs):
        import dxf_import.corner_brace_repair as repair
        from dxf_import.review_workflow import DXFReviewWorkflow
        with ExitStack() as stack:
            automatic = [stack.enter_context(patch.object(DXFReviewWorkflow, name,
                side_effect=AssertionError('manual replay cannot invoke automatic/commit adoption')))
                for name in ('apply_candidate_change', 'commit_corner_brace_repair',
                             'commit_source_exclusion_plan', '_adopt_source_exclusion_plan')]
            apply = stack.enter_context(patch.object(repair, 'apply_corner_brace_repair',
                wraps=repair.apply_corner_brace_repair))
            result, report = replay_manual_overrides(current, overrides,
                _current_views=operation.snapshot(), _operation=operation, **kwargs)
        self.assertTrue(all(mock.call_count == 0 for mock in automatic))
        self.assertTrue(all(call.kwargs.get('explicit_adoption') is True for call in apply.call_args_list))
        return result, report, apply.call_count

    def test_template_without_saved_result_or_body_signature_preserves_original_manual_truth(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            self.assertEqual('reference_template', override.corner_brace_repair.selection_mode)
            self.assertEqual('', override.corner_brace_repair.body_signature)
            self.assertEqual((), current.corner_brace_body_evidence)
            before = asdict(override)
            result, report, calls = self.replay(current, (override,), op)
            self.assertEqual((), report.needs_review)
            self.assertEqual(1, calls)
            self.assertEqual((), result.pending_manual_overrides)
            member, = tuple(c for c in result.corner_braces if c.repair_provenance is not None)
            self.assertIs(override.corner_brace_repair, member.repair_provenance)
            self.assertEqual((override.corner_brace_repair.adopted_world_start,
                              override.corner_brace_repair.adopted_world_end), (member.world_start, member.world_end))
            self.assertEqual(before, asdict(override))

    def test_canonical_ineligibility_does_not_grant_auto_authority_or_deny_complete_manual_trace(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, _, _, _, _, _ = self.fixture(op)
            view, = op.snapshot()
            self.assertFalse(view.decision.proved)
            self.assertIn('owner_unproved', view.issues)
            self.assertTrue(_corner_brace_template_trace_valid(view, operation=op))
            bundle, reasons = _make_support_bundle(view.root_key, view.source_handles, view.raw, (view.context,))
            self.assertEqual((), reasons)
            self.assertTrue(bundle.proof.geometry_proved)
            self.assertFalse(bundle.proof.proved)
            self.assertIn('protected_authority', bundle.proof.adoption_reasons)
            self.assertTrue(bundle.proof.elevation_reasons)

    def test_original_reversed_raw_direction_is_compared_to_raw_not_ordered_finite_sources(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op, reverse=True)
            view, = op.snapshot()
            self.assertNotEqual(view.raw[0].line, view.sources[0].line)
            result, report, calls = self.replay(current, (override,), op)
            self.assertEqual(1, calls)
            self.assertEqual((), report.needs_review)
            self.assertEqual((), result.pending_manual_overrides)

    def test_missing_root_relationship_authority_source_or_trace_never_applies(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            view, = op.snapshot()
            span = view.intervals[0]
            bad_contexts = (
                replace(view.context, authority='auto-only', protected_references=(), target_owners=()),
                replace(view.context, authority='unknown'),
                replace(view.context, protected_references=(('manual', 'corner_brace:OTHER'),)),
                replace(view.context, activity='excluded'),
                replace(view.context, activity_owner=None),
                replace(view.context, activity_owner='corner_brace:OTHER'),
                replace(view.context, proofs=tuple((k, '' if k == 'authority' else v) for k, v in view.context.proofs)),
            )
            from dxf_import.corner_brace_scope import _assess_corner_brace_scope
            views = [replace(view, intervals=(replace(span, atoms=()),)),
                     replace(view, raw=(replace(view.raw[0], leaf=None),)),
                     replace(view, operation=object())]
            for context in bad_contexts:
                views.append(replace(view, context=context, decision=_assess_corner_brace_scope(
                    view.root_key, view.source_handles, tuple(r.leaf for r in view.raw), (context,))))
            cases = [(current, (v,)) for v in views]
            cases += [(replace(current, source_geometry=()), (view,)),
                (replace(current, source_fingerprint='changed'), (view,)),
                (replace(current, walers=(*current.walers, current.walers[0])), (view,)),
                (replace(current, struts=()), (view,)), (current, ())]
            import dxf_import.corner_brace_repair as repair
            for world, supplied in cases:
                with self.subTest(world=world.source_fingerprint, views=len(supplied)), patch.object(
                        repair, 'apply_corner_brace_repair', side_effect=AssertionError('must not apply')):
                    result, report = replay_manual_overrides(world, (override,),
                        _current_views=supplied, _operation=op)
                    self.assertTrue(report.needs_review)
                    self.assertEqual((override,), result.pending_manual_overrides)
                    self.assertFalse(result.can_import)
                    self.assertEqual(current.corner_braces, result.corner_braces)

    def test_body_selection_without_saved_body_cannot_borrow_template_consumer(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            body_record = replace(override, corner_brace_repair=replace(override.corner_brace_repair,
                selection_mode='body_relationship_selection', body_signature='not-a-real-saved-body'))
            with patch('dxf_import.corner_brace_repair._resolve_saved_corner_brace_template',
                       side_effect=AssertionError('body mode must not use template resolver')):
                result, report, calls = self.replay(current, (body_record,), op)
            self.assertEqual(0, calls)
            self.assertTrue(report.needs_review)
            self.assertEqual((body_record,), result.pending_manual_overrides)
            self.assertFalse(result.can_import)

    def test_stale_operation_views_and_ambiguous_current_relationship_reject(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as first:
            _, current, override, item, _, _ = self.fixture(first)
            views = first.snapshot()
            with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as second:
                self.assertIsNone(_resolve_saved_corner_brace_template(current, item, override.corner_brace_repair,
                    _current_views=views, _operation=second))
        self.assertIsNone(_resolve_saved_corner_brace_template(current, item, override.corner_brace_repair,
            _current_views=views, _operation=first))
        with _CornerBraceReplayOperation(source_fingerprint='different-source') as wrong_source:
            _, current, override, item, _, _ = self.fixture(wrong_source)
            self.assertIsNone(_resolve_saved_corner_brace_template(current, item, override.corner_brace_repair,
                _current_views=wrong_source.snapshot(), _operation=wrong_source))

    def test_mixed_template_success_and_body_failure_same_label_are_independent(self):
        from tests.test_corner_brace_replay_trace import ReplayTraceConsumerTests
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, template_world, template, _, _, _ = self.fixture(op)
            _, body_world, body, _, _ = ReplayTraceConsumerTests().replay_fixture(op, secondary=True)
            body = replace(body, display_id=template.display_id)
            mixed = replace(template_world, walers=body_world.walers,
                source_geometry=(*template_world.source_geometry, *body_world.source_geometry),
                corner_braces=(*template_world.corner_braces, *body_world.corner_braces),
                corner_brace_body_evidence=body_world.corner_brace_body_evidence,
                corner_brace_relationship_assessments=body_world.corner_brace_relationship_assessments,
                messages=body_world.messages)
            before = asdict(template), asdict(body)
            replayed, report, calls = self.replay(mixed, (template, body), op)
            self.assertEqual(1, calls)
            self.assertEqual((body,), replayed.pending_manual_overrides)
            self.assertTrue(report.preserved)
            self.assertTrue(report.needs_review)
            self.assertEqual(before, (asdict(template), asdict(body)))

    def test_reason_to_consumer_matrix_keeps_scope_decision_unproved(self):
        from dxf_import.corner_brace_scope import _assess_corner_brace_scope
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, _, _, _, _, _ = self.fixture(op)
            view, = op.snapshot()
            # Actual leaf style is unresolved, not just a reason string. This
            # still describes the original source, and does not authorize union.
            raw = tuple(replace(r, leaf=replace(r.leaf, style=())) for r in view.raw)
            decision = _assess_corner_brace_scope(view.root_key, view.source_handles,
                tuple(r.leaf for r in raw), (view.context,))
            unstyled = replace(view, raw=raw, decision=decision,
                issues=tuple(sorted(set(view.issues) | {'style_unresolved'})))
            self.assertFalse(decision.proved)
            self.assertTrue(_corner_brace_template_trace_valid(unstyled, operation=op))
            self.assertFalse(_corner_brace_template_trace_valid(replace(unstyled,
                raw=tuple(replace(r, leaf=replace(r.leaf, role='strut')) for r in raw)), operation=op))

    def test_missing_saved_template_does_not_fall_through_to_legacy_adopted_geometry(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            missing = replace(override, corner_brace_repair=replace(override.corner_brace_repair,
                selected_template_reference=None))
            with patch('dxf_import.corner_brace_repair.reconstruct_legacy_adopted_candidate',
                       side_effect=AssertionError('missing template must remain pending')):
                result, report, calls = self.replay(current, (missing,), op)
            self.assertEqual(0, calls)
            self.assertTrue(report.needs_review)
            self.assertEqual((missing,), result.pending_manual_overrides)

    def test_multiple_saved_inputs_for_same_template_subject_are_not_first_match(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            other = replace(override, display_id='other report label')
            result, report, calls = self.replay(current, (override, other), op)
            self.assertEqual(0, calls)
            self.assertTrue(report.needs_review)
            self.assertEqual((override, other), result.pending_manual_overrides)

    def test_template_views_and_token_do_not_enter_debug_or_result_state(self):
        import json
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            result, _, _ = self.replay(current, (override,), op)
            encoded = json.dumps(result.to_debug_dict(), ensure_ascii=False)
            for name in ('_current_views', '_saved_views', '_operation',
                         '_CornerBraceReplayTrace', '_CornerBraceReplayDisposition', '_SupportBundle'):
                self.assertNotIn(name, encoded)
                self.assertFalse(hasattr(result, name))

    def test_current_reference_display_renumber_keeps_saved_input_and_physical_reference(self):
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as op:
            _, current, override, _, _, _ = self.fixture(op)
            before = asdict(override)
            original = override.corner_brace_repair
            self.assertEqual('CB10', original.selected_template_reference.member_id)
            renamed = replace(current,
                corner_braces=tuple(replace(c, id='CB11') if c.id == 'CB10' else c for c in current.corner_braces),
                corner_brace_connections=tuple(replace(c, corner_brace_id='CB11') if c.corner_brace_id == 'CB10'
                    else c for c in current.corner_brace_connections))
            result, report, calls = self.replay(renamed, (override,), op)
            self.assertEqual(1, calls)
            self.assertEqual((), report.needs_review)
            member, = tuple(c for c in result.corner_braces if c.repair_provenance is not None)
            reference = member.repair_provenance.selected_template_reference
            self.assertEqual('CB11', reference.member_id)
            self.assertEqual(original.selected_template_reference.subject_key, reference.subject_key)
            self.assertEqual(original.selected_template_reference.reference_class, reference.reference_class)
            self.assertEqual(before, asdict(override))
            self.assertEqual((original.adopted_world_start, original.adopted_world_end),
                             (member.world_start, member.world_end))

    def test_pending_template_restore_resolves_only_with_fresh_unique_evidence(self):
        from dxf_import.source_exclusion import canonical_source_identity
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as old:
            saved, current, override, _, _, _ = self.fixture(old)
            source = ExcludedSource(role='corner_brace', source_handles=override.source_handles,
                display_id_when_excluded=override.display_id, manual_override=override)
            saved = replace(saved, excluded_sources=(source,), pending_manual_overrides=(override,))
            old_views = old.snapshot()
            excluded = replace(current, excluded_sources=(source,))
            result, report, calls = self.replay(excluded, (override,), old, _saved_result=saved)
            self.assertEqual(0, calls)
            self.assertTrue(report.disabled)
            self.assertEqual((override,), result.pending_manual_overrides)
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as fresh:
            _, restored, again, _, _, _ = self.fixture(fresh)
            self.assertEqual(override, again)
            result, report, calls = self.replay(restored, (override,), fresh, _saved_result=saved)
            self.assertEqual(1, calls)
            self.assertFalse(report.needs_review)
            self.assertEqual((), result.pending_manual_overrides)
            failed, report = replay_manual_overrides(restored, (override,), _saved_result=saved,
                _current_views=old_views, _operation=fresh)
            self.assertTrue(report.needs_review)
            self.assertEqual((override,), failed.pending_manual_overrides)


if __name__ == '__main__':
    unittest.main()
