from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import math
import json
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

import dxf_import
import dxf_import.importer as importer_module
from dxf_import.importer import (
    DXFImporter,
    Y05_LAYER_MAPPING,
    Y1A_LAYER_MAPPING,
    Y29_FIRST_FLOOR_LAYER_MAPPING,
    Y29_LAYER_MAPPING,
)
from dxf_import.models import GeometryTolerances
from dxf_import.waler_contact_face import (
    WalerEnvelopeStatus,
    extract_waler_envelope_facts,
)
from dxf_import.waler_topology_recovery import (
    WalerTopologyInterpretation,
    WalerTopologyRecoveryOutcome,
    WalerTopologyRecoveryStatus,
    WalerVirtualClosure,
    recover_waler_source_topology,
)
from tests.sample_dxf_assets import (
    Y05_DXF_PATH,
    Y1A_DXF_PATH,
    Y29_DXF_PATH,
    Y29_FIRST_FLOOR_DXF_PATH,
)


LAYER_ROLE_BY_LABEL = {
    "圍令（第一層）": "waler",
    "圍令（第二層）": "waler_secondary",
    "支撐": "strut",
    "斜撐": "brace",
    "角撐": "corner_brace",
    "中間柱": "column",
    "托梁": "beam",
    "連續壁": "continuous_wall",
    "輔助線": "auxiliary",
    "忽略": "ignore",
}


def _envelope_class(status: WalerEnvelopeStatus) -> str:
    if status in {WalerEnvelopeStatus.RECOGNIZED, WalerEnvelopeStatus.SINGLE_LINE}:
        return "recognized"
    return status.value


def _face_key(faces):
    return tuple(
        tuple(tuple(round(float(value), 9) for value in point) for point in face)
        for face in faces
    )


def characterize_waler_fixture(path: Path, mapping):
    """Compare current extraction with the unattached recovery authority tier."""

    rows = []
    original_candidate = importer_module._candidate_from_group
    original_hatch = importer_module.recognize_hatch_waler

    def record_group(group, role, tolerances):
        candidate, messages = original_candidate(group, role, tolerances)
        if role != "waler":
            return candidate, messages
        handles = tuple(sorted(str(handle).strip().upper() for handle in group.handles))
        raw_segments = tuple(
            segment
            for primitive in group.primitives
            for segment in primitive.segments()
        )
        if candidate is None:
            rows.append(
                {
                    "handles": handles,
                    "before": "unresolved",
                    "after": "unresolved",
                    "before_method": "candidate_unresolved",
                    "after_method": "candidate_unresolved",
                    "before_faces": (),
                    "after_faces": (),
                    "closures": (),
                }
            )
            return candidate, messages

        qualified_faces = (
            candidate.boundary_lines
            if candidate.recognition_method == "mline_center_path"
            else None
        )
        recognized_component_faces = (
            candidate.boundary_lines
            if (
                qualified_faces is None
                and str(group.root_entity_type).strip().upper() == "INSERT"
                and candidate.recognition_method == "parallel_edges_midline"
            )
            else None
        )
        baseline = extract_waler_envelope_facts(
            raw_segments,
            tolerances,
            source_handles=handles,
            component_key=group.key,
            qualified_exterior_faces=qualified_faces,
            recognized_component_faces=recognized_component_faces,
            provenance_kind=(
                "mline_exterior" if qualified_faces is not None else "connected_contour"
            ),
        )
        exact = extract_waler_envelope_facts(
            raw_segments,
            tolerances,
            source_handles=handles,
            component_key=group.key,
            qualified_exterior_faces=qualified_faces,
            provenance_kind=(
                "mline_exterior" if qualified_faces is not None else "connected_contour"
            ),
        )
        recovery = None
        after_status = exact.status
        after_facts = exact.facts
        after_method = (
            exact.facts[0].provenance_kind
            if len(exact.facts) == 1
            else exact.status.value
        )
        closures = ()
        if exact.status is WalerEnvelopeStatus.UNRESOLVED:
            recovery = recover_waler_source_topology(raw_segments, tolerances)
            if recovery.status is WalerTopologyRecoveryStatus.RECOGNIZED:
                after_status = WalerEnvelopeStatus.RECOGNIZED
                after_facts = ()
                after_method = "topology_recovered"
                interpretation = recovery.interpretations[0]
                closures = tuple(
                    {
                        "start": closure.start,
                        "end": closure.end,
                        "distance_mm": closure.distance_mm,
                        "terminal_side": closure.terminal_side,
                    }
                    for closure in interpretation.virtual_closures
                )
                after_faces = _face_key(interpretation.outer_faces)
            elif recovery.status is WalerTopologyRecoveryStatus.AMBIGUOUS:
                after_status = WalerEnvelopeStatus.AMBIGUOUS
                after_facts = ()
                after_method = "topology_recovery_ambiguous"
                after_faces = tuple(
                    _face_key(item.outer_faces)
                    for item in recovery.interpretations
                )
            else:
                after_status = baseline.status
                after_facts = baseline.facts
                after_method = (
                    baseline.facts[0].provenance_kind
                    if len(baseline.facts) == 1
                    else baseline.status.value
                )
                after_faces = tuple(
                    _face_key(fact.outer_faces) for fact in baseline.facts
                )
        else:
            after_faces = tuple(_face_key(fact.outer_faces) for fact in after_facts)

        before_method = (
            baseline.facts[0].provenance_kind
            if len(baseline.facts) == 1
            else baseline.status.value
        )
        rows.append(
            {
                "handles": handles,
                "before": _envelope_class(baseline.status),
                "after": _envelope_class(after_status),
                "before_method": before_method,
                "after_method": after_method,
                "before_faces": tuple(
                    _face_key(fact.outer_faces) for fact in baseline.facts
                ),
                "after_faces": after_faces,
                "closures": closures,
            }
        )
        return candidate, messages

    def record_hatch(source, tolerances):
        outcome = original_hatch(source, tolerances)
        handles = (str(source.handle).strip().upper(),)
        status = "recognized" if outcome.status == "recognized" else "unresolved"
        rows.append(
            {
                "handles": handles,
                "before": status,
                "after": status,
                "before_method": "hatch_exterior",
                "after_method": "hatch_exterior",
                "before_faces": _face_key(outcome.exterior_segments),
                "after_faces": _face_key(outcome.exterior_segments),
                "closures": (),
            }
        )
        return outcome

    importer = DXFImporter(path).read()
    roles = {
        layer: LAYER_ROLE_BY_LABEL[label]
        for layer, label in mapping.items()
        if layer in importer.layer_names
    }
    with patch.object(importer_module, "_candidate_from_group", record_group), patch.object(
        importer_module,
        "recognize_hatch_waler",
        record_hatch,
    ):
        importer.convert(layer_roles=roles)
    rows.sort(key=lambda row: row["handles"])
    return tuple(rows)


