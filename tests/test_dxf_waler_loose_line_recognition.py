from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import math
import itertools
import unittest

from dxf_import.models import GeometryTolerances
from dxf_import.material_recognition import recognize_material_spec_from_width
from dxf_import.waler_loose_line_recognition import (
    DEFAULT_WALER_LOOSE_LINE_POLICY, LooseLineSource,
    measure_loose_line_pair,
    supporting_line_is_eligible, waler_loose_policy_signature,
    match_symmetry_support, NormalizedMatchingOutcome,
    recognize_loose_walers,
)


def source(key: str, y: float, start: float = 0.0, end: float = 20000.0,
           **kwargs) -> LooseLineSource:
    return LooseLineSource(key, ((start, y), (end, y)), (key,), **kwargs)


class LooseLineQualificationTests(unittest.TestCase):
    def test_axis_of_ambiguous_component_cannot_be_absorbed_by_crossing_waler(self):
        horizontal = tuple(source(str(index), y, end=200) for index, y in enumerate((-175, 175, -100, -100.7, 100, 0)))
        vertical = (LooseLineSource("V1", ((0, 0), (0, 1000)), ("V1",)),
                    LooseLineSource("V2", ((350, 0), (350, 1000)), ("V2",)))
        outcome = recognize_loose_walers((*horizontal, *vertical))
        self.assertEqual(len(outcome.walers), 1)
        self.assertEqual(outcome.walers[0].source_keys, ("V1", "V2"))
        self.assertIn("5", outcome.unassigned_source_keys)
        self.assertTrue(any(problem.code == "WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS"
                            and "5" in problem.source_keys for problem in outcome.problems))

    def test_normalized_remaining_principal_lines_are_direction_invariant(self):
        sources = tuple(source(str(index), y) for index, y in enumerate((0, 12, 169, 181, 338, 350, 450)))
        first = recognize_loose_walers(sources)
        reversed_lines = tuple(replace(item, line=tuple(reversed(item.line))) for item in reversed(sources))
        second = recognize_loose_walers(reversed_lines)
        self.assertEqual(first.walers[0].normalized_outcome, second.walers[0].normalized_outcome)

    def test_coincident_independent_subjects_do_not_merge_via_duplicate_tracks(self):
        sources = (source("A", 0, allowed_with=frozenset(("A", "B"))),
                   source("B", 350, allowed_with=frozenset(("A", "B"))),
                   source("C", 0, allowed_with=frozenset(("C", "D"))),
                   source("D", 350, allowed_with=frozenset(("C", "D"))))
        outcome = recognize_loose_walers(sources)
        self.assertEqual({winner.major_source_keys for winner in outcome.walers}, {("A", "B"), ("C", "D")})
        self.assertFalse(outcome.problems)

    def test_policy_is_frozen_and_separate_from_shared_tolerances(self):
        with self.assertRaises(FrozenInstanceError):
            DEFAULT_WALER_LOOSE_LINE_POLICY.endpoint_alignment_mm = 50.0
        self.assertEqual(waler_loose_policy_signature(), (1, 5.0, 1.0, 1.0, 250.0, 467.0))
        self.assertEqual(GeometryTolerances().endpoint_tolerance_mm, 50.0)

    def test_width_boundaries_and_nonstandard_width(self):
        for width, accepted in ((249.999, False), (250.0, True), (370.0, True),
                                (467.0, True), (467.001, False)):
            with self.subTest(width=width):
                measured = measure_loose_line_pair(source("A", 0), source("B", width))
                self.assertEqual(measured.accepted, accepted)
                self.assertEqual(measured.width_mm, width)

    def test_each_endpoint_is_checked_including_equality(self):
        first = source("A", 0)
        for start, end, accepted in ((5.0, 19995.0, True), (5.001, 19995.0, False),
                                     (5.0, 19994.999, False), (100.0, 20100.0, False)):
            with self.subTest(start=start, end=end):
                measured = measure_loose_line_pair(first, source("B", 350, start, end))
                self.assertEqual(measured.accepted, accepted)

    def test_material_changes_only_affect_downstream_material_matching(self):
        first, second = source("A", 0), source("B", 370)
        baseline = measure_loose_line_pair(first, second)
        for rows in ((), ({"Usage": "圍令", "Spec": "RC"},),
                     ({"Usage": "圍令", "Spec": "H350x350"},),
                     ({"Usage": "圍令", "Spec": "H370x370"},)):
            spec = recognize_material_spec_from_width(baseline.width_mm, "圍令", rows)
            self.assertEqual(spec, "H370x370" if rows and rows[0]["Spec"] == "H370x370" else "")
            self.assertEqual(measure_loose_line_pair(first, second), baseline)

    def test_spacing_variation_is_strict(self):
        # Symmetric slopes have an exactly horizontal common direction.
        for drift, accepted in ((1.0, True), (1.001, False)):
            first = replace(source("A", 0), line=((0.0, 0.0), (20000.0, -drift / 2)))
            second = replace(source("B", 350), line=((0.0, 350.0), (20000.0, 350.0 + drift / 2)))
            with self.subTest(drift=drift):
                self.assertEqual(measure_loose_line_pair(first, second).accepted, accepted)

    def test_crossing_nonfinite_and_short_lines_are_rejected(self):
        bad = (replace(source("B", 350), line=((0.0, 350.0), (20000.0, -350.0))),
               source("B", math.nan), source("B", 350, end=99.0))
        for line in bad:
            self.assertFalse(measure_loose_line_pair(source("A", 0), line).accepted)

    def test_source_boundaries_and_existing_integration_eligibility(self):
        first = source("A", 0)
        for changes in ({"layer": "OTHER"}, {"usage": "waler_secondary"},
                        {"usage": "strut"}, {"scope": "another_assembly"},
                        {"root_type": "INSERT"}, {"allowed_with": frozenset()}):
            with self.subTest(changes=changes):
                measured = measure_loose_line_pair(first, source("B", 350, **changes))
                self.assertEqual((measured.accepted, measured.reason), (False, "source_integration"))

    def test_pairwise_checks_do_not_use_chain_alignment(self):
        lines = (source("A", 0), source("B", 300, 4, 20004), source("C", 450, 8, 20008))
        accepted = {(first.key, second.key) for first, second in itertools.combinations(lines, 2)
                    if measure_loose_line_pair(first, second).accepted}
        self.assertEqual(accepted, {("A", "B")})

    def test_full_span_support_versus_local_detail(self):
        pair = measure_loose_line_pair(source("A", -175), source("B", 175))
        self.assertTrue(supporting_line_is_eligible(source("CENTER", 0), pair))
        self.assertTrue(supporting_line_is_eligible(source("BOUNDARY", 0, 5, 19995), pair))
        self.assertFalse(supporting_line_is_eligible(source("START_BAD", 0, 5.001), pair))
        self.assertFalse(supporting_line_is_eligible(source("END_BAD", 0, end=19994.999), pair))
        self.assertFalse(supporting_line_is_eligible(source("DETAIL", 0, 9500, 10500), pair))

    def test_rotation_reversal_and_translation_preserve_pair_measurement(self):
        lines = (source("A", -175), source("B", 175, 3, 19998))
        baseline = measure_loose_line_pair(*lines)
        angle = math.radians(37)
        def transform(point):
            x, y = point
            return (x * math.cos(angle) - y * math.sin(angle) + 1391891,
                    x * math.sin(angle) + y * math.cos(angle) + 320130)
        transformed = tuple(replace(line, line=tuple(transform(p) for p in reversed(line.line)))
                            for line in reversed(lines))
        measured = measure_loose_line_pair(*transformed)
        self.assertTrue(measured.accepted)
        self.assertAlmostEqual(measured.width_mm, baseline.width_mm, places=6)
        self.assertAlmostEqual(measured.start_difference_mm, baseline.start_difference_mm, places=6)
        self.assertAlmostEqual(measured.end_difference_mm, baseline.end_difference_mm, places=6)


