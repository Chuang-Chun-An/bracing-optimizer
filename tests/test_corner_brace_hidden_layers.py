"""Switched-off layers keep the user's CornerBrace assignment; other hiding does not."""
from dataclasses import replace
import unittest

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.models import GeometryTolerances, ValidationMessage
from dxf_import.validation import _problem_display_type, _project_problem_description
from tests.test_corner_brace_assembly_input import _corner_brace_assembly_context, fixture
from tests.test_corner_brace_source_formats import ROLES, source_fixture

T = GeometryTolerances()
CODE = 'CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED'
FROZEN = '角撐來源所在的圖層已凍結，因此未辨識；請在 CAD 解凍圖層後重新匯入'
INVISIBLE = '角撐來源含有設為隱藏的圖元，因此未辨識；請在 CAD 取消隱藏後重新匯入'
MIXED = '角撐來源有一部分位於關閉的圖層，因此未辨識；請在 CAD 將相關圖層全部打開後重新匯入'
GENERIC = '系統無法完成這項角撐檢核，請檢查相關構件與來源圖元'


def regroup(workflow, root):
    group, = workflow.importer._geometry_groups('corner_brace', 'C', (root,), [], [],
                                                _scope_usages={**ROLES, 'C2': 'corner_brace'})
    return group


def recognize(kind, change, **context_changes):
    """Return (leaf facts, route, messages, handle) after ``change(document, root, lines)``."""
    workflow, root, _group, scopes = source_fixture(kind)
    document = workflow.importer.document
    document.layers.add('C2', color=3, lineweight=50)
    lines = tuple(document.blocks.get('BODY')) if kind in ('INSERT', 'nested') else (root,)
    change(document, root, lines)
    scopes = tuple(replace(scope, **context_changes) for scope in scopes)
    group = regroup(workflow, root)
    leaves = tuple(p.scope_evidence for p in group.primitives)
    group.scope_evidence = _assess_corner_brace_scope(
        group.key, tuple(sorted(group.handles)), leaves, scopes)
    with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner, \
            _CornerBraceRecognitionOperation(owner, scopes) as operation:
        _candidates, messages = operation.candidates(group, T)
        route = operation._roots[group.key]
        bodies = (tuple(b.signature for b in route.deferred.geometry.bodies)
                  if route.route == 'canonical' else ())
    return leaves, route, tuple(messages), root.dxf.handle, bodies


def off(document, *_):
    document.layers.get('C').off()