class WalerTopologyRecoveryModelTests(unittest.TestCase):
    def test_named_gap_tolerance_defaults_to_five_mm_at_the_tail(self):
        defaults = GeometryTolerances()

        self.assertEqual(defaults.waler_topology_recovery_gap_mm, 5.0)
        self.assertEqual(
            GeometryTolerances(material_width_tolerance_mm=2.0).material_width_tolerance_mm,
            2.0,
        )

    def test_recovery_types_are_immutable(self):
        closure = WalerVirtualClosure(
            start=(0.0, 0.0),
            end=(0.0, 1.5),
            distance_mm=1.5,
            terminal_side="low",
        )
        interpretation = WalerTopologyInterpretation(
            outer_faces=(((0.0, 0.0), (1000.0, 0.0)), ((0.0, 400.0), (1000.0, 400.0))),
            provisional_axis=((0.0, 200.0), (1000.0, 200.0)),
            source_width=400.0,
            terminal_evidence_indices=(2, 3),
            evidence_indices=(0, 1, 2, 3),
            virtual_closures=(closure,),
        )
        outcome = WalerTopologyRecoveryOutcome(
            WalerTopologyRecoveryStatus.RECOGNIZED,
            (interpretation,),
        )

        self.assertEqual(outcome.interpretations[0].virtual_closures, (closure,))
        with self.assertRaises(FrozenInstanceError):
            closure.distance_mm = 2.0

    def test_recovery_types_are_not_exported_from_package_root(self):
        self.assertFalse(hasattr(dxf_import, "WalerVirtualClosure"))
        self.assertFalse(hasattr(dxf_import, "WalerTopologyRecoveryOutcome"))


