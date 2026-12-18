"""A Waler source that splits into several complete envelopes names the source.

Change plain-ambiguous-waler-envelope-message (spec dxf-review-engineering-data-
presentation, 圍令來源可拆成多支完整圍令時說明須指出來源). Only the text changes;
code, severity, role, handles, member IDs and blocking stay as they were.
"""
from __future__ import annotations

import unittest

from dxf_import.models import DXFImportResult, ValidationMessage
from dxf_import.validation import build_problem_records
from tests.sample_dxf_assets import Y29_FIRST_FLOOR_DXF_PATH

CODE = "WALER_ENVELOPE_AMBIGUOUS"
TAIL = " 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。"


def _result(messages) -> DXFImportResult:
    return DXFImportResult(
        source_path="review.dxf", layer_names=("W",), selected_layers={"waler": ("W",)}, layer_info=(),
        walers=(), struts=(), braces=(), columns=(), beams=(), corner_braces=(), entity_debug=(),
        messages=tuple(messages), source_entity_counts={}, source_geometry=(), excluded_sources=(),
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
