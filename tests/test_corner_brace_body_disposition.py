"""Typed late disposition must not change or resurrect admission facts."""
from dataclasses import FrozenInstanceError, asdict, replace
import json
from types import SimpleNamespace
import unittest

from dxf_import.corner_brace_body_disposition import (
    _CornerBraceBodyDisposition,
    corner_brace_blocking_admissions,
    project_corner_brace_body_dispositions,
)
from dxf_import.corner_brace_recognition import (
    _CornerBraceBodyAdmissionEvidence,
    _CornerBraceFiniteRelationship,
)
from dxf_import.importer import _collect_corner_brace_body_dispositions
from dxf_import.models import DXFImportResult, GeometryTolerances
from dxf_import.recognition import _corner_brace_admission_stop_message
from dxf_import.validation import build_problem_records


def _admission(signature="BODY-A", *, visible=(300.0, 250.0), admitted=False):
    relationship = _CornerBraceFiniteRelationship(
        ("W",), ("S",), ((0.0, 150.0), (1500.0, 150.0)),
        1500.0, 5.0, (0.0, 0.0),
    )
    return _CornerBraceBodyAdmissionEvidence(
        body_signature=signature,
        group_key="corner_brace:SOURCE",
        selected_support_ids=("LEFT", "RIGHT"),
        source_handles=("SOURCE",),
        relationships=(relationship,),
        finite_intersections=relationship.finite_intersections,
        expected_span_mm=1500.0,
        expected_slenderness_ratio=5.0,
        per_end_extensions_mm=(0.0, 0.0),
        visible_intervals=(((0.0, visible[0]),), ((0.0, visible[1]),)),
        visible_lengths_mm=visible,
        visible_threshold_mm=450.0,
        admitted=admitted,
        rejection_reasons=() if admitted else ("visible_length_below_minimum",),
    )


def _successful_loser(admission):
    return _CornerBraceBodyDisposition(
        root_key=admission.group_key,
        body_signature=admission.body_signature,
        admission=admission,
        unit_keys=("UNIT-A",),
        proposed_signature="WINNER",
        status="successful_unit_loser",
        blocking=False,
        reasons=("stopped_alternative_in_successful_unit",),
        scores=(550.0, 250.0),
        original_diagnostic=_corner_brace_admission_stop_message(admission),
        selection_proof_kinds=("single_principal_body_core",),
    )


def _result(admissions, dispositions=(), messages=()):
    return DXFImportResult(
        "probe.dxf", (), {}, (), (), (), (), (), tuple(messages), {},
        _corner_brace_admission_evidence=tuple(admissions),
        _corner_brace_body_dispositions=tuple(dispositions),
    )


