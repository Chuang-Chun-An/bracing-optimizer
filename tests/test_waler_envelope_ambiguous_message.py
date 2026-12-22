"""Waler envelope errors name the source and say the reason in plain words.

Changes plain-ambiguous-waler-envelope-message and name-waler-envelope-sources
(spec dxf-review-engineering-data-presentation, 圍令來源可拆成多支完整圍令時說明須
指出來源). Only the text changes; code, severity, role, handles, member IDs and
blocking stay as they were.
"""
from __future__ import annotations

import unittest

from dxf_import.models import DXFImportResult, GeometryTolerances, ValidationMessage
from dxf_import.recognition import _Candidate, _characterize_waler_candidate_envelope, _GeometryGroup, _Primitive
from dxf_import.validation import build_problem_records
from dxf_import.waler_contact_face import WalerEnvelopeStatus, extract_waler_envelope_facts
from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH

CODE = "WALER_ENVELOPE_AMBIGUOUS"
TAIL = " 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。"


def _result(messages) -> DXFImportResult:
    return DXFImportResult(
        source_path="review.dxf", layer_names=("W",), selected_layers={"waler": ("W",)}, layer_info=(),
        walers=(), struts=(), braces=(), columns=(), beams=(), corner_braces=(), entity_debug=(),
        messages=tuple(messages), source_entity_counts={}, source_geometry=(), excluded_sources=(),
    )


OVERLAP = "可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。"
GAP = "補上外框小缺口後有多種完整外框，無法確定要採用哪一種；請檢查來源圖元。"
NO_ENVELOPE = "無法組出唯一完整的圍令外框；請檢查來源圖元。"


def _gapped_rectangle(x_offset: float):
    return (
        ((x_offset, 0.0), (x_offset + 1000.0, 0.0)),
        ((x_offset, 400.0), (x_offset + 1000.0, 400.0)),
        ((x_offset, 0.0), (x_offset, 398.5)),
        ((x_offset + 1000.0, 0.0), (x_offset + 1000.0, 400.0)),
    )


def _envelope_messages(segments):
    handles = {f"H{index}" for index in range(len(segments))}
    group = _GeometryGroup(
        key="waler:ROOT", role="waler", layer="WALER",
        primitives=[_Primitive(list(segment), False, "LINE", f"H{index}") for index, segment in enumerate(segments)],
        handles=handles, entity_types={"LINE"}, block_instances=[],
    )
    candidate = _Candidate(
        start=(0.0, 175.0), end=(12000.0, 175.0), recognition_method="parallel_edges_midline",
        centerline_computed=True, source_width=350.0, confidence=0.95, layer="WALER", handles=set(handles),
        entity_types={"LINE"}, block_instances=[], source_keys={"waler:ROOT"}, warnings=[],
    )
    return _characterize_waler_candidate_envelope(candidate, group, GeometryTolerances()), tuple(sorted(handles))


class EnvelopeReasonTests(unittest.TestCase):
    """The envelope analysis gives a subject-less plain reason for each case."""

    def test_gap_recovery_with_several_complete_envelopes(self):
        outcome = extract_waler_envelope_facts(
            (*_gapped_rectangle(0.0), *_gapped_rectangle(2000.0)), GeometryTolerances(),
            source_handles=("ROOT",), component_key="waler:ROOT",
        )
        self.assertEqual((outcome.status, outcome.code, outcome.message),
                         (WalerEnvelopeStatus.AMBIGUOUS, CODE, GAP))

    def test_recognition_puts_the_source_in_front_of_the_reason(self):
        from tests.test_dxf_waler_contact_face_recognition import _component_scope_corpus

        rails = (((0.0, 0.0), (12000.0, 0.0)), ((0.0, 350.0), (12000.0, 350.0)))
        cases = (
            (_component_scope_corpus()[3].raw_segments, CODE, OVERLAP),
            (rails, "WALER_ENVELOPE_UNRESOLVED", NO_ENVELOPE),
            ((*_gapped_rectangle(0.0), *_gapped_rectangle(2000.0)), CODE, GAP),
        )
        for segments, code, reason in cases:
            with self.subTest(code=code, reason=reason):
                messages, handles = _envelope_messages(segments)
                self.assertEqual(
                    [(m.severity, m.code, m.role, m.source_handles, m.member_ids, m.message) for m in messages],
                    [("error", code, "waler", handles, (), f"圍令來源 {'、'.join(handles)} {reason}")],
                )


class UnownedSourceTests(unittest.TestCase):
    def test_source_without_formal_waler_keeps_the_handle(self):
        message = ValidationMessage("error", CODE, f"圍令來源 5A、5B{TAIL}", "waler", ("5A", "5B"))
        [record] = build_problem_records(_result((message,)))
        self.assertEqual(record.description, f"圍令來源 5A、5B{TAIL}")
        self.assertEqual((record.component, record.member_ids), ("5A, 5B", ()))


@unittest.skipUnless(Y29_FIRST_FLOOR_DXF_PATH.exists(), "y29 first-floor asset missing")
class Y29W15Tests(unittest.TestCase):
    """Slow: recognises y29 first floor once."""

    @classmethod
    def setUpClass(cls):
        from dxf_import.importer import DXFImporter
        from dxf_import.review_workflow import DXFReviewWorkflow
        from tests.test_corner_brace_block_connector_lines import Y29_LAYER_ROLES
        importer = DXFImporter(str(Y29_FIRST_FLOOR_DXF_PATH)).read()
        workflow = DXFReviewWorkflow(importer, str(Y29_FIRST_FLOOR_DXF_PATH),
                                     support_design_enabled=True, support_design_version=2)
        workflow.recognize({layer: role for layer, role in Y29_LAYER_ROLES.items()
                            if layer in importer.layer_names})
        cls.workflow = workflow

    def test_recognition_message_names_the_source(self):
        [message] = [m for m in self.workflow.result.messages if m.code == CODE]
        self.assertEqual((message.severity, message.role, message.source_handles, message.member_ids),
                         ("error", "waler", ("16A349",), ()))
        self.assertEqual(message.message, f"圍令來源 16A349{TAIL}")

    def test_review_description_shows_w15_with_its_source(self):
        [record] = [r for r in self.workflow.problem_records if r.code == CODE]
        self.assertEqual(record.description, f"圍令來源 W15（16A349）{TAIL}")
        self.assertEqual((record.severity, record.component, record.member_ids, record.source_handles),
                         ("error", "W15", ("W15",), ("16A349",)))
        self.assertFalse(self.workflow.result.can_import)


if __name__ == "__main__":
    unittest.main()
