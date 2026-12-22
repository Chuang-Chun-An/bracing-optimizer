"""One problem-record build evaluates CornerBrace connections at most once."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from dxf_import.models import DXFImportResult, GeometryTolerances, ValidationMessage
from dxf_import.validation import _project_problem_description, build_problem_records
from dxf_import.waler_contact_adjustment import (
    CornerBraceConnectionEvaluation,
    CornerBraceConnectionFailureReason,
)


def _message(handle: str) -> ValidationMessage:
    return ValidationMessage(
        "error", "CORNER_BRACE_CONNECTION_INVALID", f"raw {handle}",
        "corner_brace", (handle,), (),
    )


def _result(messages) -> DXFImportResult:
    return DXFImportResult(
        source_path="review.dxf", layer_names=(), selected_layers={}, layer_info=(),
        walers=(), struts=(), braces=(), columns=(), beams=(), corner_braces=(),
        entity_debug=(), messages=tuple(messages), source_entity_counts={},
    )


class ProblemRecordsCornerEvaluationReuseTests(unittest.TestCase):
    def setUp(self):
        self.messages = (_message("A1"), _message("B2"), _message("C3"))
        self.evaluations = (
            CornerBraceConnectionEvaluation(
                "CB1", ("A1",), CornerBraceConnectionFailureReason.NO_QUALIFIED_PAIR,
                message=self.messages[0],
            ),
            CornerBraceConnectionEvaluation(
                "CB2", ("B2",), CornerBraceConnectionFailureReason.AMBIGUOUS_PAIRING,
                candidate_pairs=(("S1", "W1"), ("S2", "W2")), message=self.messages[1],
            ),
        )
        self.calls = 0

        def fake(result, tolerances=None):
            self.calls += 1
            return self.evaluations

        self.patcher = patch(
            "dxf_import.waler_contact_adjustment.evaluate_corner_brace_connections", fake,
        )
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_one_build_evaluates_once_and_matches_per_message_text(self):
        result = _result((*self.messages, ValidationMessage("info", "OTHER", "x")))
        tolerances = GeometryTolerances()

        records = build_problem_records(result, tolerances)

        self.assertEqual(self.calls, 1)
        self.calls = 0
        expected = [
            _project_problem_description(message, result, tolerances)
            for message in self.messages
        ]
        self.assertEqual(self.calls, len(self.messages))
        descriptions = [
            record.description for record in records
            if record.code == "CORNER_BRACE_CONNECTION_INVALID"
        ]
        self.assertEqual(len(descriptions), 3)
        for description, text in zip(descriptions, expected):
            self.assertIn(text, description)
        self.assertIn("CB1 找不到合格的圍令與支撐配對", descriptions[0])
        self.assertIn("支撐 S1／圍令 W1", descriptions[1])

    def test_no_corner_connection_message_skips_evaluation(self):
        build_problem_records(
            _result((ValidationMessage("info", "OTHER", "x"),)), GeometryTolerances(),
        )

        self.assertEqual(self.calls, 0)

    def test_each_build_evaluates_its_own_result(self):
        result = _result(self.messages)

        build_problem_records(result, GeometryTolerances())
        build_problem_records(result, GeometryTolerances())

        self.assertEqual(self.calls, 2)


if __name__ == "__main__":
    unittest.main()