class BlockingAdmissionProjectionTests(unittest.TestCase):
    def test_missing_disposition_preserves_original_stopped_order(self):
        first = _admission()
        admitted = _admission("WINNER", visible=(1200.0, 1200.0), admitted=True)
        second = _admission("BODY-B", visible=(80.0, 90.0))
        self.assertEqual(
            (first, second),
            corner_brace_blocking_admissions(_result((first, admitted, second))),
        )

    def test_only_explicit_final_success_retires_its_own_stop(self):
        admission = _admission()
        disposition = _successful_loser(admission)
        before = asdict(admission)
        result = _result((admission,), (disposition,), (disposition.original_diagnostic,))
        self.assertEqual((), corner_brace_blocking_admissions(result))
        self.assertEqual(before, asdict(admission))
        self.assertFalse(admission.admitted)
        self.assertEqual((disposition.original_diagnostic,), result.messages)

    def test_pending_failed_unknown_tie_and_cross_unit_stops_stay_blocking(self):
        admission = _admission()
        disposition = _successful_loser(admission)
        for status in (
            "pending", "blocked", "unknown", "tie", "unproved",
            "cross_unit", "successful_cross_unit", "successful_unit_winner",
        ):
            with self.subTest(status=status):
                row = replace(disposition, status=status)
                self.assertEqual(
                    (admission,),
                    corner_brace_blocking_admissions(_result((admission,), (row,))),
                )

    def test_incomplete_or_mismatched_success_record_cannot_retire_stop(self):
        admission = _admission()
        disposition = _successful_loser(admission)
        changes = (
            {"blocking": True}, {"root_key": "corner_brace:OTHER"},
            {"body_signature": "OTHER"}, {"unit_keys": ()},
            {"unit_keys": ("UNIT-A", "UNIT-B")}, {"unit_keys": ("",)},
            {"proposed_signature": None}, {"selection_proof_kinds": ()},
            {"selection_proof_kinds": ("",)}, {"original_diagnostic": None},
        )
        for change in changes:
            with self.subTest(change=change):
                row = replace(disposition, **change)
                self.assertEqual(
                    (admission,),
                    corner_brace_blocking_admissions(_result((admission,), (row,))),
                )

    def test_full_admission_equality_keeps_distinct_facts_with_one_signature(self):
        retired = _admission("SAME")
        remaining = replace(
            retired, visible_lengths_mm=(80.0, 90.0),
            rejection_reasons=("multiple_finite_relationships",),
        )
        row = replace(_successful_loser(retired), proposed_signature="SAME")
        result = _result((retired, remaining), (row,))
        self.assertEqual((remaining,), corner_brace_blocking_admissions(result))

    def test_conflicting_rows_conservatively_block_but_exact_duplicate_does_not(self):
        admission = _admission()
        row = _successful_loser(admission)
        self.assertEqual((), corner_brace_blocking_admissions(
            _result((admission,), (row, replace(row))),
        ))
        for conflicting in (
            replace(row, blocking=True), replace(row, unit_keys=("UNIT-B",)),
            SimpleNamespace(admission=admission, blocking=False),
        ):
            with self.subTest(conflicting=conflicting):
                self.assertEqual((admission,), corner_brace_blocking_admissions(
                    _result((admission,), (row, conflicting)),
                ))

    def test_review_formats_only_blocking_facts_even_with_same_root_handles(self):
        retired = _admission()
        remaining = _admission("BODY-B", visible=(80.0, 90.0))
        message = _corner_brace_admission_stop_message(remaining)
        result = _result((retired, remaining), (_successful_loser(retired),), (message,))
        record, = build_problem_records(result, GeometryTolerances())
        self.assertIn("80.0 mm", record.description)
        self.assertIn("90.0 mm", record.description)
        self.assertNotIn("300.0 mm", record.description)
        self.assertNotIn("250.0 mm", record.description)
        self.assertEqual(("SOURCE",), record.source_handles)
        self.assertEqual("error", record.severity)


class RuntimeDispositionContractTests(unittest.TestCase):
    def test_frozen_record_and_result_runtime_fields_do_not_enter_serializers(self):
        admission = _admission()
        units = ["UNIT-A"]
        row = replace(_successful_loser(admission), unit_keys=units)
        units.append("UNIT-B")
        self.assertEqual(("UNIT-A",), row.unit_keys)
        with self.assertRaises(FrozenInstanceError):
            row.blocking = True
        result = _result((admission,), (row,))
        self.assertNotIn("_corner_brace_body_dispositions", result.to_debug_dict())
        self.assertNotIn("successful_unit_loser", json.dumps(result.to_debug_dict()))
        self.assertEqual(result, replace(result, _corner_brace_body_dispositions=()))

    def test_explicit_debug_projection_preserves_detached_original_error_payload(self):
        admission = _admission()
        row = _successful_loser(admission)
        projected, = project_corner_brace_body_dispositions(_result((admission,), (row,)))
        self.assertEqual(asdict(row.original_diagnostic), projected["original_diagnostic"])
        self.assertEqual(asdict(admission), projected["admission"])
        self.assertEqual([550.0, 250.0], projected["scores"])
        self.assertEqual("WINNER", projected["proposed_signature"])
        self.assertEqual(["single_principal_body_core"], projected["selection_proof_kinds"])
        json.dumps(projected, allow_nan=False)
        projected["unit_keys"].append("MUTATED")
        projected["original_diagnostic"]["message"] = "MUTATED"
        self.assertEqual(("UNIT-A",), row.unit_keys)
        self.assertNotEqual("MUTATED", row.original_diagnostic.message)

    def test_collector_keeps_formal_evidence_order_and_conflicting_full_records(self):
        admission = _admission("SAME")
        admitted = replace(admission, admitted=True, rejection_reasons=())
        loser = _successful_loser(admission)
        winner = replace(
            loser, admission=admitted, status="successful_unit_winner",
            proposed_signature="SAME", original_diagnostic=None,
        )
        conflict = replace(loser, blocking=True)
        candidates = tuple(SimpleNamespace(corner_brace_body_disposition=row) for row in (
            winner, winner, loser, conflict, loser,
        )) + (SimpleNamespace(),)
        self.assertEqual(
            (winner, loser, conflict),
            _collect_corner_brace_body_dispositions(candidates),
        )

    def test_collector_does_not_silently_discard_untyped_disposition(self):
        with self.assertRaises(AssertionError):
            _collect_corner_brace_body_dispositions((SimpleNamespace(
                corner_brace_body_disposition=object(),
            ),))


if __name__ == "__main__":
    unittest.main()
