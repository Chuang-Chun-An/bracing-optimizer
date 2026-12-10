"""Completeness policy and actual finite-source ranking, without activation."""
from dataclasses import FrozenInstanceError, replace
from itertools import permutations
import math
import unittest

from dxf_import.corner_brace_body_ranking import (
    _CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM,
    _CornerBraceBodyCompletenessScore,
    _maximum_score_frontier,
    _rank_corner_brace_body_units,
    _unit_outcome,
)
from dxf_import.corner_brace_body_selection import _CornerBraceBodyUnit
from tests.test_corner_brace_body_group_selection import _fixture, _prove, _rectangle


# Test-only finite supports captured from the approved current assets. Fresh
# scoped_group inputs establish their own proof; these coordinates/old handles
# confer no live authority. No production allowlist or saved-corpus edit.
Y05_FINITE_SUPPORTS = (((-55219.476864252705, -9279.976864252463), (-54735.42451968002, -8825.08180720503)),
 ((-55219.476864252705, -9279.976864252461), (-55219.4768642527, -9329.976864252509)),
 ((-55219.4768642527, -9329.976864252463), (-55219.47686425269, -9341.976864252463)),
 ((-55219.4768642527, -9329.976864252463), (-54519.4768642527, -9329.97686425236)),
 ((-55219.47686425269, -9341.976864252463), (-54519.47686425269, -9341.97686425236)),
 ((-54735.42451968002, -8825.08180720503), (-54726.93923830578, -8816.59652583079)),
 ((-54735.42451968002, -8825.08180720503), (-54452.581807205366, -9107.924519679604)),
 ((-54726.93923830578, -8816.59652583079), (-54444.096525831126, -9099.439238305358)),
 ((-54709.26156877612, -8834.274195360449), (-53863.20830508654, -7988.220931670619)),
 ((-54709.26156877612, -8834.274195360447), (-54700.77628740188, -8825.788913986209)),
 ((-54700.77628740188, -8825.788913986209), (-54581.275241381336, -8945.289960006718)),
 ((-54589.760522755576, -8953.77524138096), (-53743.707259065995, -8107.721977691129)),
 ((-54589.760522755576, -8953.775241380958), (-54581.275241381336, -8945.289960006718)),
 ((-54581.275241381336, -8962.260522755194), (-54572.789960007096, -8953.775241380954)),
 ((-54581.275241381285, -8962.260522755205), (-53735.2219776917, -8116.207259065371)),
 ((-54572.789960007096, -8953.775241380954), (-54453.28891398655, -9073.276287401462)),
 ((-54519.47686425272, -9329.976864252405), (-54452.581807205366, -9107.924519679598)),
 ((-54519.4768642527, -9329.97686425236), (-54519.47686425269, -9341.97686425236)),
 ((-54461.77419536079, -9081.761568775704), (-53615.72093167121, -8235.708305085875)),
 ((-54461.77419536079, -9081.761568775702), (-54453.28891398655, -9073.276287401462)),
 ((-54452.581807205366, -9107.924519679598), (-54444.096525831126, -9099.439238305358)),
 ((-53863.20830508654, -7988.220931670619), (-53615.72093167121, -8235.708305085875)),
 ((-53845.530635556875, -8005.898601200285), (-53837.045354182635, -7997.413319826045)),
 ((-53837.04535418264, -7997.413319826032), (-53624.91331982664, -8209.545354181968)),
 ((-53837.045354182635, -7997.413319826044), (-53540.511278440936, -7613.511278440198)),
 ((-53633.39860120088, -8218.03063555621), (-53624.91331982665, -8209.54535418197)),
 ((-53624.91331982664, -8209.545354181968), (-53490.51127844087, -8088.511278440191)),
 ((-53540.51127844097, -7613.511278440246), (-53490.51127844097, -7613.511278440238)),
 ((-53490.51127844098, -7613.511278440237), (-53478.51127844098, -7613.511278440236)),
 ((-53490.51127844098, -7613.511278440227), (-53490.511278440914, -8088.51127844023)),
 ((-53490.511278440914, -8088.511278440238), (-53478.511278440914, -8088.511278440236)),
 ((-53478.51127844098, -7613.511278440236), (-53478.511278440914, -8088.511278440236)))
