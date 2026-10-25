import unittest

from bracing_optimizer.domain.auxiliary_constraints import (
    AuxiliaryGeometryPolicy, CornerAttachmentHost, beam_host_contacts, choose_corner_attachment,
    finite_perpendicular_contact, joist_pair_spacing_is_eligible, joist_column_midpoint_is_eligible,
)


class AuxiliaryGeometryTests(unittest.TestCase):
    def test_generic_path_keeps_the_first_physical_contact_before_station_aggregation(self):
        path = ((-1000., 1000.5), (1000., 1000.5), (1000., 1000.), (-1000., 1000.))
        contacts, overlap = beam_host_contacts(path, ((0., 0.), (0., 5000.)))
        self.assertFalse(overlap)
        self.assertEqual(tuple(contact.station_mm for contact in contacts), (1000.5,))

    def test_bim_face_contact_preserves_source_endpoint_and_never_uses_generic_gap_fallback(self):
        subject, host = ((0., 0.), (1000., 0.)), ((1200., -1000.), (1200., 1000.))
        self.assertIsNone(finite_perpendicular_contact(subject, host))
        self.assertEqual(beam_host_contacts(subject, host)[0], ())
        contacts, _ = beam_host_contacts(subject, host, kind='bim_pair', host_width_mm=400.)
        self.assertEqual(len(contacts), 1)
        self.assertEqual((contacts[0].source_contact_point, contacts[0].point), ((1000., 0.), (1200., 0.)))
        self.assertEqual(contacts[0].method, 'endpoint_face_contact')

    def test_existing_pair_boundaries_are_inclusive_and_not_configurable_as_source_metadata(self):
        for value, expected in ((513., True), (523., True), (512.999, False), (523.001, False)):
            self.assertEqual(joist_pair_spacing_is_eligible(value), expected)
        self.assertTrue(joist_column_midpoint_is_eligible(0., 518., 261.))
        self.assertFalse(joist_column_midpoint_is_eligible(0., 518., 261.001))
        with self.assertRaises(ValueError):
            AuxiliaryGeometryPolicy(joist_pair_spacing_tolerance_mm=6.)

    def test_corner_uses_original_finite_distance_and_whole_mm_projection(self):
        host = CornerAttachmentHost('S1', ((0., 0.), (5000., 0.)),
                                     (('from', 'W1', ((0., -2000.), (0., 2000.))),))
        attachment = choose_corner_attachment(((250., 1000.), (1000., 0.)), (host,))
        self.assertEqual((attachment.endpoint, attachment.direction, attachment.length_mm), ('from', 'end', 1000))
        self.assertIsNone(choose_corner_attachment(((250.001, 1000.), (1000., 0.)), (host,)))
