"""Pure contracts for the pre-Ownership CornerBrace body admission gate."""

from dataclasses import FrozenInstanceError, replace
import math
from types import SimpleNamespace
import unittest

from dxf_import.corner_brace_recognition import (
    CORNER_BRACE_VISIBLE_LENGTH_TOTAL_END_ALLOWANCE_MM,
    _CornerBraceFiniteMember,
    _CornerBraceFiniteRelationship,
    _CornerBraceWalerContactContributor,
    _group_waler_contact_positions,
    _admit_corner_brace_body,
    _build_canonical_geometry,
    _canonical_body_measurement_projection,
    _corner_brace_visible_intervals,
    _evaluate_corner_brace_body_admission,
    _probe_corner_brace_finite_relationships,
    _relationship_extensions,
    assess_corner_brace_relationship,
)
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.models import (
    DXFImportResult, GeometryTolerances, ReviewItem, ValidationMessage,
)
from dxf_import.recognition import _Candidate, _refine_corner_brace_axis_intersections
from dxf_import.validation import build_problem_records
from dxf_import.corner_brace_repair import plan_corner_brace_repair
from dxf_import.importer import _collect_corner_brace_admission_evidence
from dxf_import.waler_identity import WalerSubjectKey


def _body(lines):
    tolerances = GeometryTolerances()
    geometry = _build_canonical_geometry(
        "corner_brace:SYN",
        ("CB",),
        _supports_for_lines(tuple(lines)),
        tolerances,
    )
    bodies = tuple(
        body for body in geometry.bodies
        if math.isclose(body.rail_separation_mm, 300.0)
    )
    if len(bodies) != 1:
        raise AssertionError(f"Expected one 300 mm body, got {len(bodies)}")
    return _canonical_body_measurement_projection(bodies[0], tolerances)


def _relationship(body, start, end, *, extensions=(0.0, 0.0)):
    span = end - start
    return _CornerBraceFiniteRelationship(
        ("W",),
        ("S",),
        ((start, 150.0), (end, 150.0)),
        span,
        span / body.rail_separation_mm,
        extensions,
    )