class WalerTopologyRecoveryBoundaryTests(unittest.TestCase):
    @staticmethod
    def rectangle_with_top_left_gap(gap_mm: float):
        return (
            ((0.0, 0.0), (1000.0, 0.0)),
            ((0.0, 400.0), (1000.0, 400.0)),
            ((0.0, 0.0), (0.0, 400.0 - gap_mm)),
            ((1000.0, 0.0), (1000.0, 400.0)),
        )

    def test_one_point_five_mm_corner_gap_is_recovered_without_mutation(self):
        segments = self.rectangle_with_top_left_gap(1.5)

        outcome = recover_waler_source_topology(segments)

        self.assertEqual(outcome.status, WalerTopologyRecoveryStatus.RECOGNIZED)
        self.assertEqual(segments, self.rectangle_with_top_left_gap(1.5))
        self.assertEqual(len(outcome.interpretations), 1)
        closures = outcome.interpretations[0].virtual_closures
        self.assertEqual(len(closures), 1)
        self.assertAlmostEqual(closures[0].distance_mm, 1.5)
        self.assertEqual(
            {closures[0].start, closures[0].end},
            {(0.0, 400.0), (0.0, 398.5)},
        )

    def test_exact_five_mm_corner_gap_is_inclusive(self):
        outcome = recover_waler_source_topology(
            self.rectangle_with_top_left_gap(5.0)
        )

        self.assertEqual(outcome.status, WalerTopologyRecoveryStatus.RECOGNIZED)
        self.assertAlmostEqual(
            outcome.interpretations[0].virtual_closures[0].distance_mm,
            5.0,
        )

    def test_gap_just_over_five_mm_is_not_applicable(self):
        outcome = recover_waler_source_topology(
            self.rectangle_with_top_left_gap(5.000001)
        )

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )
        self.assertEqual(outcome.interpretations, ())

    def test_missing_whole_terminal_boundary_is_not_created(self):
        outcome = recover_waler_source_topology(
            self.rectangle_with_top_left_gap(1.5)[:-1]
        )

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )

    def test_endpoint_is_not_projected_to_longitudinal_midspan(self):
        segments = (
            ((0.0, 0.0), (1000.0, 0.0)),
            ((0.0, 400.0), (1000.0, 400.0)),
            ((500.0, 0.0), (500.0, 400.0)),
            ((1000.0, 0.0), (1000.0, 400.0)),
        )

        outcome = recover_waler_source_topology(segments)

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )

    def test_connector_to_connector_gap_is_not_healed(self):
        segments = (
            ((0.0, 0.0), (1000.0, 0.0)),
            ((0.0, 400.0), (1000.0, 400.0)),
            ((0.0, 0.0), (0.0, 199.5)),
            ((0.0, 200.5), (0.0, 400.0)),
            ((1000.0, 0.0), (1000.0, 400.0)),
        )

        outcome = recover_waler_source_topology(segments)

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )

    def test_parallel_rails_are_not_connected_to_each_other(self):
        outcome = recover_waler_source_topology(
            (
                ((0.0, 0.0), (1000.0, 0.0)),
                ((0.0, 200.0), (1000.0, 200.0)),
                ((0.0, 400.0), (1000.0, 400.0)),
            )
        )

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )

    def test_terminal_fragments_are_not_closed_to_each_other(self):
        outcome = recover_waler_source_topology(
            (
                ((0.0, 0.0), (1000.0, 0.0)),
                ((0.0, 400.0), (1000.0, 400.0)),
                ((0.0, 0.0), (0.0, 198.5)),
                ((0.0, 201.5), (0.0, 400.0)),
                ((1000.0, 0.0), (1000.0, 400.0)),
            )
        )

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )


class WalerTopologyRecoveryUniquenessTests(unittest.TestCase):
    @staticmethod
    def rectangle(x_offset: float = 0.0):
        return (
            ((x_offset, 0.0), (x_offset + 1000.0, 0.0)),
            ((x_offset, 400.0), (x_offset + 1000.0, 400.0)),
            ((x_offset, 0.0), (x_offset, 398.5)),
            ((x_offset + 1000.0, 0.0), (x_offset + 1000.0, 400.0)),
        )

    def test_two_complete_component_interpretations_are_ambiguous(self):
        outcome = recover_waler_source_topology(
            (*self.rectangle(), *self.rectangle(2000.0))
        )

        self.assertEqual(outcome.status, WalerTopologyRecoveryStatus.AMBIGUOUS)
        self.assertEqual(len(outcome.interpretations), 2)

    def test_branch_touching_terminal_boundary_rejects_hypothesis(self):
        outcome = recover_waler_source_topology(
            (
                *self.rectangle(),
                ((0.0, 200.0), (75.0, 200.0)),
            )
        )

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )

    def test_self_intersecting_terminal_path_rejects_hypothesis(self):
        outcome = recover_waler_source_topology(
            (
                ((0.0, 0.0), (1000.0, 0.0)),
                ((0.0, 400.0), (1000.0, 400.0)),
                ((0.0, 0.0), (300.0, 300.0)),
                ((300.0, 300.0), (300.0, 100.0)),
                ((300.0, 100.0), (0.0, 400.0)),
                ((1000.0, 0.0), (1000.0, 400.0)),
            )
        )

        self.assertEqual(
            outcome.status,
            WalerTopologyRecoveryStatus.NOT_APPLICABLE,
        )

    def test_short_internal_detail_does_not_change_outer_envelope(self):
        baseline = recover_waler_source_topology(self.rectangle())
        with_detail = recover_waler_source_topology(
            (*self.rectangle(), ((450.0, 200.0), (500.0, 200.0)))
        )

        self.assertEqual(baseline.status, WalerTopologyRecoveryStatus.RECOGNIZED)
        self.assertEqual(with_detail.status, WalerTopologyRecoveryStatus.RECOGNIZED)
        self.assertEqual(
            baseline.interpretations[0].outer_faces,
            with_detail.interpretations[0].outer_faces,
        )

    def test_entity_order_direction_and_traversal_are_deterministic(self):
        segments = self.rectangle()
        permuted = tuple(
            (end, start) for start, end in reversed(segments)
        )

        self.assertEqual(
            recover_waler_source_topology(segments),
            recover_waler_source_topology(permuted),
        )


