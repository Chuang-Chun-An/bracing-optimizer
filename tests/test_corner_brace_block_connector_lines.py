"""Connector lines inside a recognized CornerBrace block no longer block import.

Change skip-connector-lines-in-corner-brace-blocks (user 2026-12-17): inside one
top-level INSERT whose admitted Bodies all became formally connected
CornerBraces, possible Bodies stopped only by ``zero_finite_relationships`` are
typed as ``block_non_corner_lines`` before any message exists, and the block
gets one non-blocking reminder. Every other case keeps the original stop.
"""
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

import dxf_import.corner_brace_activation as activation
from dxf_import.corner_brace_body_disposition import (
    BLOCK_NON_CORNER_LINES_STATUS,
    corner_brace_blocking_admissions,
    is_connector_line_stop,
    single_insert_source_handle,
)
from dxf_import.importer import DXFImporter, import_dxf
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.validation import (
    FORMATTER_DESCRIPTION_CODES,
    _PROBLEM_DESCRIPTION_FORMATTERS,
)
from tests.dxf_waler_fixtures import add_waler_face
from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH
from tests.test_corner_brace_pair_insert_source_models import _MIDDLE_LINES, _SEPARATE_PAIR

STOPPED = "CORNER_BRACE_ADMISSION_STOPPED"
SKIPPED = "CORNER_BRACE_BLOCK_EXTRA_LINES_SKIPPED"
_OPERATION = activation._CornerBraceRecognitionOperation
# The y29 first-floor layer roles used by the investigation snapshots.
Y29_LAYER_ROLES = {
    "ES-壓樑": "beam", "ES-LH350x350": "strut", "ES-C300x90": "beam",
    "ES-(大斜撐)_支撐": "brace", "第一層圍令": "waler", "ES_角撐": "corner_brace",
    "ES_角撐400": "corner_brace", "第二層圍令": "waler_secondary", "ES-托梁": "beam",
    "ES-圍令背填": "continuous_wall", "SE-DW": "auxiliary",
}
_ORIGINAL_FINALIZE = _OPERATION.finalize_result_body_dispositions


def _import(extra_lines=_MIDDLE_LINES, *, strut=True, compare_without_retirement=False):
    """Import one saved drawing; optionally the same file again with D2 off."""
    doc = ezdxf.new("R2010")
    for layer in ("WALER", "STRUT", "CORNER"):
        doc.layers.add(layer)
    model = doc.modelspace()
    add_waler_face(model, (0, 0), (2000, 0), offset=(0, -350), dxfattribs={"layer": "WALER"})
    add_waler_face(model, (0, 2000), (2000, 2000), offset=(0, 350), dxfattribs={"layer": "WALER"})
    if strut:
        model.add_line((1000, 0), (1000, 2000), dxfattribs={"layer": "STRUT"})
    block = doc.blocks.new("PAIR")
    for first_start, first_end, second_start, second_end in _SEPARATE_PAIR:
        block.add_line(first_start, first_end)
        block.add_line(second_start, second_end)
        block.add_line(first_start, second_start)
        block.add_line(first_end, second_end)
    for start, end in extra_lines:
        block.add_line(start, end)
    insert = model.add_blockref("PAIR", (0, 0), dxfattribs={"layer": "CORNER"})
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "pair.dxf"
        doc.saveas(path)
        roles = {"WALER": "waler", "STRUT": "strut", "CORNER": "corner_brace"}
        result = import_dxf(path, layer_roles=roles)
        if compare_without_retirement:
            with _without_retirement():
                return result, insert.dxf.handle, import_dxf(path, layer_roles=roles)
    return result, insert.dxf.handle


@contextmanager
def _without_retirement():
    """The same finalizer with D2 turned off: every deferred stop is published."""
    with patch.object(_OPERATION, "_retire_block_connector_lines",
                      lambda self, dispositions, *args: (list(dispositions), {})):
        yield


def _axes(result):
    return sorted(
        tuple((round(point[0], 3), round(point[1], 3)) for point in (member.world_start, member.world_end))
        for member in result.corner_braces)


def _connections(result):
    return sorted((c.waler_id, c.strut_id, round(c.fixed_length_mm, 3))
                  for c in result.corner_brace_connections)


class ConnectorLinesInsideBlockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.handle, cls.original = _import(compare_without_retirement=True)

    def test_connector_lines_do_not_block_and_get_one_reminder(self):
        result = self.result
        self.assertFalse(any(message.code == STOPPED for message in result.messages))
        reminders = [message for message in result.messages if message.code == SKIPPED]
        self.assertEqual(1, len(reminders))
        reminder, = reminders
        self.assertEqual("warning", reminder.severity)
        self.assertEqual("corner_brace", reminder.role)
        self.assertEqual((self.handle,), reminder.source_handles)
        self.assertEqual("CornerBrace block lines skipped; lines=4", reminder.message)
        self.assertEqual((), corner_brace_blocking_admissions(result))
        self.assertTrue(result.can_import)
        statuses = Counter((row.status, row.blocking, row.admission.admitted)
                           for row in result._corner_brace_body_dispositions)
        self.assertEqual(4, statuses[(BLOCK_NON_CORNER_LINES_STATUS, False, False)])
        self.assertEqual(0, sum(count for (status, blocking, admitted), count in statuses.items()
                                if not admitted and blocking))

    def test_corner_braces_admissions_and_original_stops_are_unchanged(self):
        result, original = self.result, self.original
        self.assertEqual(2, len(result.corner_braces))
        self.assertEqual(_axes(original), _axes(result))
        self.assertEqual(_connections(original), _connections(result))
        self.assertEqual(original._corner_brace_admission_evidence,
                         result._corner_brace_admission_evidence)
        self.assertEqual(original.corner_brace_body_evidence, result.corner_brace_body_evidence)
        # Without the decision the same four stops are published; the retired
        # dispositions keep exactly those diagnostics as evidence.
        original_stops = [message for message in original.messages if message.code == STOPPED]
        self.assertEqual(4, len(original_stops))
        self.assertFalse(original.can_import)
        retired = [row for row in result._corner_brace_body_dispositions
                   if row.status == BLOCK_NON_CORNER_LINES_STATUS]
        self.assertEqual(sorted(original_stops, key=repr),
                         sorted((row.original_diagnostic for row in retired), key=repr))
        self.assertTrue(all(is_connector_line_stop(row.admission) for row in retired))
        # Other messages and their relative order are untouched.
        self.assertEqual([m for m in original.messages if m.code != STOPPED],
                         [m for m in result.messages if m.code != SKIPPED])

    def test_review_description_is_plain_and_classified(self):
        reminder, = [message for message in self.result.messages if message.code == SKIPPED]
        text = _PROBLEM_DESCRIPTION_FORMATTERS[SKIPPED](reminder)
        self.assertIn("角撐圖塊內有 4 條線找不到圍令，未辨識為角撐，已略過，不影響匯入", text)
        self.assertIn(SKIPPED, FORMATTER_DESCRIPTION_CODES)


class ConnectorLineDecisionGuardTests(unittest.TestCase):
    """Run the real decision on the live route with one condition broken each time."""

    @classmethod
    def setUpClass(cls):
        cls.outcomes = {}

        def observe(operation, result):
            walers = {member.id: member for member in result.walers}
            struts = {member.id: member for member in result.struts}
            rows = list(result._corner_brace_body_dispositions)
            stops = [row for row in rows if not row.admission.admitted]
            admitted = [row for row in rows if row.admission.admitted]
            corner_source = admitted[0].selected_source_ids[0][0]

            def decide(variant):
                decided, skipped = operation._retire_block_connector_lines(
                    variant, result.corner_braces, result.corner_brace_connections, walers, struts)
                return (sum(row.status == BLOCK_NON_CORNER_LINES_STATUS for row in decided),
                        skipped)

            def with_stop(index, **changes):
                variant = list(rows)
                variant[rows.index(stops[index])] = replace(stops[index], **changes)
                return variant

            cls.outcomes["actual"] = decide(rows)
            cls.outcomes["other_reason"] = decide(with_stop(0, admission=replace(
                stops[0].admission,
                rejection_reasons=("multiple_finite_relationships",))))
            cls.outcomes["shared_source"] = decide(with_stop(
                0, selected_source_ids=((corner_source,),)))
            cls.outcomes["other_blocking"] = decide(with_stop(0, status="unresolved"))
            loose_audit = replace(stops[0].source_audit, raw_source_refs=tuple(
                replace(ref, instance_path=(ref.source_handle,))
                for ref in stops[0].source_audit.raw_source_refs))
            cls.outcomes["loose_lines"] = decide([
                replace(row, source_audit=loose_audit) for row in rows])
            with patch.object(activation, "_formally_connected",
                              lambda row, *args: row is not admitted[0]):
                cls.outcomes["one_corner_failed"] = decide(rows)
            route = operation._roots[stops[0].root_key]
            operation.record(replace(route, ownership_blocked=True))
            cls.outcomes["ownership_blocked"] = decide(rows)
            operation.record(replace(route, pending_stop_messages=()))
            cls.outcomes["already_published"] = decide(rows)
            operation.record(route)
            return _ORIGINAL_FINALIZE(operation, result)

        with patch.object(_OPERATION, "finalize_result_body_dispositions", observe):
            cls.result, cls.handle = _import()

    def test_actual_block_retires_all_four_lines(self):
        self.assertEqual(4, self.outcomes["actual"][0])
        self.assertEqual((self.handle, 4), next(iter(self.outcomes["actual"][1].values())))

    def test_each_broken_condition_keeps_every_stop(self):
        for name in ("other_reason", "shared_source", "other_blocking", "loose_lines",
                     "one_corner_failed", "ownership_blocked", "already_published"):
            with self.subTest(name):
                self.assertEqual((0, {}), self.outcomes[name])

    def test_published_result_is_unchanged_by_the_probes(self):
        self.assertEqual(1, sum(message.code == SKIPPED for message in self.result.messages))
        self.assertFalse(any(message.code == STOPPED for message in self.result.messages))


