"""One INSERT drawing a left/right CornerBrace pair is two legal source models.

Change fix-corner-brace-pair-insert-source-models: when source units alone are
unproved, the complete-root joint result may settle the source-model check, but
never bypass real duplicates, extra admitted Bodies, shared source lines or
Ownership blocks.
"""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

import dxf_import.corner_brace_activation as activation
import dxf_import.corner_brace_body_selection as body_selection
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file, import_dxf
from tests.dxf_waler_fixtures import add_waler_face
from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH
from tests.test_corner_brace_body_ranking import Y1A_FINITE_SUPPORTS, Y1A_MEMBERS
from tests.test_corner_brace_body_selection_activation import _activated
from tests.test_dxf_bim_block_recognition import LAYER_USE_TO_ROLE

MULTIPLE = "MULTIPLE_MODELS_FROM_ONE_SOURCE"
STOPPED = "CORNER_BRACE_ADMISSION_STOPPED"
SKIPPED = "CORNER_BRACE_BLOCK_EXTRA_LINES_SKIPPED"
_OPERATION = activation._CornerBraceRecognitionOperation

# Brace rails as (first_start, first_end, second_start, second_end).
_SEPARATE_PAIR = (
    ((80., 190.), (680., 990.), (320., 10.), (920., 810.)),
    ((1680., 10.), (1080., 810.), (1920., 190.), (1320., 990.)),
)
_TOUCHING_PAIR = (
    ((80., 190.), (880., 1256.6666666667), (320., 10.), (1120., 1076.6666666667)),
    ((1680., 10.), (880., 1076.6666666667), (1920., 190.), (1120., 1256.6666666667)),
)
# Four 600 mm lines between the braces, like y29 JIB40-2; they pair into
# possible Bodies that fail CornerBrace admission.
_MIDDLE_LINES = tuple(((700., y), (1300., y)) for y in (1400., 1475., 1800., 1875.))
_EXPECTED_AXES = {
    ((125.0, 0.0), (1000.0, 1166.667)),
    ((1000.0, 1166.667), (1875.0, 0.0)),
}


def _import_pair(braces, extra_lines=()):
    doc = ezdxf.new("R2010")
    for layer in ("WALER", "STRUT", "CORNER"):
        doc.layers.add(layer)
    model = doc.modelspace()
    add_waler_face(model, (0, 0), (2000, 0), offset=(0, -350), dxfattribs={"layer": "WALER"})
    add_waler_face(model, (0, 2000), (2000, 2000), offset=(0, 350), dxfattribs={"layer": "WALER"})
    model.add_line((1000, 0), (1000, 2000), dxfattribs={"layer": "STRUT"})
    block = doc.blocks.new("PAIR")
    for first_start, first_end, second_start, second_end in braces:
        block.add_line(first_start, first_end)
        block.add_line(second_start, second_end)
        block.add_line(first_start, second_start)
        block.add_line(first_end, second_end)
    for start, end in extra_lines:
        block.add_line(start, end)
    model.add_blockref("PAIR", (0, 0), dxfattribs={"layer": "CORNER"})
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "pair.dxf"
        doc.saveas(path)
        return import_dxf(path, layer_roles={"WALER": "waler", "STRUT": "strut", "CORNER": "corner_brace"})


def _axes(result):
    return {
        tuple((round(point[0], 3), round(point[1], 3)) for point in (member.world_start, member.world_end))
        for member in result.corner_braces
    }


def _without_joint_fallback():
    return patch.object(_OPERATION, "_jointly_processed_distinct_models",
                        classmethod(lambda cls, route, candidates: False))


class SyntheticPairInsertTests(unittest.TestCase):
    def assert_pair(self, braces, extra_lines=()):
        with _without_joint_fallback():
            before = _import_pair(braces, extra_lines)
        after = _import_pair(braces, extra_lines)
        # The scenario really reaches the joint fallback: without it, it fails.
        self.assertEqual(1, sum(message.code == MULTIPLE for message in before.messages))
        self.assertFalse(any(message.code == MULTIPLE for message in after.messages))
        self.assertEqual(_EXPECTED_AXES, _axes(after))
        self.assertEqual(_axes(before), _axes(after))
        # skip-connector-lines-in-corner-brace-blocks: while the source-model
        # proof fails, the middle lines keep their original stops; once the
        # joint result proves two models they become one non-blocking reminder.
        connector_codes = {MULTIPLE, STOPPED, SKIPPED}
        self.assertEqual(
            [message for message in before.messages if message.code not in connector_codes],
            [message for message in after.messages if message.code not in connector_codes],
        )
        before_stops = [message for message in before.messages if message.code == STOPPED]
        after_codes = [message.code for message in after.messages]
        self.assertEqual(4 if extra_lines else 0, len(before_stops))
        self.assertFalse(any(message.code == SKIPPED for message in before.messages))
        self.assertNotIn(STOPPED, after_codes)
        self.assertEqual(1 if extra_lines else 0, after_codes.count(SKIPPED))
        retired = [row.original_diagnostic for row in after._corner_brace_body_dispositions
                   if row.status == "block_non_corner_lines"]
        self.assertEqual(sorted(map(repr, before_stops)), sorted(map(repr, retired)))

    def test_middle_lines_that_fail_admission_are_not_a_third_brace(self):
        self.assert_pair(_SEPARATE_PAIR, _MIDDLE_LINES)

    def test_touching_complete_braces_are_two_models(self):
        self.assert_pair(_TOUCHING_PAIR)

    def test_touching_braces_with_middle_lines_are_two_models(self):
        self.assert_pair(_TOUCHING_PAIR, _MIDDLE_LINES)


