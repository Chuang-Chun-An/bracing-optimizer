from dataclasses import fields
from itertools import combinations
import math
import random
import unittest

from dxf_import.corner_brace_recognition import (
    CornerBraceSourceSegment,
    assess_corner_brace_relationship,
    build_corner_brace_body_hypotheses,
    build_corner_brace_rail_tracks,
    canonical_direction,
    canonical_normal,
    _corner_brace_finite_window_member_sets,
    _angle_difference_deg,
    _dot,
    _length,
)
from dxf_import.models import (
    CornerBraceBodyGeometryEvidence,
    GeometryTolerances,
)


def _source(identifier, start, end):
    return CornerBraceSourceSegment(identifier, identifier.split(":")[0], (start, end))


def _track_window_keys(tracks):
    return {
        (track.canonical_direction, frozenset(fragment.id for fragment in track.fragments))
        for track in tracks
    }


def _exhaustive_maximal_window_keys(sources, settings):
    """Small test oracle; production must not enumerate the power set."""

    finite = tuple(source for source in sources if _length(*source.line) > 1e-9)
    eligible = tuple(
        source
        for source in finite
        if _length(*source.line) >= settings.minimum_component_length_mm
    )
    valid = set()
    for count in range(1, len(finite) + 1):
        for members in combinations(finite, count):
            direction_sources = tuple(
                source
                for source in eligible
                if all(
                    _angle_difference_deg(source.line, member.line)
                    <= settings.parallel_angle_tolerance_deg + 1e-9
                    for member in members
                )
            )
            if not direction_sources:
                continue
            representative = min(
                direction_sources,
                key=lambda source: (-_length(*source.line), source.id),
            )
            direction = canonical_direction(representative.line)
            if direction is None:
                continue
            normal = canonical_normal(direction)
            offsets = tuple(
                _dot(point, normal)
                for source in members
                for point in source.line
            )
            if max(offsets) - min(offsets) <= settings.collinear_tolerance_mm:
                valid.add((direction, frozenset(source.id for source in members)))
    return {
        item
        for item in valid
        if not any(
            item[0] == other[0] and item[1] < other[1]
            for other in valid
        )
    }


def _legacy_valid_window_keys(sources, settings):
    """Test-only characterization of valid tracks emitted before B1."""

    finite = tuple(source for source in sources if _length(*source.line) > 1e-9)
    eligible = tuple(
        source
        for source in finite
        if _length(*source.line) >= settings.minimum_component_length_mm
    )
    valid = set()
    for seed in eligible:
        direction = canonical_direction(seed.line)
        normal = canonical_normal(direction)
        projected = sorted(
            (
                _dot(source.line[0], normal),
                source.id,
                source,
            )
            for source in finite
            if _angle_difference_deg(seed.line, source.line)
            <= settings.parallel_angle_tolerance_deg + 1e-9
        )
        windows = tuple(
            tuple(
                item[2]
                for item in projected[left:]
                if item[0] - projected[left][0]
                <= settings.collinear_tolerance_mm
            )
            for left in range(len(projected))
        )
        for members in windows:
            if any(
                {source.id for source in members}
                < {source.id for source in other}
                for other in windows
            ):
                continue
            direction_sources = tuple(
                source
                for source in eligible
                if all(
                    _angle_difference_deg(source.line, member.line)
                    <= settings.parallel_angle_tolerance_deg + 1e-9
                    for member in members
                )
            )
            if not direction_sources:
                continue
            representative = min(
                direction_sources,
                key=lambda source: (-_length(*source.line), source.id),
            )
            final_direction = canonical_direction(representative.line)
            final_normal = canonical_normal(final_direction)
            offsets = tuple(
                _dot(point, final_normal)
                for source in members
                for point in source.line
            )
            if max(offsets) - min(offsets) <= settings.collinear_tolerance_mm:
                valid.add(
                    (
                        final_direction,
                        frozenset(source.id for source in members),
                    )
                )
    return valid


