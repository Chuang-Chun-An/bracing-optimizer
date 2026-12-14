"""Specific connection reasons survive revalidation; reconnection matches recognition.

Change preserve-waler-connection-ambiguity-messages (user decisions 2026-12-14).
"""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import ezdxf

from dxf_import.candidate_points import (
    add_cad_candidate_points,
    apply_candidate_point_selection,
    connect_components_to_walers,
)
from dxf_import.elevation_relations import (
    _retain_specific_connection_reasons,
    revalidate_elevation_relations,
)
from dxf_import.importer import import_dxf
from dxf_import.models import GeometryTolerances, ValidationMessage
from tests.dxf_waler_fixtures import add_waler_face
from tests.test_dxf_bim_block_recognition import (
    WALER_LAYER,
    _add_fragmented_brace_insert,
    _convert_document,
    _new_document,
)

AMBIGUOUS = "AMBIGUOUS_WALER_CONNECTION"
GENERIC_STRUT = {"STRUT_NOT_CONNECTED", "STRUT_ONE_END_NOT_CONNECTED"}


def _import_corner_strut(start):
    """Strut S1 from ``start`` near the corner of W1 (y=0) and W3 (x=0)."""
    doc = ezdxf.new("R2010")
    for layer in ("WALER", "STRUT"):
        doc.layers.add(layer)
    model = doc.modelspace()
    add_waler_face(model, (-500, 0), (1000, 0), offset=(0, -350), dxfattribs={"layer": "WALER"})
    add_waler_face(model, (0, -500), (0, 500), offset=(-350, 0), dxfattribs={"layer": "WALER"})
    add_waler_face(model, (-500, 1000), (1000, 1000), offset=(0, 350), dxfattribs={"layer": "WALER"})
    model.add_line(start, (500, 1000), dxfattribs={"layer": "STRUT"})
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "corner.dxf"
        doc.saveas(path)
        return import_dxf(path, layer_roles={"WALER": "waler", "STRUT": "strut"})


def _codes(result, role):
    return [message.code for message in result.messages if message.role == role]


def _strut_outcome(result):
    strut = result.struts[0]
    ambiguity = [message for message in result.messages
                 if message.code == AMBIGUOUS and message.role == "strut"]
    return (strut.from_waler, strut.to_waler,
            tuple(message.severity for message in ambiguity),
            bool(GENERIC_STRUT.intersection(_codes(result, "strut"))))


class RevalidationKeepsSpecificReasonsTests(unittest.TestCase):
    def test_equal_distance_strut_keeps_ambiguity_without_generic_duplicate(self):
        result = _import_corner_strut((5, 5))
        self.assertEqual(("", "W2", ("error",), False), _strut_outcome(result))

    def test_one_ended_brace_keeps_one_end_reason(self):
        document = _new_document()
        add_waler_face(document.modelspace(), (0.0, -1000.0), (0.0, 1000.0),
                       offset=(-350, 0), dxfattribs={"layer": WALER_LAYER})
        _add_fragmented_brace_insert(document)
        codes = _codes(_convert_document(document), "brace")
        self.assertIn("BRACE_ONE_END_NOT_CONNECTED", codes)
        self.assertNotIn("BRACE_NOT_CONNECTED", codes)

    def test_brace_without_walers_stays_not_connected(self):
        document = _new_document()
        _add_fragmented_brace_insert(document)
        codes = _codes(_convert_document(document), "brace")
        self.assertIn("BRACE_NOT_CONNECTED", codes)
        self.assertNotIn("BRACE_ONE_END_NOT_CONNECTED", codes)

    def test_changed_or_unexplained_connections_use_regenerated_messages(self):
        result = _import_corner_strut((5, 5))
        strut = result.struts[0]
        generic = ValidationMessage("error", "STRUT_ONE_END_NOT_CONNECTED", "S1 僅一端連接圍令。",
                                    "strut", strut.source_handles)
        # Unchanged and still incomplete: recognition reason replaces the generic one.
        kept = _retain_specific_connection_reasons(result, (strut,), (), (generic,))
        self.assertEqual([AMBIGUOUS], [message.code for message in kept])
        # Withdrawn connection: the old reason is stale.
        withdrawn = replace(strut, to_waler="")
        self.assertEqual([generic], _retain_specific_connection_reasons(result, (withdrawn,), (), (generic,)))
        # No specific reason recorded at recognition: regenerated messages stay.
        plain = replace(result, messages=tuple(m for m in result.messages if m.code != AMBIGUOUS))
        self.assertEqual([generic], _retain_specific_connection_reasons(plain, (strut,), (), (generic,)))


class ReconnectionMatchesRecognitionTests(unittest.TestCase):
    def test_terminals_within_delta_stay_unconnected_after_reconnect(self):
        for start in ((5, 5), (5, 8), (5, 30)):
            with self.subTest(start=start):
                initial = _import_corner_strut(start)
                reconnected = revalidate_elevation_relations(initial, GeometryTolerances(), reconnect=True)
                self.assertEqual(("", "W2", ("error",), False), _strut_outcome(initial))
                self.assertEqual(_strut_outcome(initial), _strut_outcome(reconnected))

    def test_terminal_beyond_delta_connects_nearest_without_ambiguity(self):
        initial = _import_corner_strut((5, 31))
        reconnected = revalidate_elevation_relations(initial, GeometryTolerances(), reconnect=True)
        for result in (initial, reconnected):
            with self.subTest(reconnected=result is reconnected):
                self.assertEqual(("W3", "W2", (), False), _strut_outcome(result))

    def test_default_connector_keeps_adopt_nearest_behavior(self):
        result = _import_corner_strut((5, 5))
        struts, _braces, messages = connect_components_to_walers(
            result.struts, (), result.walers, GeometryTolerances())
        self.assertEqual("W1", struts[0].from_waler)
        ambiguity = [message for message in messages if message.code == AMBIGUOUS]
        self.assertEqual(["warning"], [message.severity for message in ambiguity])

    def test_candidate_point_selection_reconnects_with_recognition_policy(self):
        result = _import_corner_strut((5, 5))
        pending, start_id, end_id = add_cad_candidate_points(result, "S1", (5.0, 5.0), (500.0, 1000.0))
        committed = apply_candidate_point_selection(
            pending, "S1", start_id, end_id, selection_source="cad_manual")
        self.assertEqual(("", "W2", ("error",), False), _strut_outcome(committed))


if __name__ == "__main__":
    unittest.main()