Y1A_FINITE_SUPPORTS = (((349563.1718719719, -724845.5694825641), (349563.1718719719, -724795.5694825641)),
 ((349563.1718719719, -724795.5694825641), (349934.7185381988, -724487.0059603739)),
 ((349934.7185381988, -724487.0059603739), (349943.20381957304, -724478.5206789997)),
 ((349943.20381957304, -724478.5206789997), (350155.335853929, -724690.6527133556)),
 ((349943.20381957304, -724478.5206789997), (350896.3837606125, -723525.3407379602)),
 ((350038.1718719719, -724845.5694825641), (350038.1718719719, -724833.5694825641)),
 ((350038.1718719719, -724833.5694825641), (350146.8505725548, -724699.1379947299)),
 ((350146.8505725548, -724699.1379947299), (350155.335853929, -724690.6527133556)),
 ((350155.335853929, -724690.6527133556), (351088.2870503646, -723757.7015169201)),
 ((350896.3837606125, -723525.3407379602), (350904.86904198676, -723516.855456586)),
 ((350896.3837606125, -723525.3407379602), (351088.2870503646, -723717.2440277123)),
 ((350904.86904198676, -723516.855456586), (351088.2870503646, -723295.9986649114)),
 ((351488.2870503646, -723757.7015169201), (352421.2382468002, -724690.6527133556)),
 ((351488.2870503646, -723717.2440277123), (351680.1903401167, -723525.3407379602)),
 ((351488.2870503646, -723295.9986649114), (351671.70505874243, -723516.855456586)),
 ((351671.70505874243, -723516.855456586), (351680.1903401167, -723525.3407379602)),
 ((351680.1903401167, -723525.3407379602), (352633.37028115615, -724478.5206789997)),
 ((352421.2382468002, -724690.6527133556), (352429.72352817445, -724699.1379947299)),
 ((352421.2382468002, -724690.6527133556), (352633.37028115615, -724478.5206789997)),
 ((352429.72352817445, -724699.1379947299), (352538.4022287573, -724833.5694825641)),
 ((352538.4022287573, -724845.5694825641), (352538.4022287573, -724833.5694825641)),
 ((352633.37028115615, -724478.5206789997), (352641.8555625304, -724487.0059603739)),
 ((352641.8555625304, -724487.0059603739), (353013.4022287573, -724795.5694825641)),
 ((353013.4022287573, -724845.5694825641), (353013.4022287573, -724795.5694825641)))
Y05_MEMBERS = (
    ((-55886.000000000204, -9386.00000000007), (-39849.99999999986, -9386.00000000007)),
    ((-53469.50000000012, -9386.00000000007), (-53469.50000000012, 9385.999999999927)),
)
Y1A_MEMBERS = (
    ((338238.2870494365, -724845.5055624783), (433838.3901963694, -724845.5055624784)),
    ((351288.2870494365, -724845.5055624783), (351288.2870494365, -703545.5181273003)),
)


def _rank(fixture, plan=None):
    geometry, _bundle, _context, admissions = fixture
    return _rank_corner_brace_body_units(geometry, plan or _prove(fixture), admissions)


def _numeric_outcome(points):
    """Abstract score-vector oracle input; it does not construct Body proof."""
    unit = _CornerBraceBodyUnit("U", (), tuple(row[0] for row in points), (), (), "numeric-policy-only")
    scores = {signature: _CornerBraceBodyCompletenessScore(
        signature, ("U",), True, ((), ()), primary, common, "ranked",
    ) for signature, primary, common in points}
    return _unit_outcome(unit, scores)