def _invalid_superset_cases():
    return {
        "binary64_short_parallel": (
            _source(
                "short",
                (-54735.4245196816, 8825.081807203098),
                (-54726.93923830736, 8816.59652582886),
            ),
            _source(
                "outer",
                (-54709.2615687777, 8834.274195358523),
                (-53863.20830508797, 7988.220931668846),
            ),
            _source(
                "representative",
                (-54581.275241382995, 8962.260522753297),
                (-53735.22197769326, 8116.207259063612),
            ),
        ),
        "sloped_member_terminal_drift": (
            _source(
                "short",
                (-52212.06076169285, 8816.59652582886),
                (-52203.57548031861, 8825.081807203098),
            ),
            _source(
                "slope",
                (-52203.57548031861, 8825.081807203096),
                (-51719.52313574584, 9279.976864250442),
            ),
            _source(
                "outer",
                (-53075.79169491224, 7988.220931668845),
                (-52229.738431222504, 8834.274195358523),
            ),
            _source(
                "representative",
                (-53203.77802230705, 8116.207259063619),
                (-52357.72475861732, 8962.2605227533),
            ),
        ),
    }


class CornerBraceRailTrackTests(unittest.TestCase):
    def test_canonical_direction_is_independent_of_line_order(self):
        self.assertEqual(
            canonical_direction(((0.0, 0.0), (-100.0, -100.0))),
            canonical_direction(((-100.0, -100.0), (0.0, 0.0))),
        )

    def test_normal_offset_hypotheses_are_order_independent_and_not_first_fit(self):
        sources = (
            _source("A:0", (0.0, 40.0), (500.0, 40.0)),
            _source("A:1", (0.0, 0.0), (500.0, 0.0)),
            _source("A:2", (0.0, 20.0), (500.0, 20.0)),
        )
        settings = GeometryTolerances()
        forward = build_corner_brace_rail_tracks(sources, settings)
        reverse = build_corner_brace_rail_tracks(tuple(reversed(sources)), settings)
        forward_sets = {frozenset(item.id for item in track.fragments) for track in forward}
        reverse_sets = {frozenset(item.id for item in track.fragments) for track in reverse}
        self.assertEqual(forward_sets, reverse_sets)
        self.assertEqual(
            forward_sets,
            {frozenset(("A:0", "A:2")), frozenset(("A:1", "A:2"))},
        )

    def test_track_seam_includes_50_but_not_50_plus_epsilon(self):
        settings = GeometryTolerances()
        at_limit = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (100.0, 0.0)),
                _source("A:1", (150.0, 0.0), (250.0, 0.0)),
            ),
            settings,
        )[0]
        over_limit = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (100.0, 0.0)),
                _source("A:1", (150.000001, 0.0), (250.000001, 0.0)),
            ),
            settings,
        )[0]
        self.assertEqual(len(at_limit.merged_intervals), 1)
        self.assertEqual(len(over_limit.merged_intervals), 2)

    def test_body_separation_interval_is_open_then_closed(self):
        settings = GeometryTolerances()

        def count(separation):
            return len(
                build_corner_brace_body_hypotheses(
                    "G",
                    ("A",),
                    (
                        _source("A:0", (0.0, 0.0), (1000.0, 0.0)),
                        _source("A:1", (0.0, separation), (1000.0, separation)),
                    ),
                    settings,
                )
            )

        self.assertEqual(count(250.0), 0)
        self.assertEqual(count(250.000001), 1)
        self.assertEqual(count(600.0), 1)
        self.assertEqual(count(600.000001), 0)

    def test_direction_seed_and_normal_spread_boundaries(self):
        settings = GeometryTolerances()
        self.assertEqual(
            build_corner_brace_rail_tracks(
                (_source("A:0", (0.0, 0.0), (99.999999, 0.0)),),
                settings,
            ),
            (),
        )
        at_seed = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (100.0, 0.0)),
                _source("A:1", (150.0, 0.0), (200.0, 0.0)),
            ),
            settings,
        )
        self.assertEqual(
            {fragment.id for fragment in at_seed[0].fragments},
            {"A:0", "A:1"},
        )
        at_spread = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (500.0, 0.0)),
                _source("A:1", (0.0, 25.0), (500.0, 25.0)),
            ),
            settings,
        )
        over_spread = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (500.0, 0.0)),
                _source("A:1", (0.0, 25.000001), (500.0, 25.000001)),
            ),
            settings,
        )
        self.assertTrue(
            any(len(track.fragments) == 2 for track in at_spread)
        )
        self.assertFalse(
            any(len(track.fragments) == 2 for track in over_spread)
        )

    def test_direction_difference_accepts_two_degrees_only(self):
        settings = GeometryTolerances()

        def endpoint(angle):
            radians = math.radians(angle)
            return 500.0 * math.cos(radians), 500.0 * math.sin(radians)

        at_limit = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (500.0, 0.0)),
                _source("A:1", (0.0, 0.0), endpoint(2.0)),
            ),
            settings,
        )
        over_limit = build_corner_brace_rail_tracks(
            (
                _source("A:0", (0.0, 0.0), (500.0, 0.0)),
                _source("A:1", (0.0, 0.0), endpoint(2.000001)),
            ),
            settings,
        )
        self.assertTrue(any(len(track.fragments) == 2 for track in at_limit))
        self.assertFalse(any(len(track.fragments) == 2 for track in over_limit))

    def test_exhaustive_oracle_contract_cases(self):
        settings = GeometryTolerances()
        offsets = tuple(
            _source(f"A:{index}", (0.0, offset), (500.0, offset))
            for index, offset in enumerate((0.0, 20.0, 40.0))
        )
        self.assertEqual(
            {members for _, members in _exhaustive_maximal_window_keys(offsets, settings)},
            {
                frozenset(("A:0", "A:1")),
                frozenset(("A:1", "A:2")),
            },
        )
        for name, sources in _invalid_superset_cases().items():
            with self.subTest(name=name):
                expected = _exhaustive_maximal_window_keys(sources, settings)
                self.assertTrue(
                    any("outer" in members for _, members in expected)
                )
                if name == "binary64_short_parallel":
                    self.assertIn(
                        frozenset(("outer",)),
                        {members for _, members in expected},
                    )
                    self.assertFalse(
                        any(
                            {"outer", "short"} <= members
                            for _, members in expected
                        )
                    )
                else:
                    self.assertIn(
                        frozenset(("outer", "short")),
                        {members for _, members in expected},
                    )
                    self.assertFalse(
                        any(
                            {"outer", "slope"} <= members
                            for _, members in expected
                        )
                    )

    def test_invalid_first_endpoint_superset_preserves_valid_outer_subwindow(self):
        settings = GeometryTolerances()
        for name, sources in _invalid_superset_cases().items():
            with self.subTest(name=name):
                tracks = build_corner_brace_rail_tracks(sources, settings)
                self.assertEqual(
                    _exhaustive_maximal_window_keys(sources, settings),
                    _track_window_keys(tracks),
                )

    def test_finite_endpoint_spread_uses_the_exact_binary64_boundary(self):
        settings = GeometryTolerances()
        boundaries = (
            (math.nextafter(25.0, 0.0), True),
            (25.0, True),
            (math.nextafter(25.0, math.inf), False),
        )
        for offset, expected_joined in boundaries:
            with self.subTest(offset=offset):
                tracks = build_corner_brace_rail_tracks(
                    (
                        _source("A:0", (0.0, 0.0), (500.0, 0.0)),
                        _source("A:1", (0.0, offset), (500.0, offset)),
                    ),
                    settings,
                )
                self.assertEqual(
                    any(len(track.fragments) == 2 for track in tracks),
                    expected_joined,
                )

    def test_member_sets_and_track_identity_ignore_source_and_endpoint_order(self):
        settings = GeometryTolerances()
        sources = (
            _source("A:0", (20.0, 0.0), (520.0, 0.0)),
            _source("A:1", (10.0, 20.0), (510.0, 20.0)),
            _source("A:2", (0.0, 40.0), (500.0, 40.0)),
        )
        baseline = build_corner_brace_rail_tracks(sources, settings)
        reversed_sources = tuple(
            CornerBraceSourceSegment(
                source.id,
                source.source_handle,
                tuple(reversed(source.line)),
            )
            for source in reversed(sources)
        )
        reordered = build_corner_brace_rail_tracks(reversed_sources, settings)
        self.assertEqual(baseline, reordered)

    def test_nested_transform_world_endpoints_use_the_same_finite_rule(self):
        settings = GeometryTolerances()
        radians = math.radians(37.0)
        cosine = math.cos(radians)
        sine = math.sin(radians)

        def world(point):
            x, y = point
            return (
                48500.0 + x * cosine - y * sine,
                -37200.0 + x * sine + y * cosine,
            )

        sources = tuple(
            _source(
                f"BLOCK/NESTED:{index}",
                world((0.0, offset)),
                world((500.0, offset)),
            )
            for index, offset in enumerate((0.0, 20.0, 40.0))
        )
        member_sets = {
            frozenset(fragment.id for fragment in track.fragments)
            for track in build_corner_brace_rail_tracks(sources, settings)
        }
        self.assertEqual(
            member_sets,
            {
                frozenset(("BLOCK/NESTED:0", "BLOCK/NESTED:1")),
                frozenset(("BLOCK/NESTED:1", "BLOCK/NESTED:2")),
            },
        )

    def test_event_enumeration_matches_fixed_seed_exhaustive_oracle(self):
        settings = GeometryTolerances()
        generator = random.Random(240519)
        for case_index in range(200):
            sources = []
            for source_index in range(generator.randint(1, 6)):
                length = generator.choice((50.0, 100.0, 150.0, 500.0))
                angle = generator.choice((-2.1, -2.0, -1.0, 0.0, 1.0, 2.0, 2.1))
                radians = math.radians(angle)
                start_x = generator.choice((0.0, 1000.0, -50000.0))
                start_y = generator.choice(
                    (0.0, 10.0, 20.0, 25.0, math.nextafter(25.0, math.inf), 40.0, 60.0)
                )
                sources.append(
                    _source(
                        f"R:{source_index}",
                        (start_x, start_y),
                        (
                            start_x + length * math.cos(radians),
                            start_y + length * math.sin(radians),
                        ),
                    )
                )
            with self.subTest(case=case_index):
                sources = tuple(sources)
                self.assertEqual(
                    _exhaustive_maximal_window_keys(sources, settings)
                    | _legacy_valid_window_keys(sources, settings),
                    _track_window_keys(build_corner_brace_rail_tracks(sources, settings)),
                )

    def test_event_memberships_are_bounded_by_two_per_aligned_source(self):
        settings = GeometryTolerances()
        sources = tuple(
            _source(f"A:{index}", (0.0, offset), (500.0, offset))
            for index, offset in enumerate(range(0, 100, 5))
        )
        direction = canonical_direction(sources[0].line)
        self.assertIsNotNone(direction)
        memberships = _corner_brace_finite_window_member_sets(
            sources,
            canonical_normal(direction),
            settings.collinear_tolerance_mm,
        )
        self.assertLessEqual(len(memberships), 2 * len(sources))

    def test_recovered_track_still_uses_existing_pair_and_width_gates(self):
        settings = GeometryTolerances()
        over_limit = math.nextafter(25.0, math.inf)

        def bodies_at(separation):
            return build_corner_brace_body_hypotheses(
                "G",
                ("A",),
                (
                    _source("outer", (0.0, 0.0), (1000.0, 0.0)),
                    _source("invalid-short", (0.0, over_limit), (50.0, over_limit)),
                    _source("opposite", (0.0, separation), (1000.0, separation)),
                ),
                settings,
            )

        retained = bodies_at(350.0)
        self.assertTrue(any(
            {
                fragment.id
                for track in body.rail_tracks
                for fragment in track.fragments
            } == {"outer", "opposite"}
            and body.rail_separation_mm == 350.0
            for body in retained
        ))
        self.assertEqual((), bodies_at(700.0))