class LooseLineSymmetryMatchingTests(unittest.TestCase):
    def support(self, offsets):
        lines = (source("LOW", -175), source("HIGH", 175),
                 *(source(f"I{index}", offset) for index, offset in enumerate(offsets)))
        pair = measure_loose_line_pair(lines[0], lines[1])
        return match_symmetry_support(lines, pair)

    def test_all_eligible_edges_and_equivalent_maximum_matchings(self):
        support = self.support((-100.0, -100.7, 99.8, 100.5))
        self.assertEqual(len(support.edges), 5)  # outer pair plus complete interior K2,2
        self.assertEqual(support.matched_pair_count, 3)
        self.assertEqual(support.support_count, 6)
        self.assertFalse(support.pairing_ambiguous)
        self.assertEqual(len(support.supported_source_keys), 6)

    def test_nearest_greedy_would_lose_a_pair(self):
        support = self.support((-100.0, -100.7, 99.0, 100.5))
        self.assertEqual(support.matched_pair_count, 3)
        self.assertEqual(support.support_count, 6)
        self.assertFalse(support.pairing_ambiguous)

    def test_different_supported_sets_are_pairing_ambiguity(self):
        support = self.support((-100.0, -100.7, 100.0))
        self.assertEqual(support.support_count, 4)
        self.assertTrue(support.pairing_ambiguous)
        self.assertNotEqual(*support.supported_sets)
        self.assertEqual(support.supported_source_keys, ())

    def test_axis_line_only_counts_once_and_duplicates_retain_provenance(self):
        lines = (source("LOW", -175), source("HIGH", 175), source("CENTER", 0),
                 source("CENTER_COPY", 0))
        support = match_symmetry_support(lines, measure_loose_line_pair(*lines[:2]))
        self.assertEqual(support.matched_pair_count, 1)
        self.assertEqual(len(support.axis_indices), 1)
        self.assertEqual(support.support_count, 3)
        self.assertEqual(set(support.supported_source_keys), {line.key for line in lines})

    def test_short_center_detail_does_not_supply_an_axis_vote(self):
        lines = (source("LOW", -175), source("HIGH", 175), source("DETAIL", 0, 9500, 10500))
        support = match_symmetry_support(lines, measure_loose_line_pair(*lines[:2]))
        self.assertEqual(support.support_count, 2)
        self.assertEqual(support.axis_indices, ())

    def test_mirror_error_includes_one_but_not_one_point_zero_zero_one(self):
        for right, votes in ((101.0, 4), (101.001, 2)):
            with self.subTest(right=right):
                self.assertEqual(self.support((-100.0, right)).support_count, votes)

    def test_axis_band_is_not_the_symmetry_error(self):
        self.assertEqual(self.support((0.4,)).support_count, 2)

    def test_mirror_relationship_is_checked_over_the_full_principal_interval(self):
        for excess, count in ((1.0, 4), (1.001, 2)):
            lines = (source("LOW", -175), source("HIGH", 175), source("LEFT", -100),
                     replace(source("RIGHT", 100), line=((0.0, 100 - excess), (20000.0, 100 + excess))))
            support = match_symmetry_support(lines, measure_loose_line_pair(*lines[:2]))
            self.assertEqual(support.support_count, count)

    def test_all_source_permutations_preserve_count_and_ambiguity(self):
        lines = (source("LOW", -175), source("HIGH", 175), source("L1", -100),
                 source("L2", -100.7), source("R1", 99.8), source("R2", 100.5))
        pair = measure_loose_line_pair(*lines[:2])
        for order in itertools.permutations(lines):
            support = match_symmetry_support(order, pair)
            self.assertEqual(support.support_count, 6)
            self.assertFalse(support.pairing_ambiguous)
            self.assertEqual(set(support.supported_source_keys), {line.key for line in lines})

    def test_normalization_compares_ownership_remaining_and_competition(self):
        rails = (source("LOW", -175).line, source("HIGH", 175).line)
        baseline = NormalizedMatchingOutcome(frozenset(rails), rails, (("W", ("A", "B")),),
                                             (), frozenset(), ())
        self.assertEqual(baseline, replace(baseline))
        alternatives = (replace(baseline, major_ownership=(("W", ("A",)),)),
                        replace(baseline, detail_ownership=(("W", ("DETAIL",)),)),
                        replace(baseline, remaining_principal_lines=frozenset((source("OTHER", 100).line,))),
                        replace(baseline, competition_facts=(("W", "OTHER"),)))
        for alternate in alternatives:
            self.assertNotEqual(baseline, alternate)