class ConnectorLineEndToEndGuardTests(unittest.TestCase):
    def test_block_without_connected_corner_braces_keeps_blocking(self):
        result, _handle = _import(strut=False)
        self.assertFalse(result.corner_brace_connections)
        self.assertFalse(any(message.code == SKIPPED for message in result.messages))
        self.assertFalse(any(row.status == BLOCK_NON_CORNER_LINES_STATUS
                             for row in result._corner_brace_body_dispositions))
        self.assertFalse(result.can_import)


class SourceModelConflictTests(unittest.TestCase):
    def test_block_with_multiple_models_error_keeps_its_stops(self):
        # Force the source-model proof to fail, as the pair-insert tests do.
        with patch.object(_OPERATION, "_jointly_processed_distinct_models",
                          classmethod(lambda cls, route, candidates: False)):
            result, handle = _import()
        codes = Counter(message.code for message in result.messages)
        self.assertEqual(1, codes["MULTIPLE_MODELS_FROM_ONE_SOURCE"])
        self.assertEqual(4, codes[STOPPED])
        self.assertEqual(0, codes[SKIPPED])
        self.assertFalse(any(row.status == BLOCK_NON_CORNER_LINES_STATUS
                             for row in result._corner_brace_body_dispositions))
        self.assertFalse(result.can_import)


class SourceHandleHelperTests(unittest.TestCase):
    def test_single_insert_source_handle(self):
        self.assertEqual("A", single_insert_source_handle(
            [("A", ("A", "L1")), ("A", ("A", "L2"))]))
        for refs in (
            [("A", ("A", "L1")), ("B", ("B", "L2"))],   # composite root
            [("A", ("A",))],                            # loose line
            [("A", ())],
            [("A", ("B", "L1"))],
            [],
        ):
            with self.subTest(refs=refs):
                self.assertIsNone(single_insert_source_handle(refs))


@unittest.skipUnless(Y29_FIRST_FLOOR_DXF_PATH.exists(), "y29 first-floor asset missing")
class Y29ConnectorLinesTests(unittest.TestCase):
    """Slow: y29 first floor JIB40-2/JIB40-4 blocks (152 stops before this change)."""

    @classmethod
    def setUpClass(cls):
        importer = DXFImporter(str(Y29_FIRST_FLOOR_DXF_PATH)).read()
        workflow = DXFReviewWorkflow(importer, str(Y29_FIRST_FLOOR_DXF_PATH),
                                     support_design_enabled=True, support_design_version=2)
        workflow.recognize({layer: role for layer, role in Y29_LAYER_ROLES.items()
                            if layer in importer.layer_names})
        cls.result = workflow.result

    def test_block_connector_lines_no_longer_stop_import(self):
        messages = Counter(message.code for message in self.result.messages)
        self.assertEqual(0, messages[STOPPED])
        self.assertEqual(38, messages[SKIPPED])
        reminders = [message for message in self.result.messages if message.code == SKIPPED]
        self.assertEqual(38, len({message.source_handles for message in reminders}))
        self.assertTrue(all(message.message.endswith("lines=4") for message in reminders))
        self.assertEqual(75, len(self.result.corner_braces))
        statuses = Counter(row.status for row in self.result._corner_brace_body_dispositions)
        self.assertEqual(152, statuses[BLOCK_NON_CORNER_LINES_STATUS])
        self.assertEqual(2, statuses["unresolved"])


if __name__ == "__main__":
    unittest.main()
