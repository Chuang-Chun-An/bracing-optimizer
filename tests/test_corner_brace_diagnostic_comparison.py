"""Stage E subject correspondence and exact same-operation sequence controls."""
from dataclasses import replace
import unittest

from dxf_import.models import ValidationMessage
from tests.corner_brace_diagnostic_comparison import (
    DiagnosticFact, assert_same_diagnostic_sequence, assert_same_engineering_diagnostics,
)


def fact(owner="A", *, code="PROBLEM", index=0, label="display-only"):
    message = ValidationMessage("warning", code, "Complete engineering detail", "beam", (owner,))
    return DiagnosticFact(message, "actual.producer", ("beam", (owner,)),
                          (("source", owner), ("finite", (0, 0, 1000, 0))), (("display_label", label),), index)


class StageEDiagnosticComparisonTests(unittest.TestCase):
    def test_unique_structured_subjects_match_when_different_problems_exchange_indices(self):
        a, b = fact("A"), fact("B", code="OTHER", index=1)
        after = (replace(b, index=0), replace(a, index=1))
        self.assertEqual(((0, 1), (1, 0)), assert_same_engineering_diagnostics((a, b), after))
        with self.assertRaisesRegex(AssertionError, "sequence"):
            assert_same_diagnostic_sequence((a, b), after)

    def test_same_code_with_distinct_owner_and_physical_subject_cannot_merge(self):
        a, b = fact("A"), fact("B", index=1)
        self.assertEqual(2, len(assert_same_engineering_diagnostics((a, b), (a, b))))
        with self.assertRaises(AssertionError):
            assert_same_engineering_diagnostics((a, b), (a,))

    def test_same_subject_owner_or_handles_change_is_rejected(self):
        a = fact()
        for other in (replace(a, owner=("beam", ("OTHER",))),
                      replace(a, message=replace(a.message, source_handles=("OTHER",)))):
            with self.subTest(other=other):
                with self.assertRaises(AssertionError):
                    assert_same_engineering_diagnostics((a,), (other,))

    def test_added_or_missing_non_target_problem_fails_even_when_count_is_equal(self):
        a, b, c = fact("A"), fact("B", index=1), fact("C", index=1)
        for after in ((a,), (a, b, c), (a, c)):
            with self.assertRaises(AssertionError):
                assert_same_engineering_diagnostics((a, b), after)

    def test_full_text_severity_role_references_and_arguments_are_exact(self):
        a = fact()
        changes = (replace(a, message=replace(a.message, message="Different engineering detail")),
                   replace(a, message=replace(a.message, severity="error")),
                   replace(a, message=replace(a.message, role="corner_brace")),
                   replace(a, message=replace(a.message, member_ids=("BM9",))),
                   replace(a, arguments=(("relationship", "other-target"),)))
        for other in changes:
            with self.assertRaises(AssertionError):
                assert_same_engineering_diagnostics((a,), (other,))

    def test_identical_text_or_display_id_is_not_subject_identity(self):
        a, b = fact("A", label="BM1"), fact("B", label="BM1")
        self.assertEqual(a.message.message, b.message.message)
        self.assertNotEqual(a.identity, b.identity)
        self.assertEqual(a.identity, fact("A", label="renamed").identity)
        renamed = replace(a, message=replace(a.message, member_ids=("renumbered-display",)))
        self.assertEqual(a.identity, renamed.identity)
        with self.assertRaises(AssertionError):
            assert_same_engineering_diagnostics((a,), (b,))

    def test_repeated_subject_is_not_paired_by_ordinal_or_collapsed_as_multiset(self):
        a = fact()
        with self.assertRaisesRegex(AssertionError, "Nonunique"):
            assert_same_engineering_diagnostics((a, replace(a, index=1)), (a, replace(a, index=1)))

    def test_direct_target_lifecycle_filter_preserves_every_non_target_record(self):
        a, target = fact("A"), fact("19C7DB", code="WALER_TOPOLOGY_RECOVERED", index=1)
        initial = (a, target)
        excluded = (a,)
        non_target = lambda facts: tuple(f for f in facts if "19C7DB" not in f.message.source_handles)
        self.assertEqual(((0, 0),), assert_same_engineering_diagnostics(non_target(initial), excluded))
        self.assertEqual((), tuple(f for f in excluded if "19C7DB" in f.message.source_handles))
        self.assertEqual(((0, 0), (1, 1)), assert_same_engineering_diagnostics(initial, initial))

    def test_stage_e_correspondence_does_not_claim_stage_f_ordering(self):
        a, b = fact("A"), fact("B", index=1)
        swapped = (replace(b, index=0), replace(a, index=1))
        self.assertTrue(assert_same_engineering_diagnostics((a, b), swapped))
        with self.assertRaises(AssertionError):
            assert_same_diagnostic_sequence((a, b), swapped)
        assert_same_diagnostic_sequence(swapped, swapped)

    def test_two_cycles_cannot_accumulate_or_relocate_non_target_issues(self):
        a, b = fact("A"), fact("B", index=1)
        cycle = (replace(b, index=0), replace(a, index=1))
        for restored in (cycle, cycle):
            self.assertEqual(((0, 1), (1, 0)), assert_same_engineering_diagnostics((a, b), restored))
        for bad in ((cycle[0], cycle[0]), (replace(cycle[0], owner=("beam", ("A",))), cycle[1])):
            with self.assertRaises(AssertionError):
                assert_same_engineering_diagnostics((a, b), bad)
