from dataclasses import asdict, replace
import unittest

from dxf_import.block_member_recognition import WalerSpanReference
from dxf_import.elevation_context import ElevationContext
from dxf_import.member_elevations import ElevationRecord
from dxf_import.recognition import _Candidate, _build_waler_span_context
from dxf_import.waler_identity import WalerSubjectKey


class WalerSpanElevationIdentityTests(unittest.TestCase):
    def setUp(self):
        self.first = WalerSubjectKey('waler:A', '705d52a3-04bc-510a-b3e8-bf35d038d8c9')
        self.second = WalerSubjectKey('waler:A', 'ccb3a88e-9055-5797-a04e-843f58825d7b')
        self.reference = WalerSpanReference(('A',), ((0., 0.), (2000., 0.)), waler_subject=self.first)
        self.records = tuple(ElevationRecord(key.identity, 'waler', 'waler:A', 'primary_support', value)
                             for key, value in ((self.first, 0), (self.second, 100)))

    def test_span_keeps_exact_child_and_never_reads_parent_or_partner(self):
        context = ElevationContext((*self.records,
            ElevationRecord('waler:A', 'waler', 'waler:A', 'primary_support', 900)))
        before = asdict(self.reference)
        self.assertEqual(context.identity('waler', self.reference), self.first.identity)
        self.assertEqual(context.reading('waler', self.reference).value_mm, 0)
        partner = replace(self.reference, waler_subject=self.second)
        self.assertEqual(context.reading('waler', partner).value_mm, 100)
        self.assertFalse(context.compatible('waler', self.reference, 'waler', partner))
        self.assertEqual(asdict(self.reference), before)
        self.assertNotIn('split_subject', before)  # No new durable field.

    def test_missing_review_disabled_and_unavailable_child_do_not_borrow_value(self):
        for records in ((self.records[1],),
                        (replace(self.records[0], status='requires_review'), self.records[1]),
                        (replace(self.records[0], status='disabled'), self.records[1])):
            with self.subTest(records=records):
                value = ElevationContext(records).reading('waler', self.reference)
                self.assertIsNone(value.value_mm)
                self.assertTrue(value.requires_review)
        value = ElevationContext(self.records, unavailable_subjects=frozenset({self.first.identity})).reading(
            'waler', self.reference)
        self.assertIsNone(value.value_mm)

    def test_foreign_child_is_rejected_not_rebound_to_handles(self):
        with self.assertRaises(ValueError):
            replace(self.reference, waler_subject=WalerSubjectKey('waler:B', self.first.node_id))

    def test_unsplit_reference_retains_original_root_reading(self):
        reference = replace(self.reference, waler_subject=None)
        context = ElevationContext((ElevationRecord('waler:A', 'waler', 'waler:A', 'primary_support', -4000),))
        self.assertEqual(context.identity('waler', reference), 'waler:A')
        self.assertEqual(context.reading('waler', reference).value_mm, -4000)

    def test_actual_candidate_snapshot_passes_child_to_elevation_reader(self):
        candidate = _Candidate((0., 0.), (2000., 0.), 'parallel_edges_midline', True,
                               350., 1., 'W', {'A'}, {'INSERT'}, [], {'waler:A'}, [],
                               split_subject=self.first)
        reference, = _build_waler_span_context((candidate,))
        self.assertEqual(reference.waler_subject, self.first)
        self.assertEqual(ElevationContext(self.records).reading('waler', reference).value_mm, 0)