class CompletenessComparisonPolicyTests(unittest.TestCase):
    def test_primary_precision_has_inclusive_equality_and_both_one_ulp_sides(self):
        epsilon = _CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM
        values = (("MAX", 0.0), ("LESS", -math.nextafter(epsilon, 0.0)),
                  ("EQUAL", -epsilon), ("GREATER", -math.nextafter(epsilon, math.inf)))
        self.assertEqual(("EQUAL", "LESS", "MAX"), _maximum_score_frontier(values))
        outcome = _numeric_outcome(tuple((key, value, float(index))
                                         for index, (key, value) in enumerate(values)))
        self.assertEqual(("EQUAL", "LESS", "MAX"), outcome.primary_frontier)
        self.assertEqual("EQUAL", outcome.proposed_signature)

    def test_common_precision_has_inclusive_equality_and_both_one_ulp_sides(self):
        epsilon = _CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM
        points = (("MAX", 0.0, 0.0), ("LESS", 0.0, -math.nextafter(epsilon, 0.0)),
                  ("EQUAL", 0.0, -epsilon), ("GREATER", 0.0, -math.nextafter(epsilon, math.inf)))
        outcome = _numeric_outcome(points)
        self.assertEqual(("EQUAL", "LESS", "MAX"), outcome.final_frontier)
        self.assertIsNone(outcome.proposed_signature)

    def test_near_tie_chain_never_bridges_global_maximum_under_permutation(self):
        epsilon = _CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM
        points = (("A", 0.0, 0.0), ("B", -0.75 * epsilon, 1.0),
                  ("C", -1.5 * epsilon, 2.0))
        for ordered in permutations(points):
            with self.subTest(order=ordered):
                outcome = _numeric_outcome(ordered)
                self.assertEqual(("A", "B"), outcome.primary_frontier)
                self.assertEqual("B", outcome.proposed_signature)

    def test_common_frontier_also_uses_global_maximum_without_transitive_chain(self):
        epsilon = _CORNER_BRACE_COMPLETENESS_SCORE_PRECISION_MM
        points = (("A", 0.0, 0.0), ("B", 0.0, -0.75 * epsilon),
                  ("C", 0.0, -1.5 * epsilon))
        for ordered in permutations(points):
            outcome = _numeric_outcome(ordered)
            self.assertEqual(("A", "B"), outcome.final_frontier)
            self.assertIsNone(outcome.proposed_signature)

    def test_non_equivalent_double_tie_has_no_id_or_order_tiebreak(self):
        for ordered in permutations((("AAA", 3200.0, 1600.0), ("ZZZ", 3200.0, 1600.0))):
            outcome = _numeric_outcome(ordered)
            self.assertFalse(outcome.unique)
            self.assertIsNone(outcome.proposed_signature)
            self.assertEqual(("AAA", "ZZZ"), outcome.final_frontier)

    def test_primary_completeness_precedes_better_common_coverage(self):
        outcome = _numeric_outcome((("A", 3200.0, 1000.0), ("B", 3199.0, 1500.0)))
        self.assertEqual("A", outcome.proposed_signature)


