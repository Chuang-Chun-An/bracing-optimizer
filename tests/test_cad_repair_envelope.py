from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from bracing_optimizer.infrastructure.cad_builder import (
    CAD_REPAIR_PROTOCOL_VERSION, DXF_SOURCE_ENGINEERING_LINE_REPAIR_PURPOSE,
    CadEventReader,
    CadRepairRequestEnvelope, CadRepairRequestStore, parse_cad_repair_event,
    parse_cad_repair_request,
)


def request(role="waler", **changes):
    values = dict(protocol_version=CAD_REPAIR_PROTOCOL_VERSION,
                  purpose=DXF_SOURCE_ENGINEERING_LINE_REPAIR_PURPOSE,
                  session_nonce="SESSION-A", request_id="REQUEST-1",
                  generation=2, expected_type=role,
                  source_fingerprint="FACE", base_revision=4,
                  source_signature="abc123")
    values.update(changes)
    return values


def event(role="waler", **changes):
    values = {**request(role), "event_id": "EVENT-1", "type": role,
              "operation": "add", "coordinate_space": "WCS",
              "data": {"StartX": 0, "StartY": 0, "EndX": 1000, "EndY": 0}}
    values.update(changes)
    return values


class CadRepairEnvelopeTests(unittest.TestCase):
    def test_matching_request_round_trip(self):
        for role in ("waler", "strut", "brace"):
            with self.subTest(role=role):
                lease = parse_cad_repair_request(request(role))
                parsed = parse_cad_repair_event(event(role), lease)
                self.assertIsInstance(lease, CadRepairRequestEnvelope)
                self.assertEqual(parsed.request, lease)
                self.assertEqual((parsed.event_id, parsed.world_start, parsed.world_end),
                                 ("EVENT-1", (0.0, 0.0), (1000.0, 0.0)))

    def test_stale_missing_or_wrong_event_is_rejected(self):
        cases = (
            ({"generation": 1}, "generation"),
            ({"session_nonce": "OLD"}, "session"),
            ({"request_id": "OTHER"}, "request"),
            ({"expected_type": "column", "type": "waler"}, "expected_type"),
            ({"purpose": "main"}, "purpose"),
        )
        lease = parse_cad_repair_request(request())
        for change, message in cases:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                parse_cad_repair_event(event(**change), lease)
        missing = event()
        del missing["request_id"]
        with self.assertRaisesRegex(ValueError, "request"):
            parse_cad_repair_event(missing, lease)

    def test_role_mismatch_and_short_line_are_rejected(self):
        lease = parse_cad_repair_request(request("strut"))
        with self.assertRaisesRegex(ValueError, "role"):
            parse_cad_repair_event(event("brace", expected_type="strut"), lease)
        with self.assertRaisesRegex(ValueError, "長度"):
            parse_cad_repair_event(event(
                "strut",
                data={"StartX": 0, "StartY": 0, "EndX": 50, "EndY": 0},
            ), lease)

    def test_legacy_main_event_remains_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "event.json"
            path.write_text(json.dumps({
                "event_id": "LEGACY", "type": "waler", "operation": "add",
                "coordinate_space": "WCS",
                "data": {"StartX": 0, "StartY": 0, "EndX": 1000, "EndY": 0},
            }), encoding="utf-8")
            self.assertEqual(CadEventReader.load(path)["event_id"], "LEGACY")

    def test_request_store_round_trip_and_exact_clear(self):
        with tempfile.TemporaryDirectory() as directory:
            store = CadRepairRequestStore(Path(directory) / "request.json")
            first = parse_cad_repair_request(request())
            second = parse_cad_repair_request(request(request_id="REQUEST-2", generation=3))
            store.write(first)
            self.assertEqual(store.read(), first)
            store.clear(second)
            self.assertEqual(store.read(), first)
            store.clear(first)
            self.assertIsNone(store.read())

    def test_lisp_copies_request_fields_into_all_source_repair_adds(self):
        source = Path("cad_builder.lsp").read_text(encoding="utf-8")
        self.assertIn("support_distribution_uv_cad_repair_request.json", source)
        self.assertIn("cb:repair-envelope-fields", source)
        for role in ("waler", "strut", "brace"):
            self.assertIn(f'(= event-type "{role}")', source)
        self.assertIn('(= operation "add")', source)


if __name__ == "__main__":
    unittest.main()