class Y29FirstFloorTopologyRecoveryRegressionTests(unittest.TestCase):
    TARGETS = {
        "W3": ("19C7DB",),
        "W4": ("16A3E5", "19C45E", "19C493", "19C619"),
        "W6": ("16A3E7", "16AA74", "19C33B", "19C33C"),
    }
    # The drawing revision of 2026-12-10 no longer contains the W7 LINEs
    # 16AA71, 16AA72, 16AA73 and 19C33A.  Their exact WCS endpoints are kept
    # here, in that order, so both gaps and the slope drift stay covered.
    W7_LINES = (
        ((1409951.999998327, 348780.0), (1409951.990218294, 348379.9804918792)),
        ((1409951.990218294, 348379.9804918792), (1353451.990218294, 348379.9804918794)),
        ((1353451.990218294, 348379.9804918794), (1353451.999998327, 348780.0)),
        ((1409951.999998327, 348778.5), (1353451.999998091, 348779.9910477113)),
    )

    @classmethod
    def setUpClass(cls):
        cls.first_importer = DXFImporter(Y29_FIRST_FLOOR_DXF_PATH).read()
        cls.first_roles = {
            layer: LAYER_ROLE_BY_LABEL[label]
            for layer, label in Y29_FIRST_FLOOR_LAYER_MAPPING.items()
            if layer in cls.first_importer.layer_names
        }
        cls.first = cls.first_importer.convert(layer_roles=cls.first_roles)

        cls.test_importer = DXFImporter(Y29_DXF_PATH).read()
        test_roles = {
            layer: LAYER_ROLE_BY_LABEL[label]
            for layer, label in Y29_LAYER_MAPPING.items()
            if layer in cls.test_importer.layer_names
        }
        cls.y29_test = cls.test_importer.convert(layer_roles=test_roles)

        document = ezdxf.new("R2010")
        for layer in ("WALER", "STRUT"):
            document.layers.add(layer)
        cls.w7_handles = tuple(
            document.modelspace().add_line(
                start, end, dxfattribs={"layer": "WALER"}
            ).dxf.handle
            for start, end in cls.W7_LINES
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "w7.dxf"
            document.saveas(path)
            cls.w7 = DXFImporter(path).read().convert(
                layer_roles={"WALER": "waler", "STRUT": "strut"}
            )

    @classmethod
    def source_segments(cls, handles):
        segments = []
        selected = set(handles)
        for source in cls.first.source_geometry:
            if source.source_handle not in selected:
                continue
            segments.extend(zip(source.points, source.points[1:]))
            if source.closed and len(source.points) > 2:
                segments.append((source.points[-1], source.points[0]))
        return tuple(segments)

    def test_first_floor_and_y29_test_are_distinct_fixtures(self):
        self.assertEqual(
            Path(self.first.source_path).resolve(),
            Y29_FIRST_FLOOR_DXF_PATH.resolve(),
        )
        self.assertEqual(
            Path(self.y29_test.source_path).resolve(),
            Y29_DXF_PATH.resolve(),
        )
        self.assertNotEqual(
            Path(self.first.source_path).resolve(),
            Path(self.y29_test.source_path).resolve(),
        )
        self.assertNotEqual(
            self.first.source_fingerprint,
            self.y29_test.source_fingerprint,
        )
        first_identities = {tuple(waler.source_handles) for waler in self.first.walers}
        test_identities = {tuple(waler.source_handles) for waler in self.y29_test.walers}
        self.assertTrue(set(self.TARGETS.values()).issubset(first_identities))
        self.assertTrue(set(self.TARGETS.values()).isdisjoint(test_identities))

    def test_w3_gap_is_polyline_corner_and_recovers_in_production(self):
        source = next(
            geometry
            for geometry in self.first.source_geometry
            if geometry.source_handle == "19C7DB"
        )
        self.assertFalse(source.closed)
        self.assertEqual(
            source.points[0],
            (1391891.246779215, 320129.980719513),
        )
        self.assertEqual(source.points[-1], (1391891.0, 320130.0))
        self.assertAlmostEqual(
            math.dist(source.points[0], source.points[-1]),
            0.247531246839,
            places=9,
        )
        self.assertAlmostEqual(
            math.dist(source.points[0], source.points[1]),
            399.980719520,
            places=6,
        )
        self.assertAlmostEqual(
            math.dist(source.points[-2], source.points[-1]),
            28436.0,
            places=6,
        )

        waler = next(
            item
            for item in self.first.walers
            if item.source_handles == self.TARGETS["W3"]
        )
        self.assertEqual(waler.recognition_method, "waler_source_topology_recovery")
        self.assertFalse(
            any(
                message.code == "WALER_ENVELOPE_UNRESOLVED"
                and message.source_handles == self.TARGETS["W3"]
                for message in self.first.messages
            )
        )

    def test_original_recovery_evidence_is_preserved_but_line_route_obeys_new_gates(self):
        expected = {
            "W4": (0.021249935962, 0.021249935962),
            "W6": (0.019508120720,),
        }
        for label, distances in expected.items():
            with self.subTest(label=label):
                handles = self.TARGETS[label]
                recovery = recover_waler_source_topology(
                    self.source_segments(handles)
                )
                self.assertIs(
                    recovery.status,
                    WalerTopologyRecoveryStatus.RECOGNIZED,
                )
                actual = tuple(
                    sorted(
                        closure.distance_mm
                        for closure in recovery.interpretations[0].virtual_closures
                    )
                )
                self.assertEqual(len(actual), len(distances))
                for measured, target in zip(actual, sorted(distances)):
                    self.assertAlmostEqual(measured, target, places=9)
                waler = next(
                    item for item in self.first.walers
                    if item.source_handles == handles
                )
                self.assertEqual(
                    waler.recognition_method,
                    "loose_line_widest",
                )
                detail = next(
                    message
                    for message in self.first.messages
                    if message.code == "WALER_LOOSE_WIDEST"
                    and message.source_handles == handles
                )
                self.assertIn("maximum matching=1", detail.message)
                self.assertFalse(any(message.code == "WALER_TOPOLOGY_RECOVERED" and message.source_handles == handles
                                     for message in self.first.messages))

    def test_w7_gaps_recover_but_spacing_variation_blocks_the_line_route(self):
        recovery = recover_waler_source_topology(self.W7_LINES)
        self.assertIs(recovery.status, WalerTopologyRecoveryStatus.RECOGNIZED)
        actual = sorted(
            closure.distance_mm
            for closure in recovery.interpretations[0].virtual_closures
        )
        self.assertEqual(len(actual), 2)
        for measured, target in zip(actual, (0.008952288717, 1.5)):
            self.assertAlmostEqual(measured, target, places=9)

        handles = tuple(sorted(self.w7_handles))
        self.assertFalse(any(set(item.source_handles) & set(handles) for item in self.w7.walers))
        self.assertTrue(any(message.code == "WALER_LOOSE_TOPOLOGY_GATE_FAILED"
                            and tuple(sorted(message.source_handles)) == handles
                            for message in self.w7.messages))
        lower, upper = self.w7_handles[1], self.w7_handles[3]
        debug = next(item for item in self.w7.entity_debug if item.handle == lower)
        evidence = json.loads(debug.detail)
        pair = next(pair for pair in evidence["measurements"]
                    if {pair["first"]["handles"][0], pair["second"]["handles"][0]} == {lower, upper})
        self.assertFalse(pair["accepted"])
        self.assertEqual(pair["reason"], "spacing_variation")
        self.assertAlmostEqual(pair["spacing_variation_mm"], 1.4910475919173791)
        self.assertLess(pair["start_difference_mm"], 5)
        self.assertLess(pair["end_difference_mm"], 5)


if __name__ == "__main__":
    unittest.main()