class FiniteBodyRankingTests(unittest.TestCase):
    def test_single_body_scores_are_frozen_proposals_and_inputs_are_unchanged(self):
        lines, members = _rectangle()
        fixture = _fixture(lines, (members,))
        before = fixture
        ranking = _rank(fixture)
        self.assertTrue(ranking.ready)
        self.assertTrue(ranking.usable)
        score, = ranking.scores
        self.assertEqual(3200.0, score.total_visible_mm)
        self.assertEqual(1600.0, score.common_visible_mm)
        self.assertEqual("proposed", score.disposition)
        self.assertEqual((score.body_signature,), ranking.proposed_signatures)
        self.assertEqual(ranking.proposed_signatures, ranking.active_signatures)
        self.assertEqual(before, fixture)
        with self.assertRaises(FrozenInstanceError):
            score.total_visible_mm = 0.0
        with self.assertRaises(FrozenInstanceError):
            ranking.proposed_signatures = ()
        self.assertFalse(hasattr(ranking, "authority"))
        self.assertFalse(hasattr(ranking, "formal"))

    def test_scores_clip_to_current_finite_span_without_central_end_clipping(self):
        lines, _members = _rectangle()
        members = (((100.0, -1000.0), (100.0, 1300.0)),
                   ((1500.0, -1000.0), (1500.0, 1300.0)))
        ranking = _rank(_fixture(lines, (members,)))
        score, = ranking.scores
        self.assertTrue(ranking.ready)
        self.assertEqual((((100.0, 1500.0),), ((100.0, 1500.0),)), score.visible_intervals)
        self.assertEqual((2800.0, 1400.0), (score.total_visible_mm, score.common_visible_mm))

    def test_gaps_are_absent_length_and_one_ulp_positive_gap_is_not_merged(self):
        _, members = _rectangle()
        for gap in (400.0, math.ulp(600.0)):
            with self.subTest(gap=gap):
                lines = (((0.0, 0.0), (600.0, 0.0)),
                         ((600.0 + gap, 0.0), (1600.0, 0.0)),
                         ((0.0, 300.0), (1600.0, 300.0)),
                         ((0.0, 0.0), (0.0, 300.0)), ((1600.0, 0.0), (1600.0, 300.0)))
                fixture = _fixture(lines, (members,))
                ranking = _rank(fixture)
                score, = ranking.scores
                self.assertEqual(2, len(score.visible_intervals[0]))
                self.assertGreater(score.visible_intervals[0][1][0], score.visible_intervals[0][0][1])
                self.assertEqual(fixture[3][0].visible_intervals, score.visible_intervals)
                if gap == 400.0:
                    self.assertEqual((2800.0, 1200.0), (score.total_visible_mm, score.common_visible_mm))

    def test_exact_duplicates_and_covered_fragments_do_not_add_votes_or_length(self):
        lines, members = _rectangle()
        baseline = _rank(_fixture(lines, (members,)))
        expanded = _rank(_fixture((*lines, lines[0], tuple(reversed(lines[0])),
                                   ((100.0, 0.0), (300.0, 0.0))), (members,)))
        self.assertTrue(expanded.ready)
        self.assertEqual(1, len(expanded.scores))
        self.assertEqual((baseline.scores[0].total_visible_mm, baseline.scores[0].common_visible_mm),
                         (expanded.scores[0].total_visible_mm, expanded.scores[0].common_visible_mm))

    def test_independent_units_each_propose_a_body_instead_of_one_root_longest(self):
        left, lm = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, rm = _rectangle((3000.0, 0.0), degrees=-45.0, length=1200.0, width=280.0)
        ranking = _rank(_fixture((*left, *right), (lm, rm)))
        self.assertTrue(ranking.ready)
        self.assertEqual(2, len(ranking.proposed_signatures))
        self.assertEqual(2, len(ranking.unit_outcomes))
        self.assertTrue(all(outcome.unique for outcome in ranking.unit_outcomes))

    def test_one_sided_admitted_body_without_new_unit_proof_retains_original_facts(self):
        lines, members = _rectangle()
        fixture = _fixture((lines[0], ((0.0, 300.0), (200.0, 300.0)), *lines[2:]), (members,))
        ranking = _rank(fixture)
        self.assertTrue(fixture[3][0].admitted)
        self.assertFalse(ranking.usable)
        self.assertFalse(ranking.ready)
        self.assertEqual((1800.0, 200.0),
                         (ranking.scores[0].total_visible_mm, ranking.scores[0].common_visible_mm))
        self.assertEqual((fixture[0].bodies[0].signature,), ranking.active_signatures)

    def test_no_admitted_unit_does_not_disappear_or_gain_a_guessed_winner(self):
        left, lm = _rectangle((-4000.0, 0.0), degrees=45.0, width=280.0)
        right, _rm = _rectangle((3000.0, 0.0), degrees=-45.0, width=280.0)
        fixture = _fixture((*left, *right), (lm,))
        ranking = _rank(fixture)
        self.assertTrue(ranking.usable)
        self.assertFalse(ranking.ready)
        self.assertEqual(1, len(ranking.proposed_signatures))
        failed, = (outcome for outcome in ranking.unit_outcomes if not outcome.unique)
        self.assertEqual(("no_admitted_body",), failed.reasons)
        self.assertIsNone(failed.proposed_signature)
        stopped, = (score for score in ranking.scores if not score.admitted)
        self.assertEqual("admission_stopped", stopped.disposition)
        self.assertEqual(("zero_finite_relationships",), stopped.reasons)
        self.assertIsNone(stopped.total_visible_mm)

    def test_current_18b0_selects_original_n05_by_common_coverage(self):
        fixture = _fixture(Y05_FINITE_SUPPORTS, (Y05_MEMBERS,))
        ranking = _rank(fixture)
        self.assertEqual((31, 11), (len(fixture[0].bodies), sum(a.admitted for a in fixture[3])))
        self.assertTrue(ranking.ready, ranking.reasons)
        score, = (row for row in ranking.scores if row.disposition == "proposed")
        self.assertAlmostEqual(2417.0, score.total_visible_mm, places=7)
        self.assertAlmostEqual(1208.5, score.common_visible_mm, places=7)
        body, = (body for body in fixture[0].bodies if body.signature == score.body_signature)
        self.assertAlmostEqual(350.49160180253966, body.rail_separation_mm, places=8)
        alternatives = [row for row in ranking.scores if row.disposition == "rank_lost"
                        and abs(row.total_visible_mm - 2417.0) <= 1e-6]
        self.assertTrue(any(abs(row.common_visible_mm - 1196.5) < 1e-7 for row in alternatives))
        for ordered in (tuple(reversed(fixture[0].bodies)), fixture[0].bodies[7:] + fixture[0].bodies[:7]):
            result = _rank_corner_brace_body_units(replace(fixture[0], bodies=ordered), _prove(fixture), tuple(reversed(fixture[3])))
            self.assertEqual(ranking.proposed_signatures, result.proposed_signatures)

    def test_actual_two_body_insert_cross_unit_hypotheses_retain_contributing_units(self):
        fixture = _fixture(Y1A_FINITE_SUPPORTS, (Y1A_MEMBERS,))
        ranking = _rank(fixture)
        self.assertTrue(ranking.ready, ranking.reasons)
        self.assertEqual((6, 2, 4), (len(ranking.scores), len(ranking.proposed_signatures), len(ranking.cross_unit_signatures)))
        cross = [score for score in ranking.scores if score.disposition == "cross_unit"]
        self.assertEqual(4, len(cross))
        self.assertTrue(all(len(score.unit_keys) == 2 for score in cross))
        self.assertTrue(all(score.admitted for score in cross))
        self.assertTrue(set(ranking.cross_unit_signatures).isdisjoint(ranking.active_signatures))
        self.assertEqual(6, len(fixture[0].bodies))

    def test_unknown_unassigned_body_forces_root_fallback_without_erasing_it(self):
        fixture = _fixture(Y1A_FINITE_SUPPORTS, (Y1A_MEMBERS,))
        plan = _prove(fixture)
        kept, removed = plan.units
        partial = replace(plan, units=(kept,), cross_unit_signatures=(),
                          unassigned_source_ids=tuple(sorted(removed.source_ids)))
        ranking = _rank(fixture, partial)
        self.assertFalse(ranking.usable)
        self.assertFalse(ranking.ready)
        self.assertIn("unassigned_body_hypothesis", ranking.reasons)
        self.assertEqual(5, len(ranking.unassigned_body_signatures))
        self.assertEqual({body.signature for body in fixture[0].bodies}, set(ranking.active_signatures))

    def test_missing_admission_or_duplicate_unit_assignment_raises_invariant_error(self):
        lines, members = _rectangle()
        fixture = _fixture(lines, (members,))
        plan = _prove(fixture)
        with self.assertRaises(AssertionError):
            _rank_corner_brace_body_units(fixture[0], plan, ())
        with self.assertRaises(AssertionError):
            _rank_corner_brace_body_units(fixture[0], replace(plan, units=(plan.units[0], plan.units[0])), fixture[3])


if __name__ == "__main__":
    unittest.main()