class HiddenLayerSourceTests(unittest.TestCase):
    def assert_rejected(self, outcome, text):
        _leaves, route, messages, handle, _bodies = outcome
        self.assertEqual('unresolved', route.route)
        message, = messages
        self.assertEqual((CODE, 'error', 'corner_brace', (handle,), ()),
                         (message.code, message.severity, message.role,
                          message.source_handles, message.member_ids))
        self.assertEqual(f'{text}（來源 {handle}）。', _project_problem_description(message))

    def test_whole_source_on_a_switched_off_layer_matches_the_visible_source(self):
        for kind in ('LINE', 'LWPOLYLINE', 'POLYLINE', 'INSERT', 'nested'):
            with self.subTest(kind=kind):
                shown = recognize(kind, lambda *_: None)
                hidden = recognize(kind, off)
                self.assertEqual({(True, ())}, {(l.visible, l.hidden_reasons) for l in shown[0]})
                self.assertEqual({(False, ('layer_off',))},
                                 {(l.visible, l.hidden_reasons) for l in hidden[0]})
                self.assertEqual('canonical', hidden[1].route)
                self.assertEqual((), hidden[2])
                self.assertEqual(shown[2], hidden[2])
                self.assertEqual(shown[4], hidden[4])
                self.assertEqual(0 if kind == 'LINE' else 1, len(hidden[4]))

    def test_partly_switched_off_source_is_rejected_whole(self):
        def change(document, _root, lines):
            lines[0].dxf.layer = 'C2'
            document.layers.get('C2').off()
        outcome = recognize('INSERT', change)
        self.assertEqual({True, False}, {l.visible for l in outcome[0]})
        self.assert_rejected(outcome, MIXED)

    def test_partly_switched_off_source_with_another_line_style_still_names_the_layer(self):
        def change(document, _root, lines):
            lines[0].dxf.layer = 'C2'
            lines[0].dxf.color = 6
            document.layers.get('C2').off()
        self.assert_rejected(recognize('INSERT', change), MIXED)

    def test_frozen_layer_is_rejected_even_when_also_switched_off(self):
        for also_off in (False, True):
            with self.subTest(also_off=also_off):
                def change(document, *_):
                    document.layers.get('C').freeze()
                    if also_off:
                        document.layers.get('C').off()
                outcome = recognize('nested', change)
                self.assertEqual({('layer_off', 'layer_frozen') if also_off else ('layer_frozen',)},
                                 {l.hidden_reasons for l in outcome[0]})
                self.assert_rejected(outcome, FROZEN)

    def test_invisible_entity_or_block_is_rejected_whether_or_not_the_layer_is_off(self):
        for target in ('line', 'block'):
            for layer_off in (False, True):
                with self.subTest(target=target, layer_off=layer_off):
                    def change(document, root, lines):
                        (lines[0] if target == 'line' else root).dxf.invisible = 1
                        if layer_off:
                            off(document)
                    self.assert_rejected(recognize('INSERT', change), INVISIBLE)

    def test_frozen_and_invisible_causes_are_both_named_in_order(self):
        def change(document, _root, lines):
            lines[0].dxf.layer = 'C2'
            document.layers.get('C2').freeze()
            lines[1].dxf.invisible = 1
        self.assert_rejected(recognize('INSERT', change), FROZEN + '。' + INVISIBLE)

    def test_a_block_on_a_switched_off_layer_hides_children_on_other_layers(self):
        def change(document, _root, lines):
            for line in lines:
                line.dxf.layer = 'C2'
            off(document)
        leaves, route, messages, _handle, bodies = recognize('INSERT', change)
        self.assertEqual({('C2', False, ('layer_off',))},
                         {(l.effective_layer, l.visible, l.hidden_reasons) for l in leaves})
        self.assertEqual(('canonical', (), 1), (route.route, messages, len(bodies)))

    def test_other_or_unprovable_reasons_keep_the_generic_text(self):
        def other_usage(document, _root, lines):
            lines[0].dxf.layer = 'W'
        def frozen_other_usage(document, root, lines):
            other_usage(document, root, lines)
            document.layers.get('C').freeze()
        def clipped(document, root, _lines):
            root.new_extension_dict()
        def frozen_clipped(document, root, lines):
            clipped(document, root, lines)
            document.layers.get('C').freeze()
        for change in (other_usage, frozen_other_usage, clipped, frozen_clipped):
            with self.subTest(change=change.__name__):
                self.assert_rejected(recognize('INSERT', change), GENERIC)

    def test_elevation_or_manual_protection_does_not_mask_the_frozen_layer(self):
        # Neither one causes this error for a visible source.
        for changes in ({'elevation_owner': None, 'elevation_status': 'unknown'},
                        {'authority': 'protected',
                         'protected_references': (('elevation_owner', 'manual'),)}):
            with self.subTest(changes=changes):
                shown = recognize('INSERT', lambda *_: None, **changes)
                self.assertEqual('canonical', shown[1].route)
                self.assertNotIn(CODE, {message.code for message in shown[2]})
                self.assert_rejected(
                    recognize('INSERT', lambda document, *_: document.layers.get('C').freeze(),
                              **changes), FROZEN)

    def test_unknown_cause_token_is_never_shown(self):
        message = ValidationMessage('error', CODE,
            'x; reason=visibility_unresolved; hidden=layer_frozen,new_token', 'corner_brace', ('A',))
        self.assertEqual(f'{GENERIC}（來源 A）。', _project_problem_description(message))
        self.assertEqual('角撐檢核錯誤', _problem_display_type(message))


class HiddenAssemblyTests(unittest.TestCase):
    def assess(self, hidden_count):
        _workflow, context, scopes, _original, group = fixture()
        scope, reasons = _corner_brace_assembly_context(group, scopes, context, tolerances=T)
        self.assertEqual((), reasons)
        leaves = tuple(p.scope_evidence for p in group.primitives)
        leaves = tuple(replace(leaf, visible=False, hidden_reasons=('layer_off',))
                       if index < hidden_count else leaf for index, leaf in enumerate(leaves))
        return len(leaves), _assess_corner_brace_scope(
            group.key, tuple(sorted(group.handles)), leaves, (scope,))

    def test_assembly_uses_the_same_whole_or_nothing_rule(self):
        count, shown = self.assess(0)
        self.assertGreater(count, 1)
        self.assertEqual((), shown.geometry_reasons)
        self.assertEqual((), self.assess(count)[1].geometry_reasons)
        self.assertIn('visibility_unresolved', self.assess(1)[1].geometry_reasons)


if __name__ == '__main__':
    unittest.main()