class LooseLineSelectionTests(unittest.TestCase):
    def test_six_symmetric_lines_win_over_a_wider_neighbour(self):
        lines = tuple(source(str(i), offset) for i, offset in enumerate((0, 12, 169, 181, 338, 350, 450)))
        result = recognize_loose_walers(lines)
        self.assertEqual(len(result.walers), 1)
        winner = result.walers[0]
        self.assertEqual(winner.pair.width_mm, 350)
        self.assertEqual(winner.symmetry.support_count, 6)
        self.assertEqual(winner.method, "loose_line_symmetry")
        self.assertEqual(set(winner.major_source_keys), {str(i) for i in range(6)})
        self.assertEqual(result.unassigned_source_keys, ("6",))

    def test_equally_supported_axes_remain_blocked(self):
        lines = tuple(source(str(i), offset) for i, offset in enumerate((0, 100, 200, 300, 400, 500)))
        result = recognize_loose_walers(lines)
        self.assertEqual(result.walers, ())
        self.assertEqual(result.problems[0].code, "WALER_LOOSE_SYMMETRY_AMBIGUOUS")

    def test_pairing_ambiguity_does_not_fall_back_to_widest(self):
        lines = tuple(source(str(i), offset) for i, offset in enumerate((-175, 175, -100, -100.7, 100)))
        result = recognize_loose_walers(lines)
        self.assertEqual(result.walers, ())
        self.assertEqual(result.problems[0].code, "WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS")

    def test_equivalent_maximum_matchings_normalize_to_one_waler(self):
        lines = tuple(source(str(i), offset) for i, offset in enumerate((-175, 175, -100, -100.7, 99.8, 100.5)))
        result = recognize_loose_walers(lines)
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(result.walers[0].symmetry.support_count, 6)
        self.assertEqual(result.problems, ())

    def test_two_lines_use_widest_without_endplates(self):
        result = recognize_loose_walers((source("A", 0), source("B", 450)))
        self.assertEqual(result.walers[0].method, "loose_line_widest")
        self.assertEqual(result.walers[0].pair.width_mm, 450)
        self.assertEqual(result.problems, ())

    def test_no_symmetry_selects_unique_widest(self):
        result = recognize_loose_walers((source("A", 0), source("B", 310), source("C", 450)))
        self.assertEqual(result.walers[0].pair.width_mm, 450)
        self.assertEqual(result.walers[0].method, "loose_line_widest")
        self.assertEqual(result.unassigned_source_keys, ("B",))

    def test_equal_widest_pairs_without_symmetry_are_ambiguous(self):
        result = recognize_loose_walers((source("A", 0), source("B", 350), source("C", 700)))
        self.assertEqual(result.walers, ())
        self.assertEqual(result.problems[0].code, "WALER_LOOSE_WIDEST_AMBIGUOUS")

    def test_six_supports_win_over_a_four_support_axis(self):
        lines = tuple(source(str(i), offset) for i, offset in enumerate((0, 12, 100, 169, 181, 338, 350, 450)))
        result = recognize_loose_walers(lines)
        self.assertTrue(any(hypothesis.support_count == 4 for hypothesis in result.hypotheses))
        self.assertEqual(result.walers[0].symmetry.support_count, 6)
        self.assertEqual(result.walers[0].pair.width_mm, 350)

    def test_two_independent_components_are_both_retained(self):
        lines = (source("A", 0), source("B", 350), source("C", 1000), source("D", 1350))
        result = recognize_loose_walers(lines)
        self.assertEqual(len(result.walers), 2)
        self.assertEqual(result.problems, ())

    def test_direct_endplates_are_details_only_after_competition(self):
        lines = (source("A", 0), source("B", 350),
                 replace(source("START", 0), line=((0.0, 0.0), (0.0, 350.0))),
                 replace(source("END", 0), line=((20000.0, 0.0), (20000.0, 350.0))))
        result = recognize_loose_walers(lines)
        self.assertEqual(len(result.walers), 1)
        self.assertEqual(set(result.walers[0].detail_source_keys), {"START", "END"})
        self.assertEqual(result.unassigned_source_keys, ())

    def test_corridor_containment_alone_does_not_absorb_local_line(self):
        lines = (source("A", -175), source("B", 175), source("CENTER", 0),
                 source("DETAIL", 100, 9500, 10500))
        result = recognize_loose_walers(lines)
        self.assertEqual(result.walers[0].symmetry.support_count, 3)
        self.assertEqual(result.unassigned_source_keys, ("DETAIL",))
        self.assertEqual(result.walers[0].detail_source_keys, ())

    def test_short_interior_major_pair_participates_before_selection(self):
        lines = (source("A", -175), source("B", 175), source("CENTER", 0),
                 source("SHORT_A", -150, 9500, 10500), source("SHORT_B", 150, 9500, 10500))
        result = recognize_loose_walers(lines)
        self.assertEqual(len(result.competition_sets), 1)
        self.assertTrue(any({pair.first.key, pair.second.key} == {"SHORT_A", "SHORT_B"}
                            for pair in result.measurements if pair.accepted))
        self.assertEqual(set(result.unassigned_source_keys), {"SHORT_A", "SHORT_B"})
        self.assertEqual(result.walers[0].symmetry.support_count, 3)

    def test_single_or_collinear_chain_is_an_error_source(self):
        for lines in ((source("A", 0),), (source("A", 0, 0, 1000), source("B", 0, 1000, 2000))):
            result = recognize_loose_walers(lines)
            self.assertEqual(result.walers, ())
            self.assertEqual(set(result.unassigned_source_keys), {line.key for line in lines})

    def test_source_order_and_rotated_geometry_preserve_winner(self):
        lines = tuple(source(str(i), offset) for i, offset in enumerate((0, 12, 169, 181, 338, 350, 450)))
        for order in (lines, tuple(reversed(lines)), lines[3:] + lines[:3]):
            angle = math.radians(23)
            def transform(point):
                x, y = point
                return (x * math.cos(angle) - y * math.sin(angle) + 10000,
                        x * math.sin(angle) + y * math.cos(angle) - 20000)
            rotated = tuple(replace(line, line=tuple(transform(p) for p in reversed(line.line))) for line in order)
            result = recognize_loose_walers(rotated)
            self.assertEqual(len(result.walers), 1)
            self.assertAlmostEqual(result.walers[0].pair.width_mm, 350, places=6)
            self.assertEqual(result.walers[0].symmetry.support_count, 6)
            self.assertEqual(result.unassigned_source_keys, ("6",))


if __name__ == "__main__":
    unittest.main()