class CornerBraceRelationshipAssessmentTests(unittest.TestCase):
    def _body(self, rail_intervals, separation=300.0):
        sources = []
        for rail, y in enumerate((0.0, separation)):
            for index, (start, end) in enumerate(rail_intervals[rail]):
                sources.append(
                    _source(f"A:{rail}:{index}", (start, y), (end, y))
                )
        bodies = build_corner_brace_body_hypotheses(
            "G", ("A",), tuple(sources), GeometryTolerances()
        )
        self.assertEqual(len(bodies), 1)
        return bodies[0]

    def _assess(self, body, start, end, occluders=()):
        return assess_corner_brace_relationship(
            body,
            waler_source_handles=("W",),
            strut_source_handles=("S",),
            waler_intersection=(start, 150.0),
            strut_intersection=(end, 150.0),
            occluding_lines=occluders,
            tolerances=GeometryTolerances(),
        )

    def test_body_evidence_has_no_relationship_dependent_fields(self):
        names = {item.name for item in fields(CornerBraceBodyGeometryEvidence)}
        forbidden = {
            "expected_span_mm",
            "expected_slenderness_ratio",
            "per_rail_union_coverage",
            "internal_gaps",
            "terminal_gaps",
            "gap_occluder_assignments",
            "per_end_extensions_mm",
            "classification",
            "hard_valid",
            "rejection_reasons",
        }
        self.assertTrue(names.isdisjoint(forbidden))

    def test_zero_one_or_two_terminal_plates_do_not_change_eligibility(self):
        settings = GeometryTolerances()
        outcomes = []
        for plate_count in (0, 1, 2):
            sources = [
                _source("A:0", (0.0, 0.0), (1000.0, 0.0)),
                _source("A:1", (0.0, 300.0), (1000.0, 300.0)),
            ]
            if plate_count >= 1:
                sources.append(
                    _source("A:P0", (0.0, 0.0), (0.0, 300.0))
                )
            if plate_count == 2:
                sources.append(
                    _source("A:P1", (1000.0, 0.0), (1000.0, 300.0))
                )
            body = build_corner_brace_body_hypotheses(
                "G", ("A",), tuple(sources), settings
            )[0]
            assessment = self._assess(body, 0.0, 1000.0)
            outcomes.append(
                (
                    len(body.terminal_plate_evidence),
                    assessment.hard_valid,
                    assessment.classification,
                    assessment.per_rail_union_coverage,
                )
            )
        self.assertEqual([item[0] for item in outcomes], [0, 1, 2])
        self.assertEqual(
            {(item[1], item[2], item[3]) for item in outcomes},
            {(True, "complete", (1.0, 1.0))},
        )

    def test_exact_half_coverage_of_2121_320_span_passes_coverage_gate(self):
        half = 1060.660
        body = self._body((((0.0, half),), ((0.0, half),)))
        assessment = self._assess(
            body,
            0.0,
            2121.320,
            occluders=(
                ((half, 0.0), (2121.320, 0.0)),
                ((half, 300.0), (2121.320, 300.0)),
            ),
        )
        self.assertEqual(assessment.per_rail_union_coverage, (0.5, 0.5))
        self.assertNotIn("rail_1_coverage_below_minimum", assessment.rejection_reasons)
        self.assertNotIn("rail_2_coverage_below_minimum", assessment.rejection_reasons)

    def test_600_extension_is_legal_but_does_not_repair_coverage(self):
        body = self._body((((600.0, 1600.0),), ((600.0, 1600.0),)))
        assessment = self._assess(body, 0.0, 2200.0)
        self.assertEqual(assessment.per_end_extensions_mm, (600.0, 600.0))
        self.assertNotIn("waler_end_extension_above_maximum", assessment.rejection_reasons)
        self.assertNotIn("strut_end_extension_above_maximum", assessment.rejection_reasons)
        self.assertIn("rail_1_coverage_below_minimum", assessment.rejection_reasons)

    def test_coverage_can_pass_while_800_extension_fails(self):
        body = self._body((((800.0, 2000.0),), ((800.0, 2000.0),)))
        assessment = self._assess(body, 0.0, 2000.0)
        self.assertGreaterEqual(assessment.per_rail_union_coverage[0], 0.5)
        self.assertIn("waler_end_extension_above_maximum", assessment.rejection_reasons)

    def test_gap_over_50_requires_its_own_finite_occluder(self):
        body = self._body(
            (
                ((0.0, 500.0), (550.000001, 1000.0)),
                ((0.0, 500.0), (550.000001, 1000.0)),
            )
        )
        missing = self._assess(body, 0.0, 1000.0)
        self.assertEqual(missing.classification, "hard_invalid")
        self.assertIn("gap_without_finite_occluder", missing.rejection_reasons)
        explained = self._assess(
            body,
            0.0,
            1000.0,
            occluders=(
                ((525.0, -100.0), (525.0, 400.0)),
            ),
        )
        self.assertNotIn("gap_without_finite_occluder", explained.rejection_reasons)

    def test_expected_slenderness_three_is_inclusive(self):
        body = self._body((((0.0, 900.0),), ((0.0, 900.0),)))
        at_limit = self._assess(body, 0.0, 900.0)
        below = self._assess(body, 0.0, 899.999999)
        self.assertNotIn(
            "expected_slenderness_below_minimum", at_limit.rejection_reasons
        )
        self.assertIn(
            "expected_slenderness_below_minimum", below.rejection_reasons
        )

    def test_coverage_and_extension_epsilon_boundaries(self):
        coverage_body = self._body(
            (((300.0, 800.0 - 0.000001),), ((300.0, 800.0 - 0.000001),))
        )
        coverage = self._assess(coverage_body, 0.0, 1000.0)
        self.assertIn("rail_1_coverage_below_minimum", coverage.rejection_reasons)

        extension_body = self._body(
            (((600.000001, 1600.000001),), ((600.000001, 1600.000001),))
        )
        extension = self._assess(extension_body, 0.0, 2200.0)
        self.assertIn(
            "waler_end_extension_above_maximum",
            extension.rejection_reasons,
        )

    def test_same_body_relationship_assessments_are_isolated(self):
        body = self._body((((300.0, 900.0),), ((300.0, 900.0),)))
        sixty = self._assess(body, 0.0, 1000.0)
        forty_five = self._assess(body, 0.0, 1333.3333333333)
        self.assertAlmostEqual(sixty.per_rail_union_coverage[0], 0.6)
        self.assertAlmostEqual(
            forty_five.per_rail_union_coverage[0], 0.45, places=6
        )
        self.assertTrue(sixty.hard_valid)
        self.assertFalse(forty_five.hard_valid)
        self.assertEqual(body.merged_source_intervals[0], ((300.0, 900.0),))

    def test_near_parallel_occluder_requires_half_gap_overlap(self):
        body = self._body(
            (
                ((0.0, 400.0), (600.0, 1000.0)),
                ((0.0, 400.0), (600.0, 1000.0)),
            )
        )
        accepted = self._assess(
            body,
            0.0,
            1000.0,
            occluders=(
                ((500.0, 0.0), (600.0, 0.0)),
                ((500.0, 300.0), (600.0, 300.0)),
            ),
        )
        rejected = self._assess(
            body,
            0.0,
            1000.0,
            occluders=(
                ((500.000001, 0.0), (600.0, 0.0)),
                ((500.000001, 300.0), (600.0, 300.0)),
            ),
        )
        self.assertNotIn(
            "gap_without_finite_occluder", accepted.rejection_reasons
        )
        self.assertTrue(accepted.hard_valid)
        self.assertEqual(accepted.classification, "occluded")
        self.assertIn(
            "gap_without_finite_occluder", rejected.rejection_reasons
        )

    def test_each_of_two_gaps_requires_its_own_finite_segment(self):
        body = self._body(
            (
                ((0.0, 300.0), (400.0, 600.0), (700.0, 1000.0)),
                ((0.0, 300.0), (400.0, 600.0), (700.0, 1000.0)),
            )
        )
        assessment = self._assess(
            body,
            0.0,
            1000.0,
            occluders=(((350.0, -100.0), (350.0, 400.0)),),
        )
        explained = tuple(
            assignment
            for assignment in assessment.gap_occluder_assignments
            if assignment.occluder_lines
        )
        unexplained = tuple(
            assignment
            for assignment in assessment.gap_occluder_assignments
            if not assignment.occluder_lines
        )
        self.assertEqual(len(explained), 2)
        self.assertEqual(len(unexplained), 2)
        self.assertIn(
            "gap_without_finite_occluder", assessment.rejection_reasons
        )

    def test_infinite_extension_or_nearby_segment_is_not_occluder(self):
        body = self._body(
            (
                ((0.0, 400.0), (600.0, 1000.0)),
                ((0.0, 400.0), (600.0, 1000.0)),
            )
        )
        assessment = self._assess(
            body,
            0.0,
            1000.0,
            occluders=(((500.0, 400.0), (500.0, 500.0)),),
        )
        self.assertIn(
            "gap_without_finite_occluder", assessment.rejection_reasons
        )


if __name__ == "__main__":
    unittest.main()