class FiniteRelationshipProbeTests(unittest.TestCase):
    def setUp(self):
        self.tolerances = GeometryTolerances()
        self.body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))

    def member(self, handles, x, *, reverse=False, subject=None, scope=None, line=None):
        line = line or ((x, -500.0), (x, 500.0))
        return _CornerBraceFiniteMember(
            tuple(handles),
            tuple(reversed(line)) if reverse else line,
            subject,
            scope,
        )

    def test_zero_one_and_many_relationships_are_source_identity_results(self):
        waler = self.member(("W",), 0.0)
        strut = self.member(("S",), 1500.0)
        self.assertEqual((), _probe_corner_brace_finite_relationships(
            self.body, (), (strut,), self.tolerances,
        ))
        one = _probe_corner_brace_finite_relationships(
            self.body, (waler,), (strut,), self.tolerances,
        )
        self.assertEqual(1, len(one))
        nearest = _probe_corner_brace_finite_relationships(
            self.body,
            (waler, self.member(("W2",), 300.0)),
            (strut,),
            self.tolerances,
        )
        self.assertEqual(1, len(nearest))
        self.assertEqual(("W",), nearest[0].waler_source_handles)

    def test_reversal_and_input_order_do_not_change_probe(self):
        first = _probe_corner_brace_finite_relationships(
            self.body,
            (self.member(("W2",), 300.0), self.member(("W",), 0.0)),
            (self.member(("S",), 1500.0),),
            self.tolerances,
        )
        second = _probe_corner_brace_finite_relationships(
            self.body,
            (self.member(("W",), 0.0, reverse=True),
             self.member(("W2",), 300.0, reverse=True)),
            (self.member(("S",), 1500.0, reverse=True),),
            self.tolerances,
        )
        self.assertEqual(first, second)

    def test_same_contact_does_not_create_a_relationship(self):
        relationships = _probe_corner_brace_finite_relationships(
            self.body,
            (self.member(("W",), 0.0),),
            (self.member(("S",), 0.0),),
            self.tolerances,
        )
        self.assertEqual((), relationships)

    def test_extension_boundary_is_inclusive_and_positive_excess_is_rejected(self):
        admitted = _admit_corner_brace_body(
            self.body,
            (self.member(("W",), -600.0),),
            (self.member(("S",), 2100.0),),
            self.tolerances,
        )
        self.assertTrue(admitted.admitted)
        self.assertEqual((600.0, 600.0), admitted.per_end_extensions_mm)
        rejected = _admit_corner_brace_body(
            self.body,
            (self.member(("W",), math.nextafter(-600.0, -math.inf)),),
            (self.member(("S",), 2100.0),),
            self.tolerances,
        )
        self.assertFalse(rejected.admitted)
        self.assertEqual(("zero_finite_relationships",), rejected.rejection_reasons)

    def test_duplicate_same_identity_relationship_is_deduplicated(self):
        relationship = _probe_corner_brace_finite_relationships(
            self.body,
            (self.member(("W",), 0.0), self.member(("W",), 0.0, reverse=True)),
            (self.member(("S",), 1500.0),),
            self.tolerances,
        )
        self.assertEqual(1, len(relationship))

    def test_overlapping_same_scope_lines_form_one_position_with_all_contributors(self):
        scope = ("waler", "L", "automatic", ())
        relationships = _probe_corner_brace_finite_relationships(
            self.body,
            (
                self.member(("W1",), 0.0, scope=scope,
                            line=((0.0, -500.0), (0.0, 500.0))),
                self.member(("W2",), 0.0, reverse=True, scope=scope,
                            line=((0.0, -200.0), (0.0, 700.0))),
            ),
            (self.member(("S",), 1500.0),),
            self.tolerances,
        )
        relationship, = relationships
        self.assertEqual((), relationship.waler_source_handles)
        self.assertEqual(
            (("W1",), ("W2",)),
            tuple(c.source_handles for c in relationship.waler_contact_position.contributors),
        )

    def test_same_point_different_direction_or_scope_does_not_group(self):
        scope = ("waler", "L", "automatic", ())
        contacts = (
            (self.member(("A",), 0.0, scope=scope), (0.0, 150.0)),
            (self.member(("B",), 0.0, scope=scope,
                         line=((-100.0, 50.0), (100.0, 250.0))), (0.0, 150.0)),
            (self.member(("C",), 0.0, scope=("waler", "OTHER", "automatic", ())),
             (0.0, 150.0)),
            (self.member(("D",), 0.0, scope=None), (0.0, 150.0)),
        )
        groups = _group_waler_contact_positions(self.body, contacts, self.tolerances)
        self.assertEqual(4, len(groups))

    def test_nonoverlap_and_tolerance_chain_do_not_merge_transitively(self):
        scope = ("waler", "L", "automatic", ())
        nonoverlap = (
            (self.member(("N1",), 0.0, scope=scope,
                         line=((0.0, -500.0), (0.0, -100.0))), (0.0, 0.0)),
            (self.member(("N2",), 0.0, scope=scope,
                         line=((0.0, 100.0), (0.0, 500.0))), (0.0, 0.0)),
        )
        self.assertEqual(2, len(_group_waler_contact_positions(
            self.body, nonoverlap, self.tolerances,
        )))
        tolerance = self.tolerances.endpoint_tolerance_mm
        chain = tuple(
            (self.member((name,), 0.0, scope=scope), (0.0, station))
            for name, station in (("A", 0.0), ("B", tolerance * 0.75), ("C", tolerance * 1.5))
        )
        forward = _group_waler_contact_positions(self.body, chain, self.tolerances)
        reverse = _group_waler_contact_positions(self.body, tuple(reversed(chain)), self.tolerances)
        self.assertEqual(forward, reverse)
        self.assertEqual((2, 1), tuple(len(group.contributors) for group in forward))

    def test_nearest_ties_use_existing_endpoint_tolerance(self):
        scope = ("waler", "L", "automatic", ())
        tolerance = self.tolerances.endpoint_tolerance_mm
        strut = self.member(("S",), 1500.0)
        for delta, expected in (
            (tolerance * 0.5, 2),
            (tolerance, 2),
            (tolerance + 1e-6, 1),
        ):
            with self.subTest(delta=delta):
                relationships = _probe_corner_brace_finite_relationships(
                    self.body,
                    (self.member(("A",), -100.0, scope=scope),
                     self.member(("B",), 100.0 + delta, scope=scope)),
                    (strut,), self.tolerances,
                )
                self.assertEqual(expected, len(relationships))

    def test_subject_does_not_rank_positions_and_strut_identities_remain_distinct(self):
        scope = ("waler", "L", "automatic", ())
        first = WalerSubjectKey("waler:W", "00000000-0000-0000-0000-000000000001")
        second = WalerSubjectKey("waler:W", "00000000-0000-0000-0000-000000000002")
        relationships = _probe_corner_brace_finite_relationships(
            self.body,
            (self.member(("W",), 0.0, subject=first, scope=scope),
             self.member(("W",), 300.0, subject=second, scope=scope)),
            (self.member(("S1",), 1500.0), self.member(("S2",), 1500.0)),
            self.tolerances,
        )
        self.assertEqual(2, len(relationships))
        self.assertEqual({("S1",), ("S2",)}, {r.strut_source_handles for r in relationships})
        self.assertTrue(all(r.waler_subject == first for r in relationships))

    def test_rotated_body_and_reversed_member_lines_keep_the_nearest_position(self):
        offset = 300.0 / math.sqrt(2.0)
        body = _body((
            ((0.0, 0.0), (1500.0, 1500.0)),
            ((-offset, offset), (1500.0 - offset, 1500.0 + offset)),
        ))
        direction, normal = body.canonical_direction, body.canonical_normal
        scope = ("waler", "L", "automatic", ())

        def cross(point, handle, *, reverse=False):
            line = (
                (point[0] - normal[0] * 500.0, point[1] - normal[1] * 500.0),
                (point[0] + normal[0] * 500.0, point[1] + normal[1] * 500.0),
            )
            return _CornerBraceFiniteMember(
                (handle,), tuple(reversed(line)) if reverse else line,
                None, scope if handle.startswith("W") else None,
            )

        start, end = body.midline
        far = (start[0] + direction[0] * 300.0, start[1] + direction[1] * 300.0)
        first = _probe_corner_brace_finite_relationships(
            body, (cross(far, "W2"), cross(start, "W1")), (cross(end, "S"),), self.tolerances,
        )
        second = _probe_corner_brace_finite_relationships(
            body, (cross(start, "W1", reverse=True), cross(far, "W2", reverse=True)),
            (cross(end, "S", reverse=True),), self.tolerances,
        )
        self.assertEqual(first, second)
        self.assertEqual(("W1",), first[0].waler_source_handles)

    def test_probe_and_admission_do_not_require_terminal_or_ownership(self):
        evidence = _admit_corner_brace_body(
            self.body,
            (self.member(("W",), 0.0),),
            (self.member(("S",), 1500.0),),
            self.tolerances,
        )
        self.assertTrue(evidence.admitted)
        self.assertEqual((1500.0, 1500.0), evidence.visible_lengths_mm)
        self.assertEqual(450.0, evidence.visible_threshold_mm)

    def test_extensions_measure_physical_world_lines_not_cached_stations(self):
        shifted_tracks = tuple(
            replace(
                track,
                fragments=tuple(
                    replace(
                        fragment,
                        interval=(fragment.interval[0] + 0.25, fragment.interval[1] + 0.25),
                    )
                    for fragment in track.fragments
                ),
            )
            for track in self.body.rail_tracks
        )
        shifted = replace(self.body, rail_tracks=shifted_tracks)
        self.assertEqual(
            (100.0, 100.0),
            _relationship_extensions(shifted, (-100.0, 150.0), (1600.0, 150.0)),
        )
        relationship = _CornerBraceFiniteRelationship(
            ("W",), ("S",), ((0.0, 150.0), (1500.0, 150.0)),
            1500.0, 5.0, (0.0, 0.0),
        )
        self.assertEqual(
            (((0.0, 1500.0),),) * 2,
            _corner_brace_visible_intervals(shifted, relationship),
        )
        legacy = assess_corner_brace_relationship(
            shifted,
            waler_source_handles=("W",),
            strut_source_handles=("S",),
            waler_intersection=(0.0, 150.0),
            strut_intersection=(1500.0, 150.0),
            occluding_lines=(),
            tolerances=self.tolerances,
        )
        self.assertEqual((1.0, 1.0), legacy.per_rail_union_coverage)


class VisibleLengthAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tolerances = GeometryTolerances()

    def test_one_side_strictly_above_threshold_is_sufficient(self):
        body = _body((
            ((0.0, 0.0), (2100.0, 0.0)),
            ((0.0, 300.0), (1200.0, 300.0)),
        ))
        evidence = _evaluate_corner_brace_body_admission(
            body, (_relationship(body, 0.0, 4600.0),), self.tolerances,
        )
        self.assertTrue(evidence.admitted)
        self.assertEqual((2100.0, 1200.0), evidence.visible_lengths_mm)
        self.assertEqual(2000.0, evidence.visible_threshold_mm)

    def test_equality_fails_without_epsilon(self):
        body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        evidence = _evaluate_corner_brace_body_admission(
            body, (_relationship(body, 0.0, 3600.0),), self.tolerances,
        )
        self.assertFalse(evidence.admitted)
        self.assertEqual(1500.0, evidence.visible_threshold_mm)
        self.assertIn("visible_length_below_minimum", evidence.rejection_reasons)

    def test_gap_sides_sum_but_gap_length_is_zero(self):
        body = _body((
            ((0.0, 0.0), (900.0, 0.0)),
            ((1000.0, 0.0), (1700.0, 0.0)),
            ((0.0, 300.0), (900.0, 300.0)),
            ((1000.0, 300.0), (1700.0, 300.0)),
        ))
        evidence = _evaluate_corner_brace_body_admission(
            body, (_relationship(body, 0.0, 2000.0),), self.tolerances,
        )
        self.assertEqual((1600.0, 1600.0), evidence.visible_lengths_mm)
        self.assertEqual(
            (((0.0, 900.0), (1000.0, 1700.0)),) * 2,
            evidence.visible_intervals,
        )

    def test_overlap_adjacent_and_reversal_do_not_add_length(self):
        body = _body((
            ((0.0, 0.0), (800.0, 0.0)),
            ((500.0, 0.0), (1200.0, 0.0)),
            ((1500.0, 0.0), (1200.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        evidence = _evaluate_corner_brace_body_admission(
            body, (_relationship(body, 0.0, 1500.0),), self.tolerances,
        )
        self.assertEqual((1500.0, 1500.0), evidence.visible_lengths_mm)
        self.assertEqual((((0.0, 1500.0),),) * 2, evidence.visible_intervals)

    def test_degenerate_span_is_rejected_without_fabricated_length(self):
        body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        evidence = _evaluate_corner_brace_body_admission(
            body, (_relationship(body, 400.0, 400.0),), self.tolerances,
        )
        self.assertFalse(evidence.admitted)
        self.assertEqual((0.0, 0.0), evidence.visible_lengths_mm)
        self.assertEqual(
            ("expected_span_not_positive", "expected_slenderness_below_minimum"),
            evidence.rejection_reasons,
        )

    def test_extension_and_slenderness_reasons_precede_visible_verdict(self):
        body = _body((
            ((0.0, 0.0), (1000.0, 0.0)),
            ((0.0, 300.0), (1000.0, 300.0)),
        ))
        relationship = _relationship(
            body, 0.0, 600.0, extensions=(600.000001, 0.0),
        )
        evidence = _evaluate_corner_brace_body_admission(
            body, (relationship,), self.tolerances,
        )
        self.assertEqual(
            (
                "expected_slenderness_below_minimum",
                "waler_end_extension_above_maximum",
            ),
            evidence.rejection_reasons,
        )

    def test_zero_and_multiple_relationships_leave_measurements_missing(self):
        body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        zero = _evaluate_corner_brace_body_admission(body, (), self.tolerances)
        many = _evaluate_corner_brace_body_admission(
            body,
            (_relationship(body, 0.0, 1500.0),
             replace(_relationship(body, 0.0, 1500.0), waler_source_handles=("W2",))),
            self.tolerances,
        )
        self.assertEqual(("zero_finite_relationships",), zero.rejection_reasons)
        self.assertEqual(("multiple_finite_relationships",), many.rejection_reasons)
        for evidence in (zero, many):
            self.assertIsNone(evidence.expected_span_mm)
            self.assertIsNone(evidence.visible_lengths_mm)
            self.assertIsNone(evidence.visible_threshold_mm)

    def test_formula_allowance_is_independent_from_extension_setting(self):
        self.assertEqual(600.0, CORNER_BRACE_VISIBLE_LENGTH_TOTAL_END_ALLOWANCE_MM)
        body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        relationship = _relationship(body, 0.0, 1500.0)
        changed = replace(
            self.tolerances,
            maximum_corner_brace_axis_extension_mm=1.0,
        )
        evidence = _evaluate_corner_brace_body_admission(
            body, (relationship,), changed,
        )
        self.assertEqual(450.0, evidence.visible_threshold_mm)
        self.assertTrue(evidence.admitted)

    def test_admission_evidence_is_frozen(self):
        body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        evidence = _evaluate_corner_brace_body_admission(
            body, (_relationship(body, 0.0, 1500.0),), self.tolerances,
        )
        with self.assertRaises(FrozenInstanceError):
            evidence.admitted = False


class DeferredAdmissionLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tolerances = GeometryTolerances()

    def test_late_activation_uses_deferred_geometry_without_provisional_ownership(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
        from tests.test_corner_brace_route_activation import group_context

        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as owner:
            with _CornerBraceRecognitionOperation(owner, contexts) as operation:
                candidates, _messages = operation.candidates(group, self.tolerances)
                route, = operation.canonical
                self.assertIsNone(route.computation)
                self.assertEqual((), route.admissions)
                body, = route.deferred.geometry.bodies
                self.assertEqual([], candidates)

                def cross(point, handle):
                    normal = body.canonical_normal
                    line = (
                        (point[0] - normal[0] * 500.0,
                         point[1] - normal[1] * 500.0),
                        (point[0] + normal[0] * 500.0,
                         point[1] + normal[1] * 500.0),
                    )
                    return SimpleNamespace(
                        handles={handle},
                        start=line[0],
                        end=line[1],
                        recognized_axis=None,
                    )

                active_roles = {
                    "waler": (cross((
                            body.midline[0][0] - body.canonical_direction[0] * 400.0,
                            body.midline[0][1] - body.canonical_direction[1] * 400.0,
                        ), "W"),),
                    "strut": (cross((
                            body.midline[1][0] + body.canonical_direction[0] * 400.0,
                            body.midline[1][1] + body.canonical_direction[1] * 400.0,
                        ), "S"),),
                    "corner_brace": candidates,
                }
                messages = operation.activate_deferred_roots(
                    active_roles,
                    self.tolerances,
                )
                route, = operation.canonical
                admissions = route.admissions
                self.assertEqual(1, len(admissions))
                self.assertTrue(admissions[0].admitted, admissions[0])
                self.assertEqual(1, len(route.computation.bodies))
                self.assertEqual(body.signature, route.computation.bodies[0].signature)
                candidates = active_roles["corner_brace"]
                self.assertEqual(1, len(candidates))
                with operation.measurement_views(candidates, self.tolerances):
                    self.assertEqual(
                        admissions[0],
                        candidates[0].corner_brace_admission_evidence,
                    )
                    messages += _refine_corner_brace_axis_intersections(
                        active_roles,
                        self.tolerances,
                    )
                    self.assertEqual([], messages)
                self.assertEqual(
                    admissions[0],
                    candidates[0].corner_brace_admission_evidence,
                )
                self.assertIsNotNone(
                    candidates[0].corner_brace_contact_position_evidence,
                )
            self.assertEqual({}, operation._roots)

    def test_member_probe_uses_selected_finite_engineering_line(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation

        body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        def member(handle, x, recognized_x):
            return SimpleNamespace(
                handles={handle},
                start=(x, -500.0),
                end=(x, 500.0),
                recognized_axis=((recognized_x, -500.0), (recognized_x, 500.0)),
            )

        evidence, = _CornerBraceRecognitionOperation._measure_admissions(
            (body,),
            {
                "waler": (member("W", 0.0, 5000.0),),
                "strut": (member("S", 1500.0, 6500.0),),
            },
            self.tolerances,
        )
        self.assertTrue(evidence.admitted)
        self.assertEqual(((0.0, 150.0), (1500.0, 150.0)), evidence.finite_intersections)


class AdmissionFormalizationTests(unittest.TestCase):
    def setUp(self):
        self.tolerances = GeometryTolerances()
        self.body = _body((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        ))
        self.scope = ("waler", "L", "automatic", ())
        self.waler_member = _CornerBraceFiniteMember(
            ("W",), ((0.0, -500.0), (0.0, 500.0)), None, self.scope,
        )
        self.strut_member = _CornerBraceFiniteMember(
            ("S",), ((1500.0, -500.0), (1500.0, 500.0)),
            None, ("strut", "L", "automatic", ()),
        )
        self.admission = _admit_corner_brace_body(
            self.body, (self.waler_member,), (self.strut_member,), self.tolerances,
        )

    @staticmethod
    def candidate(handles, start, end, **changes):
        values = dict(
            start=start,
            end=end,
            recognition_method="source",
            centerline_computed=False,
            source_width=0.0,
            confidence=1.0,
            layer="L",
            handles=set(handles),
            entity_types={"LINE"},
            block_instances=[],
            source_keys=set(handles),
            warnings=[],
        )
        values.update(changes)
        return _Candidate(**values)

    def body_candidate(self):
        return self.candidate(
            ("CB",), *self.body.midline,
            centerline_computed=True,
            source_width=self.body.rail_separation_mm,
            corner_brace_group_key=self.body.group_key,
            corner_brace_body_evidence=self.body,
            corner_brace_admission_evidence=self.admission,
            corner_brace_occluding_lines=(((700.0, -1000.0), (700.0, 1000.0)),),
        )

    def roles(self, body_candidate, *, waler_handles=("W",), strut_handles=("S",)):
        return {
            "waler": [self.candidate(waler_handles, *self.waler_member.line)],
            "strut": [self.candidate(strut_handles, *self.strut_member.line)],
            "corner_brace": [body_candidate],
        }

    def test_formalization_reuses_admission_without_old_gap_or_classification_gate(self):
        candidate = self.body_candidate()
        roles = self.roles(candidate)
        before = (
            candidate.corner_brace_body_evidence,
            candidate.corner_brace_body_evidence.selected_track_ids,
            candidate.corner_brace_body_evidence.midline,
            candidate.corner_brace_body_evidence.rail_separation_mm,
            candidate.corner_brace_admission_evidence.visible_intervals,
            candidate.corner_brace_admission_evidence.visible_lengths_mm,
            candidate.corner_brace_occluding_lines,
            candidate.corner_brace_end_plate_ownership,
        )
        messages = _refine_corner_brace_axis_intersections(roles, self.tolerances)
        self.assertEqual([], messages)
        self.assertEqual([candidate], roles["corner_brace"])
        self.assertEqual("corner_brace_visible_body_length", candidate.recognition_method)
        self.assertEqual("visible_body", candidate.corner_brace_candidate_kind)
        assessment, = candidate.corner_brace_relationship_assessments
        self.assertTrue(assessment.hard_valid)
        self.assertEqual("visible_body", assessment.classification)
        self.assertEqual((), assessment.internal_gaps)
        self.assertEqual((), assessment.gap_occluder_assignments)
        self.assertEqual(self.admission.finite_intersections, candidate.recognized_axis)
        self.assertEqual(before, (
            candidate.corner_brace_body_evidence,
            candidate.corner_brace_body_evidence.selected_track_ids,
            candidate.corner_brace_body_evidence.midline,
            candidate.corner_brace_body_evidence.rail_separation_mm,
            candidate.corner_brace_admission_evidence.visible_intervals,
            candidate.corner_brace_admission_evidence.visible_lengths_mm,
            candidate.corner_brace_occluding_lines,
            candidate.corner_brace_end_plate_ownership,
        ))

    def test_current_relationship_position_must_still_match(self):
        candidate = self.body_candidate()
        roles = self.roles(candidate, waler_handles=("OTHER",))
        roles["waler"][0].start = (300.0, -500.0)
        roles["waler"][0].end = (300.0, 500.0)
        messages = _refine_corner_brace_axis_intersections(roles, self.tolerances)
        self.assertEqual([], roles["corner_brace"])
        self.assertEqual("CORNER_BRACE_RELATIONSHIP_UNRESOLVED", messages[0].code)
        self.assertIn("current_active_relationship_changed", messages[0].message)

    def test_nonadmitted_body_keeps_admission_stop_reason(self):
        candidate = self.body_candidate()
        candidate.corner_brace_admission_evidence = replace(
            self.admission,
            admitted=False,
            rejection_reasons=("visible_length_below_minimum",),
        )
        roles = self.roles(candidate)

        messages = _refine_corner_brace_axis_intersections(roles, self.tolerances)

        self.assertEqual([], roles["corner_brace"])
        self.assertEqual("CORNER_BRACE_ADMISSION_STOPPED", messages[0].code)
        self.assertIn("visible_length_below_minimum", messages[0].message)
        self.assertNotIn("current_active_relationship_changed", messages[0].message)

    def test_same_position_contributor_replacement_is_revalidated(self):
        candidate = self.body_candidate()
        roles = self.roles(candidate, waler_handles=("REPLACEMENT",))
        messages = _refine_corner_brace_axis_intersections(roles, self.tolerances)
        self.assertEqual([], messages)
        self.assertEqual([candidate], roles["corner_brace"])
        assessment, = candidate.corner_brace_relationship_assessments
        self.assertEqual(("REPLACEMENT",), assessment.waler_source_handles)

    def test_formalization_preserves_current_singular_waler_subject(self):
        subject = WalerSubjectKey(
            "waler:W", "00000000-0000-0000-0000-000000000001",
        )
        admission = _admit_corner_brace_body(
            self.body,
            (replace(self.waler_member, subject=subject),),
            (self.strut_member,),
            self.tolerances,
        )
        candidate = self.body_candidate()
        candidate.corner_brace_admission_evidence = admission
        roles = self.roles(candidate)
        roles["waler"][0].split_subject = subject

        messages = _refine_corner_brace_axis_intersections(roles, self.tolerances)

        self.assertEqual([], messages)
        assessment, = candidate.corner_brace_relationship_assessments
        self.assertEqual(subject, assessment.waler_subject)
        position = candidate.corner_brace_contact_position_evidence
        self.assertIsNotNone(position)
        self.assertEqual(subject, position.contributors[0].subject)

    def test_scope_change_new_tie_nearer_position_and_strut_ambiguity_are_rejected(self):
        cases = []
        scoped = self.body_candidate()
        scoped_roles = self.roles(scoped)
        scoped_roles["waler"][0].layer = "OTHER"
        cases.append(("scope", scoped, scoped_roles))

        authority = self.body_candidate()
        authority_roles = self.roles(authority)
        authority_roles["waler"][0].waler_engineering_line_authority = "paired_face"
        cases.append(("authority", authority, authority_roles))

        elevation = self.body_candidate()
        elevation_roles = self.roles(elevation)
        elevation_roles["waler"][0].elevation_sources = ("waler-elevation:OTHER",)
        cases.append(("elevation", elevation, elevation_roles))

        tied = self.body_candidate()
        tied_roles = self.roles(tied)
        tied_roles["waler"] = [
            self.candidate(("LEFT",), (-100.0, -500.0), (-100.0, 500.0)),
            self.candidate(("RIGHT",), (100.0, -500.0), (100.0, 500.0)),
        ]
        cases.append(("tie", tied, tied_roles))

        admission = _admit_corner_brace_body(
            self.body,
            (_CornerBraceFiniteMember(("FAR",), ((300.0, -500.0), (300.0, 500.0)), None, self.scope),),
            (self.strut_member,), self.tolerances,
        )
        nearer = self.body_candidate()
        nearer.corner_brace_admission_evidence = admission
        nearer_roles = self.roles(nearer)
        nearer_roles["waler"] = [
            self.candidate(("NEAR",), (0.0, -500.0), (0.0, 500.0)),
            self.candidate(("FAR",), (300.0, -500.0), (300.0, 500.0)),
        ]
        cases.append(("nearer", nearer, nearer_roles))

        struts = self.body_candidate()
        strut_roles = self.roles(struts)
        strut_roles["strut"].append(
            self.candidate(("S2",), *self.strut_member.line)
        )
        cases.append(("strut", struts, strut_roles))

        for name, body_candidate, roles in cases:
            with self.subTest(name=name):
                messages = _refine_corner_brace_axis_intersections(roles, self.tolerances)
                self.assertEqual([], roles["corner_brace"])
                self.assertEqual("CORNER_BRACE_RELATIONSHIP_UNRESOLVED", messages[0].code)
                self.assertIn("current_active_relationship_changed", messages[0].message)

    def test_runtime_admission_evidence_is_absent_from_debug_serialization(self):
        result = DXFImportResult(
            "probe.dxf", (), {}, (), (), (), (), (), (), {},
            _corner_brace_admission_evidence=(self.admission,),
        )
        self.assertEqual((self.admission,), result._corner_brace_admission_evidence)
        self.assertNotIn("_corner_brace_admission_evidence", result.to_debug_dict())

    def test_runtime_contact_position_is_absent_from_debug_serialization(self):
        position = self.admission.relationships[0].waler_contact_position
        result = DXFImportResult(
            "probe.dxf", (), {}, (), (), (), (), (), (), {},
            _corner_brace_contact_positions=((self.body.signature, position),),
        )
        self.assertEqual(position, result._corner_brace_contact_positions[0][1])
        self.assertNotIn("_corner_brace_contact_positions", result.to_debug_dict())

    def test_runtime_result_preserves_distinct_verdicts_with_one_physical_signature(self):
        stopped = replace(
            self.admission,
            admitted=False,
            rejection_reasons=("visible_length_below_minimum",),
        )
        admitted_candidate = self.body_candidate()
        stopped_candidate = self.body_candidate()
        stopped_candidate.corner_brace_admission_evidence = stopped
        self.assertEqual(
            (self.admission, stopped),
            _collect_corner_brace_admission_evidence(
                (admitted_candidate, admitted_candidate, stopped_candidate),
            ),
        )

    def test_review_and_repair_format_typed_stop_evidence_without_selection(self):
        stopped = replace(
            self.admission,
            admitted=False,
            visible_lengths_mm=(300.0, 250.0),
            visible_threshold_mm=450.0,
            rejection_reasons=("visible_length_below_minimum",),
        )
        message = ValidationMessage(
            "error", "CORNER_BRACE_ADMISSION_STOPPED", "opaque",
            "corner_brace", ("CB",),
        )
        result = DXFImportResult(
            "probe.dxf", (), {}, (), (), (), (), (), (message,), {},
            corner_brace_body_evidence=(self.body,),
            _corner_brace_admission_evidence=(stopped,),
        )
        record, = build_problem_records(result, self.tolerances)
        self.assertIn("可見本體長度不足", record.description)
        self.assertIn("D=1500.0 mm", record.description)
        self.assertIn("門檻=450.0 mm", record.description)
        self.assertIn("左側=300.0 mm", record.description)
        self.assertNotIn("opaque", record.description)

        item = ReviewItem(
            "unresolved:corner_brace:CB", "待修-CB", "corner_brace",
            "unresolved", None, ("CB",), (), (), "unresolved", (), "error",
        )
        plan = plan_corner_brace_repair(
            result, item, base_revision=0, review_items=(item,),
            tolerances=self.tolerances,
        )
        self.assertNotEqual("body_relationship_selection", plan.selection_mode)
        self.assertFalse(any(
            candidate.selection_mode == "body_relationship_selection"
            for candidate in plan.candidates
        ))
        self.assertTrue(any("可見本體長度不足" in text for text in plan.diagnostics))


if __name__ == "__main__":
    unittest.main()
