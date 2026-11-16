"""Double-Waler source geometry boundaries and representation invariance."""
from dataclasses import replace
import math
import unittest

from dxf_import.double_waler_recognition import _child, recognize_double_waler
from dxf_import.models import GeometryTolerances
from dxf_import.waler_loose_line_recognition import LooseLineSource


def rails(offsets, *, length=20000.0):
    return tuple(LooseLineSource(str(index), ((0.0, value), (length, value)),
                                 (f"H{index}",), scope="one-existing-group")
                 for index, value in enumerate(offsets))


class DoubleWalerGeometryTests(unittest.TestCase):
    def test_y05_dimensions_use_whole_828_not_local_442(self):
        source = rails((7972., 8179., 8386., 8593., 8800.), length=78000.)
        source = tuple(replace(line, line=tuple((x - 39000., y) for x, y in line.line))
                       for line in source)
        result = recognize_double_waler(source)
        self.assertTrue(result.accepted, result)
        self.assertEqual(result.width_mm, 828.)
        self.assertEqual(result.gap_mm, 0.)
        self.assertEqual([child.source_width for child in result.children], [414., 414.])
        self.assertEqual(result.symmetry_axis, ((-39000., 8386.), (39000., 8386.)))
        self.assertEqual(result.seam, source[2].line)
        self.assertEqual([child.axis for child in result.children],
                         [((-39000., 8179.), (39000., 8179.)),
                          ((-39000., 8593.), (39000., 8593.))])

    def test_trigger_includes_700(self):
        for width, expected in ((699.999, False), (700., True), (700.001, True)):
            with self.subTest(width=width):
                result = recognize_double_waler(rails((0., width / 2, width)))
                self.assertEqual(result.triggered, expected)
                self.assertEqual(result.accepted, expected)
                self.assertAlmostEqual(result.width_mm, width)

    def test_gap_includes_50_and_does_not_snap_50_001(self):
        for gap, accepted in ((0.1, True), (50., True), (50.001, False)):
            with self.subTest(gap=gap):
                result = recognize_double_waler(rails((0., 207., 414.,
                                                      414. + gap, 621. + gap, 828. + gap)))
                self.assertEqual(result.accepted, accepted, result)
                if accepted:
                    self.assertAlmostEqual(result.gap_mm, gap)
                    self.assertIsNone(result.seam)

    def test_child_upper_width_boundary(self):
        for width, accepted in ((467., True), (467.001, False)):
            with self.subTest(width=width):
                result = recognize_double_waler(rails((0., width / 2, width,
                                                      width * 1.5, width * 2)))
                self.assertEqual(result.accepted, accepted, result)

    def test_each_child_width_uses_inclusive_250_and_467_independently(self):
        # A 250+250 group does not meet the separate 700 routing gate. Check
        # child qualification itself, rather than weakening that group gate.
        for width, accepted in ((249.999, False), (250., True),
                                (467., True), (467.001, False)):
            with self.subTest(width=width):
                source = rails((0., width / 2, width))
                child = _child(source, source[0], source[-1], GeometryTolerances())
                self.assertEqual(child is not None, accepted)

    def test_nonequivalent_maximum_matching_cannot_pick_one_nearby_rail(self):
        result = recognize_double_waler(rails((0., 207., 207.4, 414., 621., 828.)))
        self.assertTrue(result.triggered)
        self.assertFalse(result.accepted)
        self.assertEqual(result.problem_code, "DOUBLE_WALER_SYMMETRY_AMBIGUOUS")

    def test_equally_supported_different_principal_axes_are_ambiguous(self):
        horizontal = rails((0., 207., 414., 621., 828.), length=828.)
        vertical = tuple(replace(line, key="v" + line.key, handles=("V" + line.key,),
                                 line=tuple((y, x) for x, y in line.line))
                         for line in horizontal)
        result = recognize_double_waler((*horizontal, *vertical))
        self.assertTrue(result.triggered)
        self.assertFalse(result.accepted)
        self.assertEqual(result.problem_code, "DOUBLE_WALER_DECOMPOSITION_AMBIGUOUS")

    def test_incomplete_inner_rail_cannot_prove_a_full_seam(self):
        source = list(rails((0., 207., 414., 621., 828.)))
        source[2] = replace(source[2], line=((6., 414.), (20000., 414.)))
        result = recognize_double_waler(source)
        self.assertFalse(result.accepted)

    def test_full_length_taper_is_not_accepted_as_parallel_members(self):
        source = list(rails((0., 207., 414., 621., 828.)))
        source[-1] = replace(source[-1], line=((0., 828.), (20000., 831.)))
        result = recognize_double_waler(source)
        self.assertFalse(result.accepted)

    def test_one_wide_member_with_only_a_centerline_is_not_two(self):
        result = recognize_double_waler(rails((0., 600., 1200.)))
        self.assertTrue(result.triggered)
        self.assertFalse(result.accepted)
        self.assertEqual(result.problem_code, "DOUBLE_WALER_DECOMPOSITION_UNRESOLVED")

    def test_short_axis_detail_cannot_prove_a_seam(self):
        source = rails((0., 207., 621., 828.))
        detail = LooseLineSource("short", ((9000., 414.), (11000., 414.)),
                                 ("SHORT",), scope="one-existing-group")
        result = recognize_double_waler((*source, detail))
        self.assertTrue(result.triggered)
        self.assertFalse(result.accepted)

    def test_symmetry_band_cannot_become_an_on_axis_seam(self):
        result = recognize_double_waler(rails((0., 207., 414.5, 621., 828.)))
        self.assertTrue(result.triggered)
        self.assertFalse(result.accepted)
        self.assertIsNone(result.seam)

    def test_source_permutation_and_any_line_reversal_keep_same_outcome(self):
        source = rails((0., 207., 414., 621., 828.))
        expected = recognize_double_waler(source)
        for index in range(len(source)):
            with self.subTest(index=index):
                variant = tuple(replace(item, line=tuple(reversed(item.line)))
                                if position == index else item
                                for position, item in enumerate(source))
                self.assertEqual(recognize_double_waler(tuple(reversed(variant))), expected)

    def test_duplicate_geometry_has_one_symmetry_vote(self):
        source = rails((0., 207., 414., 621., 828.))
        duplicate = replace(source[2], key="duplicate", handles=("OTHER",),
                            line=tuple(reversed(source[2].line)))
        result = recognize_double_waler((*source, duplicate))
        self.assertTrue(result.accepted, result)
        self.assertEqual(result.support_count, 5)
        for child in result.children:
            self.assertIn("duplicate", child.source_keys)

    def test_near_vertical_children_and_faces_follow_one_group_direction(self):
        from dxf_import.geometry import _dot, _vector
        source = tuple(LooseLineSource(str(i), ((x, 0.), (x + delta, 20000.)),
                                       (f"H{i}",), scope="one-existing-group")
                       for i, (x, delta) in enumerate(zip(
                           (0., 207., 414., 621., 828.), (-1e-8, 1e-8, 0., -1e-8, 1e-8))))
        expected = recognize_double_waler(source)
        self.assertTrue(expected.accepted, expected)
        for child in expected.children:
            for line in (child.axis, *child.outer_faces):
                self.assertGreater(_dot(_vector(*line), _vector(*expected.symmetry_axis)), 0.)
        for index in range(len(source)):
            variant = tuple(replace(item, line=tuple(reversed(item.line))) if position == index else item
                            for position, item in enumerate(source))
            self.assertEqual(recognize_double_waler(tuple(reversed(variant))), expected)

    def test_short_protrusion_does_not_inflate_trigger_width(self):
        source = rails((0., 207., 414., 621., 828.))
        detail = LooseLineSource("detail", ((0., 2000.), (10., 2000.)),
                                 ("DETAIL",), scope="one-existing-group")
        result = recognize_double_waler((*source, detail))
        self.assertTrue(result.accepted, result)
        self.assertEqual(result.width_mm, 828.)

    def test_rotation_translation_keep_physical_children_and_width(self):
        source = rails((0., 207., 414., 621., 828.))
        angle = math.radians(31.)

        def transform(point):
            x, y = point
            return (x * math.cos(angle) - y * math.sin(angle) + 70000.,
                    x * math.sin(angle) + y * math.cos(angle) - 40000.)

        moved = tuple(replace(item, line=tuple(transform(point) for point in reversed(item.line)))
                      for item in reversed(source))
        result = recognize_double_waler(moved)
        self.assertTrue(result.accepted, result)
        self.assertAlmostEqual(result.width_mm, 828.)
        for child, offset in zip(result.children, (207., 621.)):
            self.assertAlmostEqual(child.source_width, 414.)
            for actual, expected in zip(child.axis, (transform((0., offset)), transform((20000., offset)))):
                self.assertAlmostEqual(actual[0], expected[0])
                self.assertAlmostEqual(actual[1], expected[1])

    def test_different_scopes_cannot_supply_a_double(self):
        source = rails((0., 414., 828.))
        source = tuple(replace(item, scope=item.key) for item in source)
        result = recognize_double_waler(source)
        self.assertFalse(result.accepted)
        self.assertFalse(result.triggered)

    def test_nonfinite_geometry_is_not_used(self):
        source = rails((0., 414., 828.))
        bad = replace(source[0], line=((float("nan"), 0.), (20000., 0.)))
        result = recognize_double_waler((bad, *source[1:]))
        self.assertFalse(result.accepted)
        self.assertEqual(result.problem_code, "DOUBLE_WALER_NON_FINITE")


if __name__ == "__main__":
    unittest.main()
