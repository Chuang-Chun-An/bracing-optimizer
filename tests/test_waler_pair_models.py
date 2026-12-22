"""Source identity and lossless setting codec, independent of live Workflow."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import json
import unittest

from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.waler_pair_models import (
    WalerSourceReference, WalerPairDefinition, WalerPairSettings, WalerPairDraftChanges,
    parse_waler_pair_settings, serialize_waler_pair_settings,
)


def reference(handle='A', *, subject=None, usage='waler'):
    return WalerSourceReference((handle,), usage, subject)


def pair(first='A', second='B'):
    return WalerPairDefinition(reference(first), reference(second))


class WalerPairModelTests(unittest.TestCase):
    def test_normalized_unordered_identity_has_no_display_or_geometry_fields(self):
        a = WalerSourceReference((' b ', 'A', 'a'), 'waler')
        self.assertEqual(a.source_handles, ('A', 'B'))
        self.assertEqual(WalerPairDefinition(a, reference('C')), WalerPairDefinition(reference('C'), a))
        self.assertEqual(set(a.to_dict()), {'source_handles', 'usage', 'subject'})
        self.assertNotIn('WalerID', json.dumps(pair().to_dict()))
        with self.assertRaises(FrozenInstanceError):
            a.usage = 'waler_secondary'

    def test_same_parent_children_and_split_leaf_are_distinct(self):
        a = reference(subject=WalerSubjectKey.fresh('waler:A'))
        b = reference(subject=WalerSubjectKey.fresh('waler:A'))
        definition = WalerPairDefinition(a, b)
        self.assertNotEqual(a.identity, b.identity)
        self.assertEqual(WalerPairDefinition.from_dict(definition.to_dict()), definition)
        self.assertEqual(WalerSourceReference.from_dict(a.to_dict()), a)

    def test_invalid_and_contradictory_references_fail_closed(self):
        bad = [([], 'waler', None), ((), 'waler', None), ((None,), 'waler', None),
               (('A|B',), 'waler', None), (('A',), 'strut', None),
               (('A',), 'waler', WalerSubjectKey.fresh('waler:B'))]
        for args in bad:
            with self.subTest(args=args), self.assertRaises((ValueError, TypeError)):
                WalerSourceReference(*args)
        raw = reference().to_dict()
        for value in ({}, {**raw, 'member_id': 'W1'}, {**raw, 'subject': {}}, {**raw, 'source_handles': 'A'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                WalerSourceReference.from_dict(value)
        with self.assertRaises(ValueError):
            WalerPairDefinition(reference(), reference())
        with self.assertRaises(ValueError):
            WalerPairDefinition(reference(), reference(usage='waler_secondary'))
        with self.assertRaises(ValueError):
            WalerPairDefinition('W1', 'W2')

    def test_missing_block_and_legacy_suppression_do_not_create_manual_intentions(self):
        legacy = {'double_waler_state': {'version': 1, 'suppressed_assemblies': ['opaque']}}
        before = deepcopy(legacy)
        self.assertEqual(parse_waler_pair_settings(legacy), WalerPairSettings())
        self.assertEqual(legacy, before)

    def test_codec_roundtrip_keeps_orphans_exclusion_and_reverse_duplicate_structure(self):
        ab = pair().to_dict()
        reverse = {'first': ab['second'], 'second': ab['first']}
        raw = {'format_version': 1, 'manual_pairs': [ab, reverse, pair('missing', 'other').to_dict()],
               'excluded_auto_pairs': [ab]}
        data = parse_waler_pair_settings({'double_waler_settings': raw})
        self.assertFalse(data.quarantine.locked)
        self.assertEqual(len(data.manual_pairs), 2)
        self.assertEqual(serialize_waler_pair_settings(data), raw)
        # Mutating the caller's original or returned JSON does not mutate ownership.
        raw['manual_pairs'].clear()
        output = serialize_waler_pair_settings(data)
        self.assertEqual(len(output['manual_pairs']), 3)
        output['manual_pairs'].clear()
        self.assertEqual(len(serialize_waler_pair_settings(data)['manual_pairs']), 3)

    def test_unknown_and_corrupt_block_is_wholly_quarantined_and_lossless(self):
        for raw in (None, {'format_version': 9, 'opaque': [None, {'x': 1.25}]},
                    {'format_version': True, 'manual_pairs': [], 'excluded_auto_pairs': []},
                    {'format_version': 1, 'manual_pairs': [pair().to_dict(), None], 'excluded_auto_pairs': []},
                    {'format_version': 1, 'manual_pairs': [], 'excluded_auto_pairs': [pair().to_dict(), {}]}):
            before = deepcopy(raw)
            data = parse_waler_pair_settings({'double_waler_settings': raw})
            with self.subTest(raw=raw):
                self.assertTrue(data.quarantine.locked)
                self.assertEqual(data.manual_pairs, ())
                self.assertEqual(data.excluded_auto_pairs, ())
                self.assertEqual(serialize_waler_pair_settings(data), before)
                with self.assertRaises(ValueError):
                    data.with_intents(manual_pairs=(pair(),), excluded_auto_pairs=())
                with self.assertRaises(ValueError):
                    serialize_waler_pair_settings(replace(data, manual_pairs=(pair(),)))

    def test_potential_reference_conflicts_are_preserved_for_current_source_binding(self):
        # Runtime source binding, not the serializer, decides orphan occupancy.
        raw = {'format_version': 1, 'manual_pairs': [pair().to_dict(), pair('A', 'C').to_dict()],
               'excluded_auto_pairs': []}
        data = parse_waler_pair_settings({'double_waler_settings': raw})
        self.assertEqual(len(data.manual_pairs), 2)
        self.assertEqual(serialize_waler_pair_settings(data), raw)
        self.assertNotIn('valid', json.dumps(serialize_waler_pair_settings(data)))

    def test_pure_draft_intention_arithmetic_noop_and_committed_removal(self):
        baseline = WalerPairSettings()
        result = WalerPairDraftChanges(added=(pair(),), removed=(pair(),)).apply(baseline)
        self.assertEqual(result, baseline)
        committed = WalerPairSettings(manual_pairs=(pair(),))
        removed = WalerPairDraftChanges(removed=(pair(),)).apply(committed)
        self.assertEqual(removed.manual_pairs, ())
        self.assertEqual(removed.excluded_auto_pairs, (pair(),))
        restored = WalerPairDraftChanges(added=(pair(),)).apply(removed)
        self.assertEqual(restored.manual_pairs, (pair(),))
        self.assertEqual(restored.excluded_auto_pairs, (pair(),))
        self.assertEqual(committed.manual_pairs, (pair(),))


if __name__ == '__main__':
    unittest.main()