class JointFallbackGuardTests(unittest.TestCase):
    """Exercise the joint fallback on the actual touching-pair route."""

    @classmethod
    def setUpClass(cls):
        captured = []
        original = _OPERATION._jointly_processed_distinct_models.__func__

        def capture(owner, route, candidates):
            captured.append((route, tuple(candidates)))
            return original(owner, route, candidates)

        with patch.object(_OPERATION, "_jointly_processed_distinct_models", classmethod(capture)):
            _import_pair(_TOUCHING_PAIR)
        assert len(captured) == 1, captured
        cls.route, cls.candidates = captured[0]

    def decide(self, route=None, candidates=None):
        return _OPERATION._jointly_processed_distinct_models(
            self.route if route is None else route,
            self.candidates if candidates is None else candidates)

    def test_actual_route_needs_the_joint_fallback(self):
        self.assertFalse(self.route.unit_plan.proved)
        self.assertEqual(("single_body_unit_not_proved",), self.route.unit_plan.reasons)
        self.assertEqual(2, sum(score.admitted for score in self.route.body_ranking.scores))
        self.assertTrue(self.decide())

    def test_duplicates_forgeries_and_missing_candidates_still_fail(self):
        first, second = self.candidates
        forged = replace(first, corner_brace_body_evidence=replace(
            first.corner_brace_body_evidence, midline=((0., 0.), (1000., 0.))))
        for candidates in (
            (first, first),
            (forged, second),
            (replace(first, corner_brace_body_resolution="multiple"), second),
            (replace(first, handles=("FOREIGN",)), second),
            (first,),
        ):
            with self.subTest(count=len(candidates)):
                self.assertFalse(self.decide(candidates=candidates))

    def test_extra_admitted_body_shared_lines_and_other_reasons_still_fail(self):
        ranking = self.route.body_ranking
        extra = replace(ranking.scores[0], body_signature="CORE-BODY:EXTRA", admitted=True)
        for route in (
            replace(self.route, body_ranking=replace(ranking, scores=(*ranking.scores, extra))),
            replace(self.route, body_ranking=replace(ranking, reasons=())),
            replace(self.route, body_ranking=replace(ranking, reasons=("ambiguous",))),
            replace(self.route, unit_plan=replace(
                self.route.unit_plan, reasons=("original_scope_proof_mismatch",))),
        ):
            with self.subTest(reasons=route.body_ranking.reasons, plan=route.unit_plan.reasons):
                self.assertFalse(self.decide(route=route))
        with patch.object(body_selection, "_body_source_ids", return_value=frozenset({"SHARED"})):
            self.assertFalse(self.decide())
        self.assertTrue(self.decide())

    def test_unproved_units_with_admitted_cross_unit_bodies_still_fail(self):
        # Y1A: besides both winners, four admitted cross-unit combinations exist.
        # Without unit proof they stay unresolved third candidates.
        with _activated(Y1A_FINITE_SUPPORTS,
                waler_lines=(Y1A_MEMBERS[0],), strut_lines=(Y1A_MEMBERS[1],)) as (
                    operation, roles, _messages, group):
            operation.project_candidates(roles, [])
            route = operation._roots[group.key]
            candidates = roles["corner_brace"]
            handle = next(iter(group.handles))
            self.assertGreater(sum(score.admitted for score in route.body_ranking.scores), len(candidates))
            self.assertTrue(operation.independent_source_models(candidates, handle))
            operation.record(replace(route,
                unit_plan=replace(route.unit_plan, reasons=("single_body_unit_not_proved",)),
                body_ranking=replace(route.body_ranking,
                    reasons=("single_body_unit_not_proved", "source_units_unproved"))))
            self.assertFalse(operation.independent_source_models(candidates, handle))
            operation.record(replace(route, ownership_blocked=True))
            self.assertFalse(operation.independent_source_models(candidates, handle))
            operation.record(route)


@unittest.skipUnless(Y29_FIRST_FLOOR_DXF_PATH.exists(), "y29 first-floor asset missing")
class Y29PairInsertTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        importer = DXFImporter(Y29_FIRST_FLOOR_DXF_PATH)
        roles = {layer: LAYER_USE_TO_ROLE[usage]
                 for layer, usage in default_layer_mapping_for_file(Y29_FIRST_FLOOR_DXF_PATH).items()
                 if layer in importer.layer_names and usage in LAYER_USE_TO_ROLE}
        cls.result = importer.convert(layer_roles=roles)

    def test_jib40_2_pairs_are_not_critical_and_keep_their_axes(self):
        self.assertFalse(any(message.code == MULTIPLE for message in self.result.messages))
        pair = sorted(
            tuple((round(point[0]), round(point[1])) for point in (member.world_start, member.world_end))
            for member in self.result.corner_braces if member.source_handles == ("16A269",)
        )
        self.assertEqual([
            ((1342116, 312630), (1343616, 314130)),
            ((1344616, 314130), (1346116, 312630)),
        ], pair)


if __name__ == "__main__":
    unittest.main()
